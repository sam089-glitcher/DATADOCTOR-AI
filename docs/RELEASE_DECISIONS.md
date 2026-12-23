# Engineering decisions

Keep Next, FastAPI, SQLAlchemy, PostgreSQL, Redis, Celery and the existing S3 interface. Use an additive SQL queue for deletion recovery instead of another broker. Authorize deletions in the workspace. Never expire raw uploads based on plan status. Require a separate operator decision on erasure, retention periods and backups. Use the production runtime security profile for staging. No automatic public deployment.
