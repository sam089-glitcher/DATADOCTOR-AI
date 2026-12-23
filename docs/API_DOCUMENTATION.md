# API changes from the original [route inventory](API.md)

## Release endpoints

- GET /demo/orders/report returns the synthetic investigation PDF with no workspace access.
- PATCH /workspaces/members/{member_id} accepts role, restricted to the owner. A role change clears that member's outstanding invitations.
- POST /organizations/closure requires organization_id and boolean request. Use the actual organization identifier, distinct from workspace ID. Personal accounts use the account deletion request.
- POST /jobs/{job_id}/cancel accepts active jobs in the selected workspace, limited to the submitting non-viewer or an administrator. A finished job returns 409.
- DELETE /datasets/{id} requires owner or administrator. Active jobs block deletion. cleanup_pending counts objects awaiting retry. The caller should obtain confirmation before DELETE.
- GET /plans returns trial_days, annual_price, datasets, workspaces, members, min_interval and history_days. GET /subscription reports usage and warnings. GET /monitoring/summary includes sources, awaiting_scan and failed_scans.
- Endpoints return JSON unless downloading a file or streaming events. Requests use the authenticated session and X-Workspace-Id. Treat 402 as a plan restriction, 403 as access denial, 404 as unavailable in scope and 409 as a conflicting operation.

OpenAPI at /openapi.json is the executable contract. All relative paths below start at /api/v1.

Unknown version IDs return 404. Optimization preview returns preview_token. Post the same configuration with that token to apply within 15 minutes. A stale or missing receipt returns 409. JSON exports preserve text, while spreadsheet exports prefix potential formulas with an apostrophe. Health responses include scope, applicable checks, per-factor losses and remediation.

Browser sessions use HttpOnly dd_session, credentials included, X-DD-Browser set to 1 and an exact allowed Origin on mutations. API clients may use Authorization Bearer. POST /auth/logout revokes a session. X-Workspace-Id selects an authorized membership. Missing header selects the personal workspace.

| Method and route | Purpose |
|---|---|
| GET /health and GET /ready | Liveness and database plus private storage readiness |
| GET /workspaces | Memberships, current role, members and 30 activity events |
| POST /organizations or /workspaces | Create with name. Response includes workspace id |
| POST /workspaces/invite or /workspaces/join | Issue code for email and role or redeem code once |
| DELETE /workspaces/members/{id} | Owner revocation |
| GET /monitoring and /monitoring/summary | Workspace scan and incident detail, lightweight dashboard counts |
| POST /monitoring/sources | Save name, operator-approved endpoint alias and password after successful discovery |
| POST /monitoring/sources/{id}/discover | Test access and list catalog |
| POST /monitoring/monitors | Schedule a source_id, relation, interval in minutes, row_limit, mode, threshold and rules |
| POST /monitoring/monitors/{id}/{action} | scan, pause or resume |
| DELETE /monitoring/monitors/{id} or /monitoring/sources/{id} | Remove a paused monitor with its history or a disconnected source |
| POST /monitoring/incidents/{id}/acknowledge | Acknowledge an open incident. A clean scan closes it |
| GET /plans and GET /subscription | Public limits and authenticated organization usage. History is owner-only |
| POST /subscription/cancel | Owner cancels at period end |

Plan and quota denials return 402. Invalid session returns 401, membership denial 403, hidden objects 404, conflicting state 409 and input errors 422. Never log credential bodies or invite codes.

GET /auth/options returns the email capability. POST /auth/recovery accepts an email. POST /auth/reset accepts a code and new password and revokes active sessions. Signed-in users can GET /account, POST /account/verification, POST /account/verify with a code, and POST /account/deletion with request_deletion and password to submit or withdraw a manual request.

GET /monitoring/incidents/{id}/report returns the latest affected scan and a comparison with the last clean observation when available. GET /monitoring/monitors/{id}/compare accepts before and after scan IDs from the same monitor.

Training requests accept split_strategy of random, group or time. Supply split_column for the last two. Chronological values must be complete ISO dates or timestamps. Unknown columns and unsupported or excessive hyperparameters return 422.
