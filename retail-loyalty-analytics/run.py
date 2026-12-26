from pathlib import Path
import argparse
import pandas as pd
from generate_data import generate
from loyalty import normalize, model, compare, monthly
from reconcile import reconcile
from dashboard import render

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, default=Path("data"))
    p.add_argument("--out", type=Path, default=Path("outputs"))
    p.add_argument("--use-existing", action="store_true", help="Read existing exports instead of generating demo data")
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if not args.use_existing: generate(args.data)
    events, duplicates = normalize(args.data)
    ledger = model(events, 2)
    settlement = pd.read_csv(args.data / "settlement.csv", dtype={"event_id": str, "customer_id": str})
    checks = reconcile(ledger, settlement)
    exceptions = checks[checks.status != "matched"]
    kpis = monthly(ledger)
    scenarios = compare(events)
    for name, frame in [("normalized_transactions", events), ("ledger", ledger), ("monthly_kpis", kpis),
                        ("rate_scenarios", scenarios), ("reconciliation", checks), ("exceptions", exceptions)]:
        frame.to_csv(args.out / f"{name}.csv", index=False)
    render(kpis, scenarios, checks, duplicates, args.out / "dashboard.html")
    notes = [f"Normalized events: {len(events)}; exact duplicate rows removed: {duplicates}.",
             f"Settlement exceptions: {len(exceptions)} out of {len(checks)} union event keys.",
             "Exceptions by type: " + str(exceptions.status.value_counts().to_dict()) + ".",
             "Comparison holds the transaction history and redemption requests fixed.",
             "Synthetic data: not evidence of actual customer behavior, retailer revenue, fraud, or causal effects.",
             "Reporting uses event date and USD cents; partial returns reverse only net order value.",
             "Customer counts are channel-specific and are not additive across channels.",
             "October may include early November follow-up events; the final month is partial."]
    (args.out / "findings.txt").write_text("\n".join(notes) + "\n")
    print("\n".join(notes))

if __name__ == "__main__":
    main()
