# Retail Loyalty & Payments Analytics

A reproducible, **synthetic-data portfolio demonstration** of transaction analytics for a multi-channel retail rewards program. It is not an implementation for Kiteback or another employer and is not evidence of prior client or production experience.

## Three projects

| Project | Business question | Deliverable |
|---|---|---|
| [1. Rewards rule simulator](loyalty.py) | How would 2 vs. 3 points per dollar change point issuance, returns, redemption and balances? | [Rate scenarios](outputs/rate_scenarios.csv) |
| [2. Transaction reconciliation](reconciliation.sql) | Which transactions disagree with the settlement file, and why? | [Exception report](outputs/exceptions.csv) |
| [3. Monthly loyalty dashboard](dashboard.py) | How do register, online and app purchases, returns and points compare? | [Dashboard HTML source/download](outputs/dashboard.html) · [Monthly KPIs](outputs/monthly_kpis.csv) |

Download the dashboard HTML and open it in a browser; GitHub's file preview will not run inline JavaScript. The dashboard has a month selector and needs no network or API keys.

## Reproduce in two commands

Python 3.10+; from this folder:

```bash
python -m pip install -r requirements.txt
python run.py
python -m unittest discover -s tests -v
```

Open `outputs/dashboard.html` locally. The run creates reproducible CSV inputs in `data/`, normalized event-level transactions, point ledgers, channel/month KPIs, simulation summaries, the full settlement reconciliation and a short findings note. Use `python run.py --use-existing --data data --out outputs` to analyze exports adapted to the documented schema.

## Pipeline

```mermaid
flowchart LR
    POS[Register CSV] --> N[Normalize & validate]
    WEB[Online CSV] --> N
    APP[App CSV] --> N
    N --> L[Event-level rewards ledger]
    L --> S[What-if model: 2 vs 3 points/$]
    L --> R[SQLite full-outer reconciliation]
    SET[Settlement CSV] --> R
    L --> K[Monthly channel KPIs]
    S --> D[HTML dashboard & findings]
    R --> D
    K --> D
```

### Data dictionary

The generator produces 480 fictional purchase orders with associated returns and redemption requests. Each checkout uses a different column naming convention and event vocabulary. `MAPPINGS` in `loyalty.py` defines the canonical mapping.

| Canonical field | Meaning |
|---|---|
| event_id | Globally unique event key |
| customer_id | Fictional loyalty member identifier |
| date | ISO event date |
| channel | register, online, app |
| kind | purchase, return, redemption |
| order_id | Purchase order identifier; required for returns |
| amount_cents | Nonnegative integer USD cents; zero for redemption |
| requested_points | Integer point request; zero for purchase or return |

The raw amount is decimal USD and converted to exact integer cents. Exact normalized duplicate rows are removed; conflicting event IDs, invalid returns or duplicate settlement keys fail validation rather than silently overwriting data. Order ownership and cumulative return limits are checked in chronological order. For same-day events, globally increasing IDs establish order; a production dataset should use authoritative timestamps.

### 1. Rewards rule simulation

- Earn whole points per order using floor(amount in cents × rate / 100).
- On a return, reverse the difference between the points for the previous and remaining order value, preventing rounding drift across multiple partial returns.
- Redemptions are capped at the nonnegative available customer balance. Subsequent returns can create a negative points balance (debt).
- Hold historical purchases, returns and redemption requests fixed between the two rule scenarios. This is a mechanical scenario and does **not** predict changes in customer behavior.

Worked example: an $85 purchase earns 170 points at 2 points/$; a $12 return reverses 24 points. A request to redeem 150 points approves 146 and leaves 0. At 3 points/$ the same history issues 255, reverses 36, approves 150 and leaves 69.

### 2. SQL settlement reconciliation

Use SQLite to join the expected ledger and settlement rows through the union of event keys. Classify each event as matched, missing, unexpected, or mismatched; retain separate flags for amount, customer, points delta and cumulative balance. Use unique indexes to prevent many-to-many joins.

The synthetic settlement is deliberately derived from the baseline ledger and then corrupted. These tests measure whether the comparison catches planted exceptions, not whether an independent payment processor matches the rewards system.

### 3. Monthly program dashboard

The dashboard displays purchase and return event counts, net sales, issued and redeemed points, customer counts per channel, what-if scenarios and overall settlement quality. The CSVs can also be imported into Power BI or Tableau; a native Power BI/Tableau workbook is not supplied.

## Verified example results (seed 42)

- 764 exported rows, 761 unique events; 3 exact duplicates removed.
- 762 union settlement keys: 756 matched, 4 field mismatches, 1 missing settlement and 1 unexpected settlement.
- August: increasing the earning rate from 2 to 3 points/$ produces 47,406 → 71,150 issued points and 11,300 → 11,974 redeemed points, at fixed demand.
- Seven automated unit tests cover money precision, return rounding, redemption limits, invalid returns, aggregation, conflicting duplicates and seeded settlement discrepancies.

[Program findings and limitations](outputs/findings.txt)

## Important limitations

No actual payments, customer identities or business results are represented. Opening balances are zero; no reward tiers, points expiration, fees, currencies other than USD, chargebacks, timezone or delayed-settlement rules are modeled. Channel customer counts overlap. Returns are attributed to the event month/channel, not original purchase cohort; November is a partial month of follow-up events. Production reconciliation must account for timing differences, independent source systems, and agreed data contracts.
