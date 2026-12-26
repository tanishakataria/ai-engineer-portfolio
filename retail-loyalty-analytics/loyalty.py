"""Normalize retail exports, model points and calculate channel KPIs."""
from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import date
import pandas as pd

CHANNELS = {"register": "pos.csv", "online": "web.csv", "app": "mobile.csv"}
COLUMNS = ["event_id", "customer_id", "date", "channel", "kind",
           "order_id", "amount_cents", "requested_points"]
MAPPINGS = {
    "register": dict(zip(["receipt", "member", "day", "action", "order", "total", "reward_request"],
                         [c for c in COLUMNS if c != "channel"])),
    "online": dict(zip(["record_id", "account", "created", "event", "order_ref", "net", "points_requested"],
                       [c for c in COLUMNS if c != "channel"])),
    "app": dict(zip(["id", "user", "timestamp", "type", "basket", "amount", "redeem"],
                    [c for c in COLUMNS if c != "channel"])),
}
TYPES = {"sale": "purchase", "purchase": "purchase", "refund": "return",
         "return": "return", "redeem": "redemption", "reward": "redemption", "redemption": "redemption"}

def cents(text):
    """Exact two-decimal conversion; reject currency ambiguity and negative amounts."""
    try:
        val = Decimal(str(text).strip().replace("$", "")) * 100
        if not val.is_finite() or val < 0 or val != val.to_integral_value():
            raise ValueError("amount must be nonnegative, in USD with at most two decimals")
        return int(val)
    except (InvalidOperation, OverflowError) as exc:
        raise ValueError(f"invalid amount: {text}") from exc

def normalize(folder):
    pieces = []
    for channel, filename in CHANNELS.items():
        df = pd.read_csv(Path(folder) / filename, dtype=str, keep_default_na=False)
        df = df.rename(columns=MAPPINGS[channel])
        df["channel"] = channel
        df = df[COLUMNS].copy()
        for c in ["event_id", "customer_id", "order_id"]:
            df[c] = df[c].str.strip()
        df["kind"] = df["kind"].str.strip().str.lower().map(TYPES)
        df["date"] = df["date"].map(lambda s: date.fromisoformat(s.strip()).isoformat())
        df["amount_cents"] = df["amount_cents"].map(cents)
        df["requested_points"] = df["requested_points"].map(lambda s: int(s or 0))
        pieces.append(df)
    raw = pd.concat(pieces, ignore_index=True)
    df = raw.drop_duplicates().copy()
    if df.event_id.duplicated().any():
        raise ValueError("conflicting duplicate event IDs")
    if df.kind.isna().any() or (df[["event_id", "customer_id"]] == "").any().any():
        raise ValueError("missing ID or invalid event type")
    if (df.requested_points < 0).any():
        raise ValueError("negative redemption request")
    for row in df.itertuples(index=False):
        if row.kind == "redemption":
            if row.amount_cents or row.order_id or row.requested_points <= 0:
                raise ValueError("invalid redemption")
        elif not row.order_id or row.amount_cents <= 0 or row.requested_points:
            raise ValueError("invalid purchase/return")
    df = df.sort_values(["date", "event_id"]).reset_index(drop=True)
    return df, len(raw) - len(df)

def model(events, rate=2):
    """Simulate point issuance, clawback and approved redemption at fixed demand.
    Rate is integer points per USD. Returns reverse cumulative earned points,
    using remaining order value to avoid rounding drift. Negative balances are debt.
    """
    if not isinstance(rate, int) or rate < 0:
        raise ValueError("rate must be a nonnegative integer")
    orders, balances, rows = {}, {}, []
    for r in events.sort_values(["date", "event_id"]).itertuples(index=False):
        issued = reversed_points = redeemed = 0
        opening = balances.get(r.customer_id, 0)
        if r.kind == "purchase":
            if r.order_id in orders:
                raise ValueError("duplicate purchase order")
            orders[r.order_id] = (r.customer_id, r.amount_cents)
            issued = r.amount_cents * rate // 100
        elif r.kind == "return":
            if r.order_id not in orders:
                raise ValueError("return without preceding purchase")
            owner, remaining = orders[r.order_id]
            if owner != r.customer_id or r.amount_cents > remaining:
                raise ValueError("invalid return customer or amount")
            new_remaining = remaining - r.amount_cents
            reversed_points = remaining * rate // 100 - new_remaining * rate // 100
            orders[r.order_id] = (owner, new_remaining)
        else:
            redeemed = min(max(opening, 0), r.requested_points)
        delta = issued - reversed_points - redeemed
        balances[r.customer_id] = opening + delta
        rows.append({**r._asdict(), "issued": issued, "reversed": reversed_points,
                     "redeemed": redeemed, "point_delta": delta,
                     "balance": balances[r.customer_id]})
    return pd.DataFrame(rows)

def monthly(ledger):
    tmp = ledger.assign(month=ledger.date.str[:7],
        purchase_cents=ledger.amount_cents.where(ledger.kind == "purchase", 0),
        return_cents=ledger.amount_cents.where(ledger.kind == "return", 0),
        purchases=(ledger.kind == "purchase").astype(int),
        returns=(ledger.kind == "return").astype(int),
        redemption_requests=(ledger.kind == "redemption").astype(int))
    summary = tmp.groupby(["month", "channel"], as_index=False).agg(
        purchases=("purchases", "sum"), returns=("returns", "sum"),
        redemption_requests=("redemption_requests", "sum"),
        purchase_cents=("purchase_cents", "sum"), return_cents=("return_cents", "sum"),
        issued=("issued", "sum"), reversed=("reversed", "sum"),
        requested_points=("requested_points", "sum"), redeemed=("redeemed", "sum"),
        customers=("customer_id", "nunique"))
    summary["net_sales_cents"] = summary.purchase_cents - summary.return_cents
    return summary

def compare(events, baseline=2, proposed=3):
    rows = []
    for rate in (baseline, proposed):
        ledger = model(events, rate)
        for month, group in ledger.groupby(ledger.date.str[:7]):
            rows.append({"month": month, "rate": rate,
                "issued": int(group.issued.sum()), "reversed": int(group.reversed.sum()),
                "requested": int(group.requested_points.sum()),
                "redeemed": int(group.redeemed.sum()),
                "net_points_change": int(group.point_delta.sum())})
    return pd.DataFrame(rows)
