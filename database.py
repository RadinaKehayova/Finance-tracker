# database.py

import sqlite3
from datetime import datetime
from typing import List, Tuple, Optional

DB_NAME = "finance.db"

# SQL to create transactions table with constraints
CREATE_SQL = """
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    type TEXT CHECK(type IN ('income','expense')) NOT NULL,
    category TEXT,
    amount REAL NOT NULL,
    note TEXT
);
"""

class Database:
    """SQLite database interface for transaction management."""
    
    def __init__(self, db_path: str = DB_NAME):
        """Initialize database connection."""
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._ensure_tables()

    def _ensure_tables(self):
        """Create tables if they don't exist."""
        cur = self.conn.cursor()
        cur.execute(CREATE_SQL)
        self.conn.commit()

    def add_transaction(self, date: str, ttype: str, category: str, amount: float, note: str = "") -> int:
        """Add a new transaction to the database."""
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO transactions (date, type, category, amount, note) VALUES (?, ?, ?, ?, ?)",
            (date, ttype, category, amount, note)
        )
        self.conn.commit()
        return cur.lastrowid

    def get_transactions(self, limit: Optional[int] = None) -> List[sqlite3.Row]:
        """Retrieve all transactions, ordered by date (most recent first)."""
        cur = self.conn.cursor()
        q = "SELECT * FROM transactions ORDER BY date DESC, id DESC"
        if limit:
            q += f" LIMIT {int(limit)}"
        cur.execute(q)
        return cur.fetchall()

    def delete_transaction(self, tid: int):
        """Delete transaction by ID."""
        cur = self.conn.cursor()
        cur.execute("DELETE FROM transactions WHERE id = ?", (tid,))
        self.conn.commit()

    def get_monthly_summary(self) -> List[Tuple[str, float, float]]:
        """Returns list of (month, total_income, total_expense) tuples. Month format: YYYY-MM."""
        cur = self.conn.cursor()
        cur.execute("""
        SELECT substr(date,1,7) as month,
               SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as income,
               SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expense
        FROM transactions
        GROUP BY month
        ORDER BY month
        """)
        return cur.fetchall()

    def update_transaction(self, tid: int, date: str, ttype: str, category: str, amount: float, note: str = ""):
        """Update an existing transaction by ID."""
        cur = self.conn.cursor()
        cur.execute(
            "UPDATE transactions SET date = ?, type = ?, category = ?, amount = ?, note = ? WHERE id = ?",
            (date, ttype, category, amount, note, tid)
        )
        self.conn.commit()

    def close(self):
        """Close database connection."""
        self.conn.close()
