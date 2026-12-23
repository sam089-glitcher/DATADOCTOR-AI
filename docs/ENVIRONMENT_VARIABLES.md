# Runtime settings

Store separate files and credentials for development, CI, staging and production. Use the root example for local Compose, scripts/prepare-test.py for disposable testing and the two named examples for hosted profiles. Keep all generated files private and restrict their ACLs. Never print expanded docker compose config or upload .env files. Rotate credentials after exposure. Preserve old connector keys securely for backup recovery.

| Variable | Scope and purpose |
|---|---|
| ENVIRONMENT | development on loopback, test for unit tests, production for staging and production |
| SECRET_KEY | Independent random signing key, at least 32 characters. Rotation invalidates tokens |
| CONNECTOR_KEY | Unique Fernet key. Back up securely. Changing the key requires re-encryption or re-enrollment of connectors |
| POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD | Compose constructs DATABASE_URL. Use an independent URL-safe password. Native production uses postgresql+psycopg |
| MINIO_ROOT_USER, MINIO_ROOT_PASSWORD | Local S3-compatible gateway credentials. Use URL-safe values and a separate random password of at least 24 characters. Replace with restricted credentials in a managed setup |
| STORAGE_BACKEND, S3_ENDPOINT_URL, S3_ACCESS_KEY, S3_SECRET_KEY, S3_BUCKET_NAME | Native private storage. Compose binds its internal gateway and private bucket. Do not switch a live root |
| USE_CELERY, CELERY_BROKER_URL, CELERY_RESULT_BACKEND | Required broker for hosted profile. Redis must be private. Development may use the local thread executor |
| NEXT_PUBLIC_SITE_URL, NEXT_PUBLIC_API_URL | Public build inputs. Set to the HTTPS origin for same-origin proxy deployments. Rebuild web after a change. Never include a secret |
| CORS_ORIGINS | JSON array of explicit HTTPS UI origins, no wildcard. Browser mutations require X-DD-Browser and an approved Origin |
| PLATFORM_OPERATORS | JSON array of approved user IDs. Operator also needs verification and personal workspace |
| FILE_SOURCES, POSTGRES_SOURCES, MYSQL_SOURCES, MONGO_SOURCES | Administrator-approved JSON endpoint maps scoped to workspace. See [connectors](CONNECTOR_GUIDE.md) |
| SMTP_HOST, SMTP_PORT, SMTP_SENDER, SMTP_USER, SMTP_PASSWORD, NOTIFICATION_HOOKS | Optional mail relay and workspace receiver map. Leave empty until authorized |
| SNAPSHOT_HISTORY_DAYS, REPORT_RETENTION_DAYS | Comparison window defaults to 180. Report expiry defaults off. A positive interval applies to existing and new reports, including those older than the cutoff |
| TRIAL_DAYS, GRACE_DAYS, PLAN_OVERRIDES | See [entitlements](PRICING_AND_ENTITLEMENTS.md) |
| HEALTH_WEIGHTS, MAX_DATASET_CELLS | Five positive weights normalized on applicable checks. Default cell cap 5,000,000 |
| RELEASE_API_IMAGE, RELEASE_WEB_IMAGE | Immutable reviewed tags or digests when using the production overlay |

Native settings are defined in backend/app/core/config.py. Compose passes only settings mapped into its services. Keep file endpoints read-only and explicitly mount the required directory. Production checks reject incomplete credentials and local storage. They cannot verify network isolation, key entropy, DNS or an operator's approval.
