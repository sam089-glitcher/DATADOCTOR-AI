# Troubleshooting

| Observation | Operator response |
|---|---|
| API startup unavailable | Check docker compose ps for the correct project. Check SQL revision, Redis, private storage and the gateway returning anonymous 403. The recovery drill caught an early startup race and added a gateway probe. Never change an existing volume's provider. |
| Login immediately expires | Check matching UI origin, HTTPS, secure cookies, X-DD-Browser, time and session. Clear stale browser scope by signing in again. |
| Workspace access denied | Confirm current membership and plan. A demotion or removal applies to new requests. Never share another member's credentials. |
| Quota rejection | Read Usage and subscription. Check other workspaces, storage, pending jobs and seats. Manual approval changes terms. |
| File endpoint absent | Approve the exact workspace alias, mount the same path into API and monitor read-only and inspect source format. |
| Job remains queued | Inspect worker health, Redis, task state and limits. Check claim ownership before replaying. Cancellation prevents result publication but may leave computation running until completion or timeout. |
| Missing report | Check workspace, dataset version and configured report expiry. Regenerate from the source if authorized. |
| Cleanup pending | Verify dispatcher and storage permissions. The dispatcher retries by object key. Do not clear the SQL queue manually. |
| Backup mismatch | Isolate the pair, check the independent manifest and select a verified backup. Never overwrite a live database. |
| Low disk or memory | Stop only the disposable test project, reduce concurrency and provision capacity. Keep unrelated images and volumes intact. |
