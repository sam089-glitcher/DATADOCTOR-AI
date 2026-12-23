# A 12-minute supervised pilot

Before the session use an isolated test environment and a new owner account. Prepare the read-only orders-demo endpoint with 100 rows, integer order_id 1 through 100 and amount equal to order_id + 10. Use the generated CSV from scripts/prepare-test.py. For a live change, mount an isolated folder read-only and atomically replace the source file from the fixture host. With a single-file bind mount use the independent guided replay for recovery. Keep all data fictional. Use the [paired orders manifest](audit-data/MANIFEST.md).

| Minutes | Presenter action | Expected observation |
|---|---|---|
| 0–1 | Ask how a shop would catch orders it cannot attribute to customers. Open /demo. | Synthetic label, 240 baseline orders, quality 100 |
| 1–3 | Simulate the upstream change. Open the findings, compare rule counts and discuss cause versus evidence. | 248 rows, 48 missing customer IDs, eight exact replays, quality 90.53 and an open incident |
| 3–4 | Explain safe recovery from a trusted key mapping. Inspect corrected import. Download the PDF and reset. | 240 orders, no missing IDs or replays, resolved incident and an explicitly synthetic report |
| 4–6 | Sign into the disposable owner account. Upload the smaller changed orders fixture from the manifest. Explain its separate scale. | 102 rows, four missing values and two additional duplicate rows. Review weighted deductions |
| 6–8 | Inspect prescriptions and preview deduplication. Confirm a new version. Compare with the original and roll back. | Preview measures changes and original remains available |
| 8–10 | Connect the prepared 100-row file. Set a critical minimum amount of 20 and schedule hourly. Review the first incident and acknowledge it. | Nine rows below 20. Acknowledging leaves the finding open |
| 10–11 | Run a second scan and compare the two metadata snapshots. If using a directory fixture, replace with trusted amounts at least 20 and rescan. | Same fault should reuse the incident. A subsequent clean scan can resolve it. No source is edited through the app |
| 11–12 | Open Executive and export the scoped report. Review inbox and plan consumption. Ask for feedback. | Workspace evidence and operational counts only. No fabricated savings or revenue |

Record time to first diagnosis, help requests and any confusing result. Stop the session if the expected workspace or synthetic label is missing. For unavailable endpoints, use the labeled replay, record the integration gap and consult [troubleshooting](TROUBLESHOOTING.md).

## Feedback

- How do you currently find data problems, and how often do they happen?
- What happens when you discover one late?
- Which checks or reports would you return to regularly?
- Which result was difficult to explain or act on?
- Would continuous monitoring be worth paying for? What would you need to see first?
- What would prevent adoption in your organization?

Use [the pilot guide](PRIVATE_BETA_GUIDE.md) for operating limits. No participant outreach is automated.
