"""Reconcile source event ledger against settlement. Reject duplicate settlement IDs."""
from pathlib import Path
import sqlite3
import pandas as pd

def reconcile(ledger, settlement):
    fields = ["event_id", "customer_id", "amount_cents", "point_delta", "balance"]
    settlement = settlement[fields].copy()
    if settlement.isna().any().any() or settlement.event_id.duplicated().any():
        raise ValueError("missing settlement values or duplicate event IDs")
    for c in ["amount_cents", "point_delta", "balance"]:
        vals = pd.to_numeric(settlement[c], errors="raise")
        if (vals % 1 != 0).any(): raise ValueError(f"non-integer {c}")
        settlement[c] = vals.astype("int64")
    with sqlite3.connect(":memory:") as conn:
        ledger[fields + ["date","channel"]].to_sql("expected", conn, index=False)
        settlement.to_sql("settlement", conn, index=False)
        conn.execute("CREATE UNIQUE INDEX e_id ON expected(event_id)")
        conn.execute("CREATE UNIQUE INDEX s_id ON settlement(event_id)")
        sql = Path(__file__).with_name("reconciliation.sql").read_text()
        return pd.read_sql_query(sql, conn)
