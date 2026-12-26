"""Deterministic fictional exports. No private or real consumer records."""
import csv, random
from datetime import date, timedelta
from pathlib import Path
from loyalty import CHANNELS, MAPPINGS, normalize, model

def generate(folder, seed=42):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    records = []
    customers = [f"C{i:03d}" for i in range(1, 65)]
    channels = list(CHANNELS)
    def add(day, customer, channel, kind, order="", amount=0, request=0):
        records.append(dict(event_id=f"E{len(records)+1:05d}", customer_id=customer,
            date=day.isoformat(), channel=channel, kind=kind, order_id=order,
            amount_cents=amount, requested_points=request))
    for i in range(480):
        day = date(2026, 8, 1) + timedelta(days=i % 91)
        customer = rng.choice(customers); channel = rng.choice(channels)
        order = f"O{i:04d}"; amount = rng.randrange(1000, 24000)
        add(day, customer, channel, "purchase", order, amount)
        if rng.random() < .24:
            add(day+timedelta(days=rng.randrange(1, 4)), customer, rng.choice(channels),
                "return", order, rng.randrange(100, amount + 1))
        if rng.random() < .35:
            add(day+timedelta(days=rng.randrange(0, 3)), customer, rng.choice(channels),
                "redemption", request=rng.choice([50,100,150,200,300]))
    # Export each checkout with its own field names and action vocabulary.
    for channel, filename in CHANNELS.items():
        reverse = {v: k for k, v in MAPPINGS[channel].items()}
        rows = []
        aliases = {"purchase": "sale", "return": "refund", "redemption": "reward"}
        for r in records:
            if r["channel"] != channel: continue
            entry = {reverse[k]: v for k,v in r.items() if k != "channel"}
            entry[reverse["amount_cents"]] = f'{r["amount_cents"]/100:.2f}'
            if channel == "register": entry[reverse["kind"]] = aliases[r["kind"]]
            if channel == "app": entry[reverse["kind"]] = r["kind"].upper()
            rows.append(entry)
        rows.append(dict(rows[0]))  # exactly one duplicated export row per system
        rng.shuffle(rows)
        with (folder / filename).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(reverse.values()))
            writer.writeheader(); writer.writerows(rows)
    events, _ = normalize(folder)
    ledger = model(events, 2)
    settlement = ledger[["event_id","customer_id","amount_cents","point_delta","balance"]].copy()
    # Seed known mismatches to validate detection, not a second independent ledger.
    settlement.loc[settlement.index[4], "point_delta"] += 12
    settlement.loc[settlement.index[8], "amount_cents"] += 100
    settlement.loc[settlement.index[12], "balance"] += 17
    settlement.loc[settlement.index[16], "customer_id"] = "C999"
    settlement = settlement.drop(settlement.index[21])
    settlement.loc[len(ledger)+1] = ["E_ORPHAN","C001",1000,20,20]
    settlement.to_csv(folder / "settlement.csv", index=False)
