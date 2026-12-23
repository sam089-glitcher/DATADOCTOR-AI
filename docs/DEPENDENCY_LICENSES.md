# Dependency inventory

No new third-party runtime package was introduced in this cycle. Entries reflect the local Windows Python installation and frontend lock metadata. See backend/requirements.txt, frontend/package-lock.json and the bundled font notices in frontend/public/licenses. Where a license is absent or spans multiple lines, inspect the actual distribution before approval.

This inventory is not legal clearance. Review every deployed artifact, transitive dependency, base image, license notice, redistribution obligation and support status with the release owner. In particular inspect the precise Redis and object-store image tags, Linux-only CPU packages and any alternate MinIO build. MongoDB and MySQL were used only as test sources. The customer-facing drafts also require professional review.

| Source | Package | Version | Declared license or follow-up |
|---|---|---|---|
| dependencies | @hookform/resolvers | 3.10.0 | MIT |
| dependencies | class-variance-authority | 0.7.1 | Apache-2.0 |
| dependencies | clsx | 2.1.1 | MIT |
| dependencies | lucide-react | 0.468.0 | ISC |
| dependencies | next | 14.2.15 | MIT |
| dependencies | react | 18.3.1 | MIT |
| dependencies | react-dom | 18.3.1 | MIT |
| dependencies | react-hook-form | 7.93.0 | MIT |
| dependencies | recharts | 2.15.4 | MIT |
| dependencies | tailwind-merge | 2.6.2 | MIT |
| dependencies | zod | 3.25.76 | MIT |
| devDependencies | @playwright/test | 1.65.2 | Apache-2.0 |
| devDependencies | @testing-library/jest-dom | 6.9.1 | MIT |
| devDependencies | @testing-library/react | 16.3.3 | MIT |
| devDependencies | @types/node | 22.20.7 | MIT |
| devDependencies | @types/react | 18.3.32 | MIT |
| devDependencies | @types/react-dom | 18.3.7 | MIT |
| devDependencies | @vitejs/plugin-react | 4.7.0 | MIT |
| devDependencies | autoprefixer | 10.7.1 | MIT |
| devDependencies | axe-core | 4.14.1 | MPL-2.0 |
| devDependencies | eslint | 8.57.1 | MIT |
| devDependencies | eslint-config-next | 14.2.15 | MIT |
| devDependencies | jsdom | 25.0.1 | MIT |
| devDependencies | postcss | 8.5.34 | MIT |
| devDependencies | tailwindcss | 3.4.19 | MIT |
| devDependencies | typescript | 5.9.3 | Apache-2.0 |
| devDependencies | vitest | 2.1.9 | MIT |
| Python | fastapi | 0.119.1 | MIT License |
| Python | uvicorn | 0.34.3 | BSD-3-Clause |
| Python | python-multipart | 0.0.34 | Apache-2.0 |
| Python | pydantic | 2.14.4 | MIT |
| Python | pydantic-settings | 2.16.4 | MIT |
| Python | email-validator | 2.4.0 | Unlicense |
| Python | sqlalchemy | 2.0.59 | MIT |
| Python | alembic | 1.20.1 | MIT |
| Python | pymongo | 4.14.1 | Bundled license text, review package |
| Python | PyMySQL | 1.1.2 | MIT |
| Python | psycopg | 3.2.13 | LGPL-3.0-only |
| Python | celery | 5.7.0 | BSD-3-Clause |
| Python | redis | 6.4.0 | MIT |
| Python | boto3 | 1.44.20 | Apache-2.0 |
| Python | cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause |
| Python | PyJWT | 2.15.1 | MIT |
| Python | bcrypt | 4.3.0 | Apache-2.0 |
| Python | pandas | 2.2.3 | Bundled license text, review package |
| Python | numpy | 1.26.4 | Bundled license text, review package |
| Python | scipy | 1.14.1 | Bundled license text, review package |
| Python | scikit-learn | 1.5.2 | Bundled license text, review package |
| Python | imbalanced-learn | 0.12.4 | MIT |
| Python | fairlearn | 0.11.0 | MIT License |
| Python | xgboost | 2.1.4 | Apache-2.0 |
| Python | xgboost-cpu | other platform | review in Linux image |
| Python | shap | 0.46.0 | MIT License |
| Python | openpyxl | 3.1.5 | MIT |
| Python | charset-normalizer | 3.5.3 | MIT |
| Python | reportlab | 5.1.3 | BSD license (see license.txt for details), Copyright (c) 2000-2025, ReportLab Inc. |
| Python | httpx | 0.29.0 | BSD-3-Clause |
| Python | pytest | 9.2.0 | MIT |
| Python | pytest-asyncio | 1.5.0 | Apache-2.0 |
