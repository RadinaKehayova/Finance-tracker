# main.py

import tkinter as tk
from ui import FinanceUI

def main():
    """Initialize and run the personal finance tracker application.
    """
    root = tk.Tk()
    root.geometry("1000x700")  
    app = FinanceUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()