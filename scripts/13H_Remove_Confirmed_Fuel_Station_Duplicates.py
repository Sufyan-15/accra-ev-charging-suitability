"""
13H_Remove_Confirmed_Fuel_Station_Duplicates.py

Purpose
-------
Remove two manually confirmed duplicate OpenStreetMap point records while
preserving the corresponding area-derived fuel-station records and all
existing Station_ID values.

Confirmed duplicate decisions
-----------------------------
1. Keep FS019 (way/777942075); remove FS170 (node/6299269212).
2. Keep FS020 (way/879392589); remove FS103 (node/4305848900).
   Transfer the verified name and brand "Total" to FS020.

The original 234-record raw file is copied to a recoverable backup before the
cleaned 232-record dataset replaces the expected raw input filename. A CSV
audit log is written to the Results folder.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import geopandas as gpd
import pandas as pd

try:
    from config import PROJECT_DIR
except ModuleNotFoundError:
    PROJECT_DIR = Path(__file__).resolve().parents[1]


RAW_FUEL_DIR = PROJECT_DIR / "Data" / "Raw" / "Fuel_Stations"
FINAL_DIR = PROJECT_DIR / "Data" / "Final"
RESULTS_DIR = PROJECT_DIR / "Results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

RAW_FILE = RAW_FUEL_DIR / "Fuel_Stations_Accra.geojson"
BACKUP_FILE = RAW_FUEL_DIR / "Fuel_Stations_Accra_PreAudit_234.geojson"
BASELINE_FILE = FINAL_DIR / "Fuel_Stations_MCDA_Baseline.geojson"
LOG_FILE = RESULTS_DIR / "Fuel_Station_Deduplication_Log.csv"

KEEP_RECORDS = {
    "way/777942075": "FS019",
    "way/879392589": "FS020",
}

REMOVE_RECORDS = {
    "node/6299269212": "FS170",
    "node/4305848900": "FS103",
}


def identifier_column(frame: pd.DataFrame) -> str:
    for column in ["@id", "id", "osm_id"]:
        if column in frame.columns:
            return column
    raise KeyError("No OpenStreetMap identifier column (@id, id or osm_id) was found.")


if not RAW_FILE.exists():
    raise FileNotFoundError(f"Raw fuel-station file not found: {RAW_FILE}")
if not BASELINE_FILE.exists():
    raise FileNotFoundError(f"Baseline file not found: {BASELINE_FILE}")

raw = gpd.read_file(RAW_FILE)
baseline = gpd.read_file(BASELINE_FILE)

raw_id_col = identifier_column(raw)
baseline_id_col = identifier_column(baseline)

raw[raw_id_col] = raw[raw_id_col].astype(str).str.strip()
baseline[baseline_id_col] = baseline[baseline_id_col].astype(str).str.strip()

if len(raw) not in {232, 234}:
    raise ValueError(
        f"Expected 234 original records or 232 already-cleaned records; found {len(raw)}."
    )

if raw[raw_id_col].duplicated().any():
    duplicates = raw.loc[raw[raw_id_col].duplicated(keep=False), raw_id_col].tolist()
    raise ValueError(f"Duplicate OSM identifiers already exist in the raw file: {duplicates}")

required_ids = set(KEEP_RECORDS) | set(REMOVE_RECORDS)
present_ids = set(raw[raw_id_col])

if len(raw) == 232 and not (set(REMOVE_RECORDS) & present_ids):
    print("The raw dataset already contains 232 records and the confirmed duplicate IDs are absent.")
    print("No further deletion was performed.")
    raise SystemExit(0)

missing_required = required_ids - present_ids
if missing_required:
    raise ValueError(
        "The following expected duplicate-pair identifiers were not found: "
        + ", ".join(sorted(missing_required))
    )

# Preserve the original file once. Never overwrite the recoverable backup.
if not BACKUP_FILE.exists():
    shutil.copy2(RAW_FILE, BACKUP_FILE)
    print("Original 234-record dataset backed up:")
    print(BACKUP_FILE)
else:
    backup_count = len(gpd.read_file(BACKUP_FILE))
    if backup_count != 234:
        raise ValueError(
            f"Existing backup should contain 234 records but contains {backup_count}: {BACKUP_FILE}"
        )
    print("Existing 234-record backup verified:")
    print(BACKUP_FILE)

# Attach stable Station_ID values by OSM identifier if the raw layer does not
# already carry them. This prevents renumbering after two records are removed.
if "Station_ID" not in baseline.columns:
    raise KeyError("Station_ID is missing from the baseline MCDA dataset.")

station_lookup = (
    baseline[[baseline_id_col, "Station_ID"]]
    .drop_duplicates(subset=[baseline_id_col])
    .set_index(baseline_id_col)["Station_ID"]
)

mapped_station_ids = raw[raw_id_col].map(station_lookup)
if mapped_station_ids.isna().any():
    unmatched = raw.loc[mapped_station_ids.isna(), raw_id_col].tolist()
    raise ValueError(
        "Some raw records could not be matched to stable Station_ID values: "
        + ", ".join(unmatched)
    )
raw["Station_ID"] = mapped_station_ids

log_rows = []

for osm_id, station_id in REMOVE_RECORDS.items():
    source_row = raw.loc[raw[raw_id_col].eq(osm_id)].iloc[0]
    retained_osm = "way/777942075" if station_id == "FS170" else "way/879392589"
    retained_station = KEEP_RECORDS[retained_osm]
    log_rows.append(
        {
            "Action": "Removed confirmed duplicate",
            "Station_ID": station_id,
            "OSM_ID": osm_id,
            "Recorded_Name": source_row.get("name", ""),
            "Retained_Station_ID": retained_station,
            "Retained_OSM_ID": retained_osm,
            "Reason": "Point representation duplicated the same physical fuel station mapped as an OSM area.",
            "Verification": "Manual comparison of the two coordinates in Google Maps, 13 December 2026",
        }
    )

cleaned = raw.loc[~raw[raw_id_col].isin(REMOVE_RECORDS)].copy()

# Transfer the verified identity from removed FS103 to retained FS020.
fs020_mask = cleaned[raw_id_col].eq("way/879392589")
if fs020_mask.sum() != 1:
    raise ValueError("Retained FS020 record was not found exactly once.")

for column in ["name", "brand"]:
    if column not in cleaned.columns:
        cleaned[column] = None
    cleaned.loc[fs020_mask, column] = "Total"

log_rows.append(
    {
        "Action": "Updated retained identity",
        "Station_ID": "FS020",
        "OSM_ID": "way/879392589",
        "Recorded_Name": "Total",
        "Retained_Station_ID": "FS020",
        "Retained_OSM_ID": "way/879392589",
        "Reason": "Transferred the verified Total name and brand from duplicate point FS103 to the retained area record.",
        "Verification": "Manual comparison of the two coordinates in Google Maps, 13 December 2026",
    }
)

if len(cleaned) != 232:
    raise AssertionError(f"Expected 232 cleaned records; obtained {len(cleaned)}.")
if cleaned["Station_ID"].nunique() != 232:
    raise AssertionError("Station_ID values are not unique after cleaning.")
if cleaned[raw_id_col].nunique() != 232:
    raise AssertionError("OSM identifiers are not unique after cleaning.")
if set(REMOVE_RECORDS) & set(cleaned[raw_id_col]):
    raise AssertionError("One or more confirmed duplicate records remain after cleaning.")

# Replace only the expected raw analysis input. The original remains available
# in the explicitly named 234-record backup created above.
cleaned.to_file(RAW_FILE, driver="GeoJSON")
pd.DataFrame(log_rows).to_csv(LOG_FILE, index=False)

print("\nConfirmed duplicate correction completed successfully.")
print(f"Original records: {len(raw)}")
print(f"Removed duplicate records: {len(REMOVE_RECORDS)}")
print(f"Cleaned unique stations: {len(cleaned)}")
print("Retained Station_ID values were not renumbered.")

print("\nRemoved records:")
for osm_id, station_id in REMOVE_RECORDS.items():
    print(f"  {station_id}: {osm_id}")

print("\nRetained records:")
for osm_id, station_id in KEEP_RECORDS.items():
    name = cleaned.loc[cleaned[raw_id_col].eq(osm_id), "name"].iloc[0]
    print(f"  {station_id}: {osm_id} ({name})")

print("\nCleaned raw dataset saved:")
print(RAW_FILE)
print("\nDeduplication audit log saved:")
print(LOG_FILE)

print("\nNext step: rerun the analytical workflow beginning with 02_Data_Preparation.py.")

