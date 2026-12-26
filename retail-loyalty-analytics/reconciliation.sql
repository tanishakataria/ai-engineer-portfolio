-- Full outer reconciliation using the union of distinct event keys (SQLite).
-- Missing data is classified before field comparison; preserve each discrepancy.
WITH keys AS (
  SELECT event_id FROM expected
  UNION
  SELECT event_id FROM settlement
)
SELECT k.event_id, COALESCE(e.date,'') AS event_date,
       COALESCE(e.channel,'unknown') AS channel,
       e.customer_id AS expected_customer, s.customer_id AS settled_customer,
       e.amount_cents AS expected_amount, s.amount_cents AS settled_amount,
       e.point_delta AS expected_points, s.point_delta AS settled_points,
       e.balance AS expected_balance, s.balance AS settled_balance,
       CASE WHEN e.event_id IS NULL THEN 'unexpected_settlement'
            WHEN s.event_id IS NULL THEN 'missing_settlement'
            WHEN e.customer_id <> s.customer_id OR e.amount_cents <> s.amount_cents
              OR e.point_delta <> s.point_delta OR e.balance <> s.balance
            THEN 'field_mismatch' ELSE 'matched' END AS status,
       CASE WHEN e.event_id IS NULL OR s.event_id IS NULL THEN NULL
            ELSE e.customer_id <> s.customer_id END AS customer_mismatch,
       CASE WHEN e.event_id IS NULL OR s.event_id IS NULL THEN NULL
            ELSE e.amount_cents <> s.amount_cents END AS amount_mismatch,
       CASE WHEN e.event_id IS NULL OR s.event_id IS NULL THEN NULL
            ELSE e.point_delta <> s.point_delta END AS points_mismatch,
       CASE WHEN e.event_id IS NULL OR s.event_id IS NULL THEN NULL
            ELSE e.balance <> s.balance END AS balance_mismatch
FROM keys k LEFT JOIN expected e USING(event_id)
            LEFT JOIN settlement s USING(event_id)
ORDER BY k.event_id;
