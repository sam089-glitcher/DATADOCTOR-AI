# Read-only monitoring

Release checks used disposable PostgreSQL, MySQL, MongoDB and read-only file fixtures. [Evidence](RELEASE_TEST_EVIDENCE.md) describes the scope for each. The default shortest scheduled interval is 15 minutes, with a configurable higher minimum. No live customer credentials were used. A successful discovery test alone does not establish an end-to-end scheduled lifecycle.

An operator pins each alias to a workspace and an endpoint in the API and scheduler environment. Use identical settings and unique aliases in both processes. Do not reassign aliases. Keep the Fernet CONNECTOR_KEY separate from database backups. Only development permits local-demo aliases shared across tenants. Disable them anywhere with real users.

| Setting | Example JSON shape for one alias |
|---|---|
| POSTGRES_SOURCES | `{"warehouse":{"workspace":"WORKSPACE_UUID","address":"192.0.2.10","host":"warehouse.example.com","database":"analytics","schema":"public","user":"reader","ca":"/run/ca.pem","exclude":["notes"]}}` |
| MYSQL_SOURCES | `{"billing":{"workspace":"WORKSPACE_UUID","address":"192.0.2.11","database":"analytics","user":"reader","ca":"/run/ca.pem","exclude":["private"]}}` |
| FILE_SOURCES | `{"daily":{"workspace":"WORKSPACE_UUID","path":"/imports/daily.xlsx","exclude":["notes"]}}` |

Use a dedicated reader with SELECT on approved tables only. PostgreSQL verifies the hostname against the certificate. MySQL needs an IP subject alternative name, only USAGE and SELECT grants, and no roles. Local development supports loopback tests. Deny unrelated network egress. For files mount an operator-owned folder read-only into API and monitor containers and atomically replace the pinned CSV or first-sheet XLSX file. A file connection takes no password. A scheduled file scan reads the file again, stores aggregates and creates no restorable file version.

Open Monitoring & incidents, select an approved endpoint, test discovery and choose a table. Use manual runs first. Scans use up to 2,000 rows, 80 fields, and 256 characters per value. SQL reads count rows and sample supported fields, without a random sampling guarantee. Use server-side views or dedicated staging tables to control sensitive fields where supported. The supported PostgreSQL and MySQL readers enumerate base tables. A repeated failure opens an incident and triggers bounded retries after one and two minutes. Check the latest success and permissions before resuming.

PostgreSQL and MySQL local fixtures are in backend/tests/postgres_scenario.py and mysql_scenario.py. Use disposable databases only. File replacement tests are in test_file_source.py. SQL Server has no verified instance and is unavailable.

MongoDB is optional through MONGO_SOURCES. Use an operator-defined database, user, IP address, TLS CA path, workspace and a collections map such as `{"orders":["id","amount"]}`. Only the dedicated read role is accepted. Flat scalar fields are explicitly allowlisted. Collection counts and field samples can differ during writes.

For PostgreSQL the alias may include `"windows":{"orders":{"kind":"incremental","column":"id"}}` for a monotonically increasing, append-only, single integer primary key. The last successful stored key advances by one bounded batch. Counts describe the outstanding backlog. Late inserts at lower keys, edits and deletes are missed. Use `{"kind":"rolling_hours","column":"loaded_at","hours":24}` for a rolling timestamptz window. Create a separate monitor and alias when changing scope. Exclusions are operator-configured. Retained scans are aggregate-only, but bounded values are processed in worker memory.
