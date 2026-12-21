"""Day 1: turn raw Zippto records into one row per genuine delivered order."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

LAUNCH = pd.Timestamp("2026-09-28")


def clean_orders(zip_path):
    with ZipFile(zip_path) as archive:
        orders = pd.read_csv(archive.open("orders.csv"))
        stores = pd.read_csv(archive.open("stores.csv"))
        customers = pd.read_csv(archive.open("customers.csv"))
        riders = pd.read_csv(archive.open("riders.csv"))
        assignment = pd.read_csv(archive.open("experiment_assignment.csv"))

    audit = {"raw_rows": len(orders), "raw_exact_duplicate_rows": int(orders.duplicated().sum())}

    audit["raw_test_rows"] = int(orders["is_test"].sum())
    audit["raw_negative_refund_rows"] = int(orders["status"].eq("REFUNDED").sum())
    audit["raw_missing_promo_codes"] = int(orders["promo_code"].isna().sum())
    audit["raw_missing_delivery_minutes"] = int(orders["delivered_minutes"].isna().sum())

    # UTC strings have Z; app timestamps already represent local IST.
    utc = orders["created_at"].str.endswith("Z")
    if not utc.equals(orders["source_system"].eq("legacy_pos")):
        raise ValueError("Timestamp source and UTC suffix disagree")
    audit["raw_utc_rows"] = int(utc.sum())
    audit["raw_ist_rows"] = int((~utc).sum())
    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at"].where(~utc), format="%Y-%m-%d %H:%M:%S"
    )
    orders.loc[utc, "created_at_ist"] = (
        pd.to_datetime(orders.loc[utc, "created_at"], utc=True)
        .dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    )

    # Store master supplies the canonical city; no guessed spelling corrections.
    canonical_city = orders["store_id"].map(stores.set_index("store_id")["city"])
    if canonical_city.isna().any():
        raise ValueError("Unknown store ID")
    audit["raw_city_rows_corrected"] = int(orders["city"].ne(canonical_city).sum())
    audit["raw_city_spellings"] = orders["city"].value_counts().to_dict()
    orders["city"] = canonical_city
    audit["distinct_clean_city_names"] = int(orders["city"].nunique())

    # Confirm repeated IDs are truly copies *after* normalization.
    comparable = orders.drop(columns=["created_at", "source_system"])
    repeats = comparable[comparable.duplicated("order_id", keep=False)]
    conflicts = repeats.groupby("order_id").nunique(dropna=False).gt(1).any(axis=1)
    audit["conflicting_duplicate_ids"] = int(conflicts.sum())
    if conflicts.any():
        raise ValueError("Duplicate IDs disagree after normalization")
    audit["duplicate_rows_removed"] = int(orders.duplicated("order_id").sum())
    orders = orders.drop_duplicates("order_id").copy()
    audit["rows_after_deduplication"] = len(orders)

    audit["test_rows_removed_after_deduplication"] = int(orders["is_test"].sum())
    orders = orders.loc[~orders["is_test"]].copy()
    audit["rows_after_excluding_tests"] = len(orders)

    audit["cancelled_rows_excluded"] = int(orders["status"].eq("CANCELLED").sum())
    refunds = orders.loc[orders["status"].eq("REFUNDED")].copy()
    delivered = orders.loc[orders["status"].eq("DELIVERED")].copy()
    audit["refund_rows_linked"] = len(refunds)
    if not refunds["order_id"].str.endswith("-R").all() or not refunds["gmv"].lt(0).all():
        raise ValueError("Unexpected refund record")
    refunds["original_order_id"] = refunds["order_id"].str.removesuffix("-R")
    audit["unmatched_refunds"] = int((~refunds["original_order_id"].isin(delivered["order_id"])).sum())
    if audit["unmatched_refunds"]:
        raise ValueError("Refund without matching genuine delivered order")

    # Refund value is positive for convenient subtraction.
    refund_value = refunds.groupby("original_order_id")["gmv"].sum().mul(-1)
    delivered["refund_amount"] = delivered["order_id"].map(refund_value).fillna(0.0)
    delivered["net_gmv"] = delivered["gmv"] - delivered["refund_amount"]
    delivered["hour"] = delivered["created_at_ist"].dt.hour
    delivered["hour_band"] = delivered["hour"].lt(4).map({True: "night", False: "day"})
    delivered["since_launch"] = delivered["created_at_ist"].ge(LAUNCH)
    delivered["order_date"] = delivered["created_at_ist"].dt.normalize()
    delivered["week"] = ((delivered["order_date"] - pd.Timestamp("2026-08-03")).dt.days // 7 + 1)
    delivered["on_time"] = delivered["delivered_minutes"].le(delivered["promised_minutes"])
    delivered = delivered.merge(assignment[["customer_id", "experiment_group"]],
                                on="customer_id", how="left", validate="many_to_one")
    audit["clean_delivered_orders"] = len(delivered)
    audit["clean_duplicate_ids"] = int(delivered["order_id"].duplicated().sum())
    audit["clean_test_rows"] = int(delivered["is_test"].sum())
    audit["missing_delivery_minutes"] = int(delivered["delivered_minutes"].isna().sum())
    audit["missing_experiment_groups"] = int(delivered["experiment_group"].isna().sum())
    audit["unknown_customer_ids"] = int((~delivered["customer_id"].isin(customers["customer_id"])).sum())
    audit["unknown_rider_ids"] = int((~delivered["rider_id"].isin(riders["rider_id"])).sum())
    audit["missing_promo_codes_clean"] = int(delivered["promo_code"].isna().sum())
    audit["first_order_ist"] = str(delivered["created_at_ist"].min())
    audit["last_order_ist"] = str(delivered["created_at_ist"].max())
    if any(audit[key] for key in ["clean_duplicate_ids", "clean_test_rows",
                                  "missing_delivery_minutes", "missing_experiment_groups",
                                  "unknown_customer_ids", "unknown_rider_ids"]):
        raise ValueError("Clean-data validation failed")
    assert audit["raw_rows"] == (
        audit["duplicate_rows_removed"] + audit["test_rows_removed_after_deduplication"]
        + audit["cancelled_rows_excluded"] + audit["refund_rows_linked"]
        + audit["clean_delivered_orders"]
    )
    assert round(delivered["refund_amount"].sum() + refunds["gmv"].sum(), 2) == 0
    return delivered, audit


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("zip_path", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    cleaned, audit = clean_orders(args.zip_path)
    cleaned.to_csv(args.output / "clean_orders.csv", index=False)
    (args.output / "data_quality.json").write_text(json.dumps(audit, indent=2))
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
