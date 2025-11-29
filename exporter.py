# exporter.py

import pandas as pd
from datetime import datetime


def export_report_text(summary: dict, path=None):
    """Generate financial report text and optionally save to file."""
    lines = []
    
    lines.append("=" * 60)
    lines.append("ФИНАНСОВ ОТЧЕТ")
    lines.append("=" * 60)
    lines.append(f"Генериран на: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")
    lines.append("")
    
    # Summary totals
    lines.append("ОБОБЩЕНА ИНФОРМАЦИЯ")
    lines.append("-" * 60)
    lines.append(f"Общо приходи:              {summary.get('total_income', 0):.2f} лв.")
    lines.append(f"Разходи (без инвестиции):  {summary.get('total_expense_actual', 0):.2f} лв.")
    lines.append(f"Инвестиции/Спестявания:    {summary.get('total_invested', 0):.2f} лв.")
    lines.append(f"Общо разходи:              {summary.get('total_expense_all', 0):.2f} лв.")
    balance = summary.get('total_income', 0) - summary.get('total_expense_actual', 0) - summary.get('total_invested', 0)
    lines.append(f"Баланс:                    {balance:.2f} лв.")
    lines.append(f"Брой месеци:               {summary.get('months_count', 0)}")
    lines.append("")
    
    # Monthly breakdown with category details
    monthly_data = summary.get('monthly_data', [])
    if monthly_data:
        lines.append("МЕСЕЧЕН ПРЕГЛЕД")
        lines.append("-" * 60)
        
        # Bulgarian month name mapping
        bulgarian_months = {
            "January": "Януари", "February": "Февруари", "March": "Март",
            "April": "Април", "May": "Май", "June": "Юни",
            "July": "Юли", "August": "Август", "September": "Септември",
            "October": "Октомври", "November": "Ноември", "December": "Декември"
        }
        
        for month_record in monthly_data:
            month_str = month_record['month']
            try:
                month_obj = datetime.strptime(month_str, "%Y-%m")
                english_month = month_obj.strftime("%B")
                month_bg = bulgarian_months.get(english_month, month_str)
                month_year = month_obj.strftime("%Y")
                month_name_bg = f"{month_bg} {month_year}"
            except:
                month_name_bg = month_str
            
            income = month_record.get('income', 0)
            expense = month_record.get('expense', 0)
            balance = month_record.get('balance', 0)
            lines.append(f"\n{month_name_bg}:")
            lines.append(f"  Приходи:   {income:>10.2f} лв.")
            lines.append(f"  Разходи:   {expense:>10.2f} лв.")
            lines.append(f"  Баланс:    {balance:>10.2f} лв.")
    
    lines.append("")
    
    # Category distribution for current month
    breakdown = summary.get('category_breakdown', {})
    if breakdown:
        lines.append("РАЗПРЕДЕЛЕНИЕ НА РАЗХОДИТЕ ПО КАТЕГОРИЯ")
        lines.append("-" * 60)
        for category, percentage in sorted(breakdown.items(), key=lambda x: x[1], reverse=True):
            lines.append(f"  {category:<25} {percentage:>6.1f}%")
        lines.append("")
    
    lines.append("=" * 60)
    
    report_text = "\n".join(lines)
    
    # Write to file if path provided
    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(report_text)
    
    return report_text
