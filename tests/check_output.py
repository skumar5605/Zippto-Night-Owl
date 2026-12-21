"""Simple independent checks of the cleaned output, using the supplied dataset version."""
import json
import sys
from pathlib import Path

import pandas as pd

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "output")
orders = pd.read_csv(folder / "clean_orders.csv")
audit = json.loads((folder / "data_quality.json").read_text())
assert len(orders) == audit["clean_delivered_orders"] == 316981
assert orders["order_id"].is_unique
assert orders["status"].eq("DELIVERED").all()
assert not orders["is_test"].any()
assert orders["city"].nunique() == 4
assert orders["refund_amount"].ge(0).all()
assert (orders["net_gmv"] - (orders["gmv"] - orders["refund_amount"])).abs().max() < 0.000001
assert orders["hour_band"].eq(orders["hour"].lt(4).map({True: "night", False: "day"})).all()
assert (pd.to_datetime(orders["created_at_ist"]).dt.hour == orders["hour"]).all()
print("All output checks passed.")
