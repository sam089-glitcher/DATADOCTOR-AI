"""Operator-only manual access grants. No customer payment is collected or inferred."""
import argparse
from typing import Protocol
import calendar
from app.core.database import SessionLocal
from app.core.config import settings
from app.models.billing import BillingEvent, Subscription
from app.models.entities import utcnow, new_id
from app.models.commerce import GrantReceipt, PlanRequest
from app.services.plans import DEFAULTS


class Provider(Protocol):
    def grant(self, db, org: str, plan: str, period: str, event_key: str | None = None) -> bool: ...


class ManualProvider:
    def __init__(self, simulate=False):
        if simulate and settings.environment != "development":
            raise ValueError("Simulation is only available in local development.")
        self.simulate = simulate

    def grant(self, db, org, plan, period, event_key=None):
        if plan not in DEFAULTS or plan == "trial" or period not in {"monthly", "annual"}:
            raise ValueError("Select a recurring plan and valid term.")
        sub = db.query(Subscription).filter_by(organization_id=org).with_for_update().one()
        key = event_key or new_id()
        if not key.strip() or len(key) > 100:
            raise ValueError("Invalid grant identifier.")
        old = db.get(GrantReceipt, (org, key))
        if old:
            if (old.plan, old.period, old.simulated) != (plan, period, self.simulate):
                raise ValueError("Grant identifier used for a different change.")
            return False
        db.add(GrantReceipt(organization_id=org, event_key=key, plan=plan, period=period, simulated=self.simulate))
        pending = db.query(PlanRequest).filter_by(organization_id=org, state="pending").first()
        if pending:
            pending.state = "granted" if (pending.plan,pending.period) == (plan,period) else "superseded"
        sub.plan, sub.period, sub.starts, sub.cancel = plan, period, utcnow(), False
        month = sub.starts.month + (12 if period == "annual" else 1)
        year = sub.starts.year + (month - 1) // 12
        month = (month - 1) % 12 + 1
        sub.ends = sub.starts.replace(year=year, month=month, day=min(sub.starts.day, calendar.monthrange(year, month)[1]))
        db.add(BillingEvent(organization_id=org, plan=plan, period=period,
                            action="Local simulation" if self.simulate else "Manual access grant"))
        db.commit()
        return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("organization")
    parser.add_argument("plan", choices=sorted(set(DEFAULTS) - {"trial"}))
    parser.add_argument("period", choices=["monthly", "annual"])
    parser.add_argument("--event-key", help="Stable access grant ID for retries")
    parser.add_argument("--simulate", action="store_true")
    args = parser.parse_args()
    with SessionLocal() as db:
        ManualProvider(args.simulate).grant(db, args.organization, args.plan, args.period, args.event_key)
