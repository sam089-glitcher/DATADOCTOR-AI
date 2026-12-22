# Analytical accuracy and scope

The [paired CSV manifest](audit-data/MANIFEST.md) defines 18 imports. The test in backend/tests/test_product_audit.py parses them through the same loader used for uploads and checks aggregate results against the generator. One positive and one clean check per business scenario form the scoring unit. Multiple assertions within a scenario must agree. The clean file is negative only for the specified issues.

| Detection path | Changed fixtures detected | Clean fixtures with target alarm |
|---|---:|---:|
| Order profile, duplicate keys and prescription counts | 1/1 | 0/1 |
| Inventory type detection and numeric constraint | 1/1 | 0/1 |
| Configured category, date and cross-field checks | 4/4 | 0/4 |
| Manufacturing constant and extreme measurement | 1/1 | 0/1 |
| Class support assessment | 1/1 | 0/1 |
| Time ordering, schema comparison and aligned numeric drift | 1/1 | 0/1 |

The specified composite checks gave 9 true positives, 9 true negatives, zero false positives and zero false negatives. Sensitivity was 9/9 and false-positive rate 0/9 on these fixtures only. The unit is a designed scenario, never an individual row. Business-specific constraints require configuration. An unconstrained profiler cannot infer whether a legitimate category is mistyped, whether an invoice must match, or which fields correspond after a rename. Automatic discovery of those rules was not tested or assumed.

## Independent reference calculations

- A 20-row frame with one constant among three columns and no other penalties must score 100 − 0.20 × 3.5 × 5 / 3, rounded to 98.8. The score describes deductions from a weighted rubric. A high score can coexist with a failed critical rule.
- Two opposite linear series have Pearson correlation −1. Constant inputs have undefined correlation. Changed the earlier zero fill to a missing coefficient and N/A cells. Nineteen identical values plus one extreme have coincident quartiles. The strict 1.5 IQR fences flag the exceptional observation. This may flag valid rare binary values. Smart Prescriptions excludes two-valued columns from clipping advice. No-spread cases are excluded from the robust stability score.
- For a uniform translation of 40, the reference interquartile range is 49.5. The normalized quantile distance is 0.80808 after aligning names. A missing fraction of 4/20 must trigger a threshold of 0.20 despite floating-point rounding. The categorical drift test checks a distribution change. The suite does not establish real-world drift precision.
- A fixed confusion matrix with rows [1, 1] and [1, 3] gives accuracy 4/6 and balanced accuracy 0.625. Regression errors 2, −1 and 0 give MAE 1 and RMSE √(5/3). Group positive shares were 6/10 and 3/10. Group outcomes cannot establish discrimination. The independent check covers observed rates, with the broader fairness suite exercising Fairlearn integrations.
- A known linear series predicts 130 at the next observation. The holdout test compares with persistence and rejects gaps and failed scans. A successful synthetic extrapolation gives no calibration guarantee.
- Data Autopsy now reports the previous failure count for an unchanged rule. A missing or revised rule shows no comparable result. Causes remain hypotheses. The order demo verifies customer IDs against the original order mapping before reporting recovery. No customer database is modified.

See [the verification matrix](INDEPENDENT_PRODUCT_AUDIT.md) for gates that remain open.
