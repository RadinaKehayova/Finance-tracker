# analytics.py

import numpy as np
import pandas as pd
from typing import Dict, Tuple, List
from database import Database
from datetime import datetime

def transactions_to_df(rows) -> pd.DataFrame:
    """Convert database transaction rows to pandas DataFrame with parsed dates."""
    if not rows:
        return pd.DataFrame(columns=["id","date","type","category","amount","note"])
    df = pd.DataFrame([dict(r) for r in rows])
    
    # Parse mixed date formats robustly (supports 'YYYY-MM-DD HH:MM' and 'YYYY-MM-DD')
    def _parse_date(v):
        if pd.isna(v):
            return pd.NaT
        if isinstance(v, datetime):
            return v
        s = str(v).strip()
        # Try known formats first
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                return datetime.strptime(s, fmt)
            except Exception:
                continue
        # Fallback to pandas parser
        try:
            return pd.to_datetime(s, errors='coerce')
        except Exception:
            return pd.NaT

    df['date'] = df['date'].apply(_parse_date)
    return df

def monthly_totals(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate monthly income, expense, and balance totals."""
    if df.empty:
        return pd.DataFrame(columns=["month","income","expense","balance"])
    df['month'] = df['date'].dt.to_period('M').astype(str)
    gp = df.groupby(['month','type'])['amount'].sum().unstack(fill_value=0).reset_index()
    gp.columns.name = None
    gp['income'] = gp.get('income', 0)
    gp['expense'] = gp.get('expense', 0)
    gp['balance'] = gp['income'] - gp['expense']
    return gp[['month','income','expense','balance']]

def category_breakdown(df: pd.DataFrame) -> Dict[str, float]:
    """Calculate percentage distribution of expenses by category."""
    if df.empty:
        return {}
    exp = df[df['type']=='expense']
    s = exp.groupby('category')['amount'].sum()
    total = s.sum()
    if total == 0:
        return {}
    return (s / total * 100).to_dict()
