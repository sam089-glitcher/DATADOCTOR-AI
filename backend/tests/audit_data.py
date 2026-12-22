"""Generate only fictional, deterministic businesses for local acceptance tests."""
from pathlib import Path
import numpy as np
import pandas as pd


def fixtures():
    i = np.arange(100)
    days = pd.date_range("2025-01-01", periods=100).strftime("%Y-%m-%d")
    later = pd.date_range("2025-01-03", periods=100).strftime("%Y-%m-%d")
    def pair(name, clean, fault):
        return name, pd.DataFrame(clean), fault(pd.DataFrame(clean))
    def alter(df, col, indices, value):
        df.loc[indices,col] = value
        return df
    return [
        pair("orders", dict(order_id=i+4000, customer_id=["C"+str(x%45) for x in i], amount=15+i%20),
             lambda d: pd.concat([alter(d,"customer_id",[0,1,2,3],None), d.iloc[10:12]],ignore_index=True)),
        pair("inventory", dict(sku=i+200, units=i%15+2, warehouse=np.where(i%2,"East","West")),
             lambda d: alter(d.assign(units=d.units.astype(object)),"units",[23,24],"on hold")),
        pair("crm",dict(account=i+500,segment=np.where(i%2,"new","returning"), visits=i%6),
             lambda d: alter(d,"segment",[17,33],"neww")),
        pair("logistics",dict(parcel=i+900, dispatched=days, delivered=later),
             lambda d: alter(alter(d,"delivered",[20],"2024-11-08"),"delivered",[31],"2025-02-30")),
        pair("attendance",dict(staff=i+50,scheduled=np.repeat(8,100),worked=7+i%2),
             lambda d: alter(d,"worked",[1,5,9],13)),
        pair("manufacturing",dict(batch=i+10,diameter=20+(i%9)/10,line=np.where(i%2,"A","B")),
             lambda d: alter(d.assign(line="A"),"diameter",[99],210)),
        pair("reconciliation",dict(reference=8000+i,settled=250+i, invoiced=250+i),
             lambda d: alter(d,"settled",[77],375)),
        pair("classification",dict(account=i+500,visits=i%12,churn=i%2),
             lambda d: d.assign(churn=(i>=95).astype(int))),
        pair("forecast",dict(day=days,orders=20+i),
             lambda d: d.rename(columns={"orders":"count"}).assign(count=60+i,day=days[::-1])),
    ]


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[2] / "docs" / "audit-data"
    output.mkdir(exist_ok=True)
    for name, clean, changed in fixtures():
        for phase, frame in [("clean",clean), ("changed",changed)]:
            frame.to_csv(output / f"{name}-{phase}.csv", index=False, lineterminator="\n")
