# Ground truth for the nine paired imports

All inputs are fictional. Regenerate from backend with `python -m tests.audit_data`. Each clean file contains 100 rows. Row numbers below start at one and exclude the CSV header. The generator creates the clean and changed versions together. Each change is intentional. Regular sequences, repeated categories, and built-in correlations in the clean sets are design features. They should not be interpreted as real business distributions.

| Pair | Deliberate changes to the clean file | Expected check |
|---|---|---|
| orders | Clear customer_id in rows 1–4. Append copies of rows 11 and 12 as 101–102 | 4 missing cells, 2 extra duplicate records and 2 repeated order IDs |
| inventory | Replace units in rows 24 and 25 with on hold | Mixed type column and two invalid numeric minimum checks |
| crm | Replace segment in rows 18 and 34 with neww | Two values outside the configured new / returning set |
| logistics | Set delivery in row 21 to 2024-11-08 and row 32 to 2025-02-30 | Two failures for dispatch no later than delivery, including one impossible date |
| attendance | Set worked hours in rows 2, 6 and 10 to 13, scheduled remains 8 throughout | Three worked-over-scheduled violations |
| manufacturing | Set every line to A and diameter in row 100 to 210 | New constant line and one IQR outlier |
| reconciliation | Set settled amount in row 78 to 375, invoice is 327 | One overpayment by the configured comparison |
| classification | Replace alternating churn labels with 95 negatives followed by five positives | Class support warning for 19 to 1 ratio |
| forecast | Reverse dates, rename orders to count and add 40 to all counts | Nonmonotonic order, two schema changes and a scaled shift of 40/49.5 after explicit name alignment |

The order incident demo is a separate in-memory fixture with 240 source rows, 48 missing references and eight exact replays. The performance fixtures are separate from these acceptance pairs.
