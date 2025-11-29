# ui.py

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import pandas as pd

try:
    from tkcalendar import DateEntry
except Exception:
    DateEntry = None

from database import Database
from analytics import transactions_to_df, monthly_totals, category_breakdown
from exporter import export_report_text

class FinanceUI:
    """Main UI class for the financial planner application."""
    
    def __init__(self, root: tk.Tk):
        """Initialize the UI."""
        self.root = root
        self.root.title("Финансов планер")
        self.db = Database()
        self._build_ui()
        self.refresh_transactions()

    def _build_ui(self):
        """Build the complete UI layout."""
        top = ttk.Frame(self.root, padding=8)
        top.pack(fill='x')

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=8, pady=8)

        # Summary tab
        self.summary_frame = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.summary_frame, text='Обобщение')

        self.sum_income_var = tk.StringVar(value='Приходи: 0.00')
        self.sum_expense_var = tk.StringVar(value='Разходи: 0.00')
        self.sum_invested_var = tk.StringVar(value='Инвестиции: 0.00')
        self.sum_balance_var = tk.StringVar(value='Баланс: 0.00')
        self.sum_months_var = tk.StringVar(value='Месеци: 0')

        ttk.Label(self.summary_frame, textvariable=self.sum_income_var, font=('TkDefaultFont', 12)).pack(anchor='w', pady=2)
        ttk.Label(self.summary_frame, textvariable=self.sum_expense_var, font=('TkDefaultFont', 12)).pack(anchor='w', pady=2)
        ttk.Label(self.summary_frame, textvariable=self.sum_invested_var, font=('TkDefaultFont', 12)).pack(anchor='w', pady=2)
        ttk.Label(self.summary_frame, textvariable=self.sum_balance_var, font=('TkDefaultFont', 12)).pack(anchor='w', pady=2)
        ttk.Label(self.summary_frame, textvariable=self.sum_months_var, font=('TkDefaultFont', 10)).pack(anchor='w', pady=(6,2))

        ttk.Button(self.summary_frame, text="Добави транзакция", command=self.open_add_dialog).pack(anchor='w', pady=(6,0))
        ttk.Button(self.summary_frame, text="Генерирай отчет", command=self.generate_report).pack(anchor='w', pady=(8,0))

        self.charts_frame = ttk.Frame(self.summary_frame)
        self.charts_frame.pack(fill='both', expand=True, pady=(8,4))

        # Line chart 
        self.line_chart_frame = ttk.Frame(self.charts_frame)
        self.line_chart_frame.pack(fill='both', expand=True, pady=(0,8))

        # Pie chart
        self.pie_chart_frame = ttk.Frame(self.charts_frame)
        self.pie_chart_frame.pack(fill='both', expand=True)

        # Logs tab 
        self.logs_frame = ttk.Frame(self.notebook, padding=2)
        self.notebook.add(self.logs_frame, text='Логове')
        # Show Summary tab by default
        self.notebook.select(self.summary_frame)

        # Filters above the logs table
        filters = ttk.Frame(self.logs_frame)
        filters.pack(fill='x', padx=8, pady=(4,2))

        # Date from / to (DateEntry when available)
        # Set default dates: from = first day of current month, to = today
        today = datetime.now().date()
        first_day_of_month = today.replace(day=1)
        
        ttk.Label(filters, text="От").pack(side='left', padx=(0,4))
        # Date input fields - manual input
        self.filter_date_from = ttk.Entry(filters, width=12)
        self.filter_date_from.insert(0, first_day_of_month.strftime('%Y-%m-%d'))
        self.filter_date_from.pack(side='left')
        ttk.Label(filters, text="До").pack(side='left', padx=(6,4))
        self.filter_date_to = ttk.Entry(filters, width=12)
        self.filter_date_to.insert(0, today.strftime('%Y-%m-%d'))
        self.filter_date_to.pack(side='left')

        # Type
        ttk.Label(filters, text="Тип").pack(side='left', padx=(8,4))
        self.filter_type = ttk.Combobox(filters, values=["","expense","income"], width=8, state='readonly')
        self.filter_type.pack(side='left')

        # Category
        ttk.Label(filters, text="Категория").pack(side='left', padx=(8,4))
        self.filter_category = ttk.Combobox(filters, values=[""], width=16, state='readonly')
        self.filter_category.pack(side='left')

        ttk.Label(filters, text="Търси").pack(side='left', padx=(8,4))
        self.filter_search = ttk.Entry(filters, width=16)
        self.filter_search.pack(side='left')

        ttk.Button(filters, text="Филтрирай", command=self.refresh_transactions).pack(side='left', padx=6)
        ttk.Button(filters, text="Изчисти", command=self._clear_filters).pack(side='left')

        cols = ("id","date","type","category","amount","note")
        self.tree = ttk.Treeview(self.logs_frame, columns=cols, show='headings', height=12)
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=120 if c=='note' else 100, anchor='center')
        self.tree.pack(fill='both', expand=True, padx=8, pady=8)
        self.tree.bind("<Delete>", self.delete_selected)
        # double-click row to edit
        self.tree.bind("<Double-1>", self.edit_selected)

        # Add buttons inside Logs tab
        btn_frame = ttk.Frame(self.logs_frame)
        btn_frame.pack(fill='x', padx=8, pady=4)
        ttk.Button(btn_frame, text="Добави транзакция", command=self.open_add_dialog).pack(side='left', padx=2)
        ttk.Button(btn_frame, text="Изтрий избрана", command=self.delete_selected).pack(side='left', padx=2)

        # Bottom: status bar with summary information
        self.status = ttk.Label(self.root, text="Готово", anchor='w')
        self.status.pack(fill='x', padx=8, pady=(0,8))

    def open_add_dialog(self):
        """Open dialog to add a new transaction."""
        dlg = AddTransactionDialog(self.root)
        self.root.wait_window(dlg.top)
        if dlg.result:
            date, ttype, category, amount, note = dlg.result
            try:
                self.db.add_transaction(date, ttype, category, float(amount), note)
                self.status['text'] = "Транзакцията е добавена."
            except Exception as e:
                messagebox.showerror("Грешка", str(e))
            self.refresh_transactions()

    def refresh_transactions(self):
        """Load transactions from database, update charts, filters, and display table."""
        # Clear the transaction tree table
        for i in self.tree.get_children():
            self.tree.delete(i)

        # Load all transactions and convert to DataFrame
        rows = self.db.get_transactions(limit=10000)
        full_df = transactions_to_df(rows)

        # Calculate summary statistics based on all data
        mt = monthly_totals(full_df)
        total_income = mt['income'].sum() if not mt.empty else 0
        total_expense = mt['expense'].sum() if not mt.empty else 0

        # Calculate investments separately
        total_invested = 0
        if not full_df.empty:
            invested_mask = (full_df['type'] == 'expense') & (full_df['category'] == 'Инвестиции')
            total_invested = float(full_df[invested_mask]['amount'].sum()) if invested_mask.any() else 0.0

        # Calculate actual spending (excluding investments)
        actual_expense = total_expense - total_invested
        balance = total_income - actual_expense - total_invested

        # Update status bar with summary
        self.status['text'] = f"Приходи: {total_income:.2f} лв. | Разходи: {actual_expense:.2f} лв. | Инвестиции/Спестявания: {total_invested:.2f} лв. | Баланс: {balance:.2f} лв."

        # Update summary labels on Summary tab
        try:
            self.sum_income_var.set(f"Приходи: {total_income:.2f} лв.")
            self.sum_expense_var.set(f"Разходи: {actual_expense:.2f} лв.")
            self.sum_invested_var.set(f"Инвестиции/Спестявания: {total_invested:.2f} лв.")
            self.sum_balance_var.set(f"Баланс: {balance:.2f} лв.")
            self.sum_months_var.set(f"Месеци: {len(mt)}")
        except Exception:
            pass

        # Update category filter choices from data
        try:
            cats = []
            if not full_df.empty and 'category' in full_df:
                cats = sorted([c for c in full_df['category'].dropna().unique().tolist()])
            self.filter_category['values'] = [""] + cats
        except Exception:
            pass

        # Apply filters for display (date range, type, category, search)
        display_df = full_df.copy()
        # Date filters
        try:
            df_from = None
            df_to = None
            # All date filters now use Entry widgets
            if getattr(self, 'filter_date_from', None) and self.filter_date_from.get().strip():
                df_from = pd.to_datetime(self.filter_date_from.get().strip(), format='%Y-%m-%d', errors='coerce')
            if getattr(self, 'filter_date_to', None) and self.filter_date_to.get().strip():
                df_to = pd.to_datetime(self.filter_date_to.get().strip(), format='%Y-%m-%d', errors='coerce')
            if df_from is not None and not pd.isna(df_from):
                display_df = display_df[display_df['date'] >= df_from]
            if df_to is not None and not pd.isna(df_to):
                # include the whole day
                display_df = display_df[display_df['date'] <= (df_to + pd.Timedelta(days=1))]
        except Exception:
            pass

        # Type filter
        try:
            if getattr(self, 'filter_type', None) and self.filter_type.get():
                display_df = display_df[display_df['type'] == self.filter_type.get()]
        except Exception:
            pass

        # Category filter
        try:
            if getattr(self, 'filter_category', None) and self.filter_category.get():
                display_df = display_df[display_df['category'] == self.filter_category.get()]
        except Exception:
            pass

        # Search in notes
        try:
            if getattr(self, 'filter_search', None) and self.filter_search.get().strip():
                term = self.filter_search.get().strip().lower()
                display_df = display_df[display_df['note'].fillna('').str.lower().str.contains(term)]
        except Exception:
            pass

        # Insert filtered rows into the tree
        try:
            for _, row in display_df.sort_values(by='date', ascending=False).iterrows():
                self.tree.insert("", "end", values=(int(row.get('id', 0)), row.get('date').strftime('%d.%m.%Y %H:%M') if not pd.isna(row.get('date')) else '', row.get('type', ''), row.get('category', ''), f"{float(row.get('amount',0)):.2f}", row.get('note','')))
        except Exception:
            # fallback: iterate original rows
            for r in rows:
                self.tree.insert("", "end", values=(r["id"], r["date"], r["type"], r["category"], f"{r['amount']:.2f}", r["note"]))

        # Draw line chart (income/expense by month) in Summary tab
        try:

            if hasattr(self, 'line_canvas') and self.line_canvas:
                try:
                    self.line_canvas.get_tk_widget().destroy()
                except Exception:
                    pass
            fig_line = plt.Figure(figsize=(5.5,2), dpi=80)
            ax_line = fig_line.add_subplot(111)
            if not mt.empty:
                x = mt['month'].tolist()
                positions = list(range(len(x)))
                ax_line.plot(positions, mt['income'], marker='o', label='Приходи')
                ax_line.plot(positions, mt['expense'], marker='o', label='Разходи')
                ax_line.set_xticks(positions)
                ax_line.set_xticklabels(x, rotation=45, fontsize=8)
                ax_line.legend(fontsize=8)
                ax_line.set_title("Приходи и разходи по месеци", fontsize=10)
                fig_line.tight_layout()
            else:
                ax_line.text(0.5,0.5, "Няма данни", ha='center', va='center')
            self.line_canvas = FigureCanvasTkAgg(fig_line, master=self.line_chart_frame)
            self.line_canvas.get_tk_widget().pack(fill='both', expand=True)
            self.line_canvas.draw()
        except Exception:
            pass

        # Draw pie chart in Summary tab
        try:

            if hasattr(self, 'pie_canvas') and self.pie_canvas:
                try:
                    self.pie_canvas.get_tk_widget().destroy()
                except Exception:
                    pass
            fig_pie = plt.Figure(figsize=(5,2.5), dpi=80)
            ax_pie = fig_pie.add_subplot(111)
            breakdown = category_breakdown(full_df)
            if breakdown:
                labels = list(breakdown.keys())
                sizes = list(breakdown.values())
                ax_pie.pie(sizes, labels=labels, autopct='%1.1f%%')
                ax_pie.set_title("Разпределение на разходите")
            else:
                ax_pie.text(0.5,0.5, "Няма разходи", ha='center', va='center')
            self.pie_canvas = FigureCanvasTkAgg(fig_pie, master=self.pie_chart_frame)
            self.pie_canvas.get_tk_widget().pack(fill='both', expand=True)
            self.pie_canvas.draw()
        except Exception:
            pass

        # update summary labels
        try:
            self.sum_income_var.set(f"Приходи: {total_income:.2f} лв.")
            self.sum_expense_var.set(f"Разходи: {actual_expense:.2f} лв.")
            self.sum_invested_var.set(f"Инвестиции/Спестявания: {total_invested:.2f} лв.")
            self.sum_balance_var.set(f"Баланс: {balance:.2f} лв.")
            self.sum_months_var.set(f"Месеци: {len(mt)}")
        except Exception:
            pass

    def delete_selected(self, event=None):
        """Delete selected transaction(s) after confirmation."""
        sel = self.tree.selection()
        if not sel:
            return
        if not messagebox.askyesno("Изтриване", "Сигурни ли сте, че искате да изтриете избраната транзакция?"):
            return
        for s in sel:
            tid = int(self.tree.item(s)['values'][0])
            self.db.delete_transaction(tid)
        self.refresh_transactions()

    def _clear_filters(self):
        """Reset all log filters to current month (1st day to today) and refresh."""
        try:
            today = datetime.now().date()
            first_day_of_month = today.replace(day=1)
            if getattr(self, 'filter_date_from', None):
                # Clear and set default dates for text entry fields
                self.filter_date_from.delete(0, 'end')
                self.filter_date_from.insert(0, first_day_of_month.strftime('%Y-%m-%d'))
                self.filter_date_to.delete(0, 'end')
                self.filter_date_to.insert(0, today.strftime('%Y-%m-%d'))
            if getattr(self, 'filter_type', None):
                self.filter_type.set("")
            if getattr(self, 'filter_category', None):
                self.filter_category.set("")
            if getattr(self, 'filter_search', None):
                self.filter_search.delete(0, 'end')
        except Exception:
            pass
        self.refresh_transactions()

    def edit_selected(self, event=None):
        """Open the selected transaction for editing.
        Can be triggered by the Edit button or double-click on a row.
        """
        sel = self.tree.selection()
        if not sel:
            return
        # take the first selected item
        s = sel[0]
        vals = self.tree.item(s)['values']
        try:
            tid = int(vals[0])
        except Exception:
            return
        date = vals[1]
        ttype = vals[2]
        category = vals[3]
        amount = vals[4]
        note = vals[5]

        # open dialog prefilled
        dlg = AddTransactionDialog(self.root, initial=(date, ttype, category, amount, note), save_text="Запази")
        self.root.wait_window(dlg.top)
        if dlg.result:
            date2, ttype2, category2, amount2, note2 = dlg.result
            try:
                self.db.update_transaction(tid, date2, ttype2, category2, float(amount2), note2)
                self.status['text'] = "Транзакцията е обновена."
            except Exception as e:
                messagebox.showerror("Грешка", str(e))
            self.refresh_transactions()

    def generate_report(self):
        """Generate a comprehensive financial report and display it in a new window."""
        # Load all transactions
        rows = self.db.get_transactions(limit=10000)
        df = transactions_to_df(rows)
        mt = monthly_totals(df)
        
        # Calculate total invested/savings
        total_invested = 0
        if not df.empty:
            invested_mask = (df['type'] == 'expense') & (df['category'] == 'Инвестиции')
            total_invested = float(df[invested_mask]['amount'].sum()) if invested_mask.any() else 0.0
        
        # Prepare summary data
        total_expense_all = float(mt['expense'].sum()) if not mt.empty else 0.0
        actual_expense = total_expense_all - total_invested
        
        summary = {
            "total_income": float(mt['income'].sum()) if not mt.empty else 0.0,
            "total_expense_actual": actual_expense,
            "total_invested": total_invested,
            "total_expense_all": total_expense_all,
            "months_count": len(mt),
            "monthly_data": mt.to_dict('records') if not mt.empty else []
        }
        
        # Calculate category breakdown for current month
        today = datetime.now().date()
        first_day_of_month = today.replace(day=1)
        current_month_start = pd.to_datetime(first_day_of_month)
        current_month_end = current_month_start + pd.Timedelta(days=32)
        
        if not df.empty:
            current_month_df = df[(df['date'] >= current_month_start) & (df['date'] < current_month_end)]
        else:
            current_month_df = df
        
        breakdown = category_breakdown(current_month_df)
        summary['category_breakdown'] = breakdown
        
        # Calculate category breakdown for each month
        monthly_breakdowns = {}
        if not df.empty:
            df['month'] = df['date'].dt.to_period('M').astype(str)
            for month in df['month'].unique():
                month_df = df[df['month'] == month]
                monthly_breakdowns[month] = category_breakdown(month_df)
        summary['monthly_breakdowns'] = monthly_breakdowns
        
        # Display report in new window
        ReportWindow(self.root, summary)


class ReportWindow:
    """Window for displaying and exporting the financial report."""
    
    def __init__(self, parent, summary):
        """Initialize report window with summary data."""
        self.top = tk.Toplevel(parent)
        self.top.title("Финансов отчет")
        self.top.geometry("700x600")
        self.summary = summary
        
        # Generate and display report text
        report_text = self._generate_report_text()
        
        # Frame for buttons at the top
        btn_frame = ttk.Frame(self.top)
        btn_frame.pack(fill='x', padx=8, pady=8)
        ttk.Button(btn_frame, text="Запази като файл", command=self._save_report).pack(side='left', padx=4)
        ttk.Button(btn_frame, text="Затвори", command=self.top.destroy).pack(side='left', padx=4)
        
        # Text widget with scrollbar for displaying report
        text_frame = ttk.Frame(self.top)
        text_frame.pack(fill='both', expand=True, padx=8, pady=8)
        
        scrollbar = ttk.Scrollbar(text_frame)
        scrollbar.pack(side='right', fill='y')
        
        self.text_widget = tk.Text(text_frame, wrap='word', yscrollcommand=scrollbar.set)
        self.text_widget.pack(fill='both', expand=True)
        scrollbar.config(command=self.text_widget.yview)
        
        # Insert report text
        self.text_widget.insert('1.0', report_text)
        self.text_widget.config(state='disabled')
    
    def _generate_report_text(self):
        """Generate formatted report text from summary data using exporter module."""
        return export_report_text(self.summary)
    
    def _save_report(self):
        """Save report to a file."""
        path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="finance_report.txt")
        if path:
            try:
                export_report_text(self.summary, path)
                messagebox.showinfo("Успешно", f"Отчет запазен: {path}")
            except Exception as e:
                messagebox.showerror("Грешка", f"Не можах да запазя отчета: {str(e)}")


class AddTransactionDialog:
    def __init__(self, parent, initial=None, save_text="Добави"):
        """Dialog for adding or editing a transaction.
        If `initial` is provided it should be a tuple: (date, type, category, amount, note)
        """
        top = self.top = tk.Toplevel(parent)
        top.title("Добавяне на транзакция" if initial is None else "Редактиране на транзакция")
        self.result = None
        # initial values (include time)
        default_date = datetime.now().strftime("%Y-%m-%d %H:%M")
        if initial:
            date_init, type_init, cat_init, amount_init, note_init = initial
        
            # if stored date lacks time (only YYYY-MM-DD), append current time so user can edit it
            try:
                # already has time?
                datetime.strptime(date_init, "%Y-%m-%d %H:%M")
            except Exception:
                try:
                    # try date-only and append current HH:MM
                    d = datetime.strptime(date_init, "%Y-%m-%d")
                    now = datetime.now()
                    date_init = f"{d.strftime('%Y-%m-%d')} {now.strftime('%H:%M')}"
                except Exception:
                    # fallback to current datetime
                    date_init = default_date
        else:
            date_init, type_init, cat_init, amount_init, note_init = default_date, "expense", "Храна", "0.00", ""

        ttk.Label(top, text="Дата (изберете от календара) и час").grid(row=0, column=0, padx=4, pady=4, sticky='w')
        # prepare date and time components from initial value
        try:
            dt_obj = datetime.strptime(date_init, "%Y-%m-%d %H:%M")
        except Exception:
            try:
                # try date-only and append current HH:MM
                d_only = datetime.strptime(date_init, "%Y-%m-%d")
                now = datetime.now()
                dt_obj = d_only.replace(hour=now.hour, minute=now.minute)
            except Exception:
                dt_obj = datetime.now()

        date_only_str = dt_obj.strftime("%Y-%m-%d")
        hour_str = dt_obj.strftime("%H")
        minute_str = dt_obj.strftime("%M")

        # Date entry widget
        if DateEntry:
            # DateEntry displays a calendar popup with better navigation
            self.date_widget = DateEntry(top, date_pattern='yyyy-MM-dd', 
                                        background='darkblue', foreground='white',
                                        borderwidth=2)
            try:
                # set_date expects a date object
                self.date_widget.set_date(dt_obj.date())
            except Exception:
                pass
            self.date_widget.grid(row=0, column=1, padx=4, pady=4, sticky='w')
            self.use_date_widget = True
        else:
            # fallback to text entry 
            self.date_var = tk.StringVar(value=date_only_str)
            ttk.Entry(top, textvariable=self.date_var).grid(row=0, column=1, padx=4, pady=4)
            self.use_date_widget = False

        # Hour and minute spinboxes
        ttk.Label(top, text="Час").grid(row=0, column=2, padx=2, pady=4, sticky='w')
        self.hour_var = tk.StringVar(value=hour_str)
        tk.Spinbox(top, from_=0, to=23, textvariable=self.hour_var, width=3, format="%02.0f").grid(row=0, column=3, padx=2, pady=4)
        ttk.Label(top, text="Мин").grid(row=0, column=4, padx=2, pady=4, sticky='w')
        self.min_var = tk.StringVar(value=minute_str)
        tk.Spinbox(top, from_=0, to=59, textvariable=self.min_var, width=3, format="%02.0f").grid(row=0, column=5, padx=2, pady=4)

        ttk.Label(top, text="Тип").grid(row=1, column=0, padx=4, pady=4, sticky='w')
        self.type_var = tk.StringVar(value=type_init)
        self.type_cb = ttk.Combobox(top, textvariable=self.type_var, values=["expense","income"], state='readonly')
        self.type_cb.grid(row=1, column=1, padx=4, pady=4)

        # Category lists
        self.expense_categories = ["Храна","Транспорт","Режийни","Развлечения","Здраве","Образование","Инвестиции","Друго"]
        self.income_categories = ["Заплата","Подаръци","Други приходи","Друго"]

        ttk.Label(top, text="Категория").grid(row=2, column=0, padx=4, pady=4, sticky='w')
        self.cat_var = tk.StringVar(value=cat_init)
        # choose initial set based on type
        initial_cat_values = self.expense_categories if type_init == 'expense' else self.income_categories
        self.cat_cb = ttk.Combobox(top, textvariable=self.cat_var, values=initial_cat_values, state='readonly')
        self.cat_cb.grid(row=2, column=1, padx=4, pady=4)
        # update category options when type changes
        self.type_cb.bind('<<ComboboxSelected>>', self._on_type_change)

        ttk.Label(top, text="Сума").grid(row=3, column=0, padx=4, pady=4, sticky='w')
        self.amount_var = tk.StringVar(value=str(amount_init))
        ttk.Entry(top, textvariable=self.amount_var).grid(row=3, column=1, padx=4, pady=4)

        ttk.Label(top, text="Бележка").grid(row=4, column=0, padx=4, pady=4, sticky='w')
        self.note_var = tk.StringVar(value=note_init)
        ttk.Entry(top, textvariable=self.note_var).grid(row=4, column=1, padx=4, pady=4)

        bframe = ttk.Frame(top)
        bframe.grid(row=5, column=0, columnspan=2, pady=8)
        ttk.Button(bframe, text=save_text, command=self.on_add).pack(side='left', padx=4)
        ttk.Button(bframe, text="Откажи", command=self.top.destroy).pack(side='left', padx=4)

    def on_add(self):
        """Validate and save the transaction."""
        # Extract date 
        if self.use_date_widget:
            try:
                date_obj = self.date_widget.get_date()
                date_raw = date_obj.strftime("%Y-%m-%d")
            except Exception:
                messagebox.showerror("Невалидни данни", "Неможе да се прочета датата от календара.")
                return
        else:
            date_raw = self.date_var.get().strip()

        # Extract and validate hour and minute
        try:
            hour = int(self.hour_var.get())
            minute = int(self.min_var.get())
            if not (0 <= hour <= 23 and 0 <= minute <= 59):
                raise ValueError("Invalid hour or minute")
        except Exception:
            messagebox.showerror("Невалидни данни", "Часът трябва да бъде 0-23, минутите 0-59.")
            return

        ttype = self.type_var.get()
        category = self.cat_var.get()
        amount = self.amount_var.get()
        note = self.note_var.get()
        
        # Validate and format the transaction
        try:
            dt = datetime.strptime(date_raw, "%Y-%m-%d")
            dt = dt.replace(hour=hour, minute=minute)
            date = dt.strftime("%Y-%m-%d %H:%M")
            float(amount)  # Validate amount is numeric
        except Exception as e:
            messagebox.showerror("Невалидни данни", "Провери датата/сумата.")
            return
        
        self.result = (date, ttype, category, amount, note)
        self.top.destroy()

    def _on_type_change(self, event=None):
        """Update category options when transaction type (expense/income) changes."""
        t = self.type_var.get()
        if t == 'expense':
            vals = self.expense_categories
        else:
            vals = self.income_categories
        
        # Update category dropdown values
        self.cat_cb['values'] = vals
        # Set to first category if current one not in new list
        cur = self.cat_var.get()
        if cur not in vals:
            self.cat_var.set(vals[0] if vals else '')
