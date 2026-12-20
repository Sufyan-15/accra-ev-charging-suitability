"""
13G_Spatial_Data_Quality_Audit.py

Purpose
-------
Audit the spatial input datasets used in the Accra EV-charging suitability
study and document how missing, duplicate, outdated or incorrectly mapped
records were identified and handled.

The script checks:
1. geometry type, validity and coordinate plausibility;
2. missing names and identifiers;
3. duplicate identifiers, exact coordinate duplicates and near duplicates;
4. agreement between the original fuel-station layer and the final MCDA layer;
5. data-freshness fields supplied by OpenStreetMap; and
6. identity or candidate-type issues recorded during manual physical screening.

Outputs are written to PROJECT_DIR / "Results".
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
import geopandas as gpd

try:
    from config import PROJECT_DIR
except ModuleNotFoundError:
    # Allows the script to run from Spyder even when scripts/config.py is not
    # on sys.path. The project root is inferred from this file's location.
    PROJECT_DIR = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# 1. File discovery
# ---------------------------------------------------------------------------

RESULTS_DIR = PROJECT_DIR / "Results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def locate_file(*names: str) -> Path:
    """Find the first matching project file, preferring exact filenames."""
    search_roots = [
        PROJECT_DIR / "Data" / "Final",
        PROJECT_DIR / "Data" / "Processed",
        PROJECT_DIR / "Data" / "Raw",
        PROJECT_DIR / "Data",
        PROJECT_DIR,
    ]
    for root in search_roots:
        for name in names:
            candidate = root / name
            if candidate.exists():
                return candidate
    for name in names:
        matches = sorted(PROJECT_DIR.rglob(name))
        if matches:
            return matches[0]
    raise FileNotFoundError(f"Could not locate any of: {', '.join(names)}")


FUEL_FINAL = locate_file(
    "Fuel_Stations_MCDA_Baseline.geojson",
    "Fuel_Stations_Suitability_Classes.geojson",
)
FUEL_SOURCE = locate_file(
    "Fuel_Stations_Accra_Projected.geojson",
    "Fuel_Stations_Accra.geojson",
    "Fuel_Stations_Accra(1).geojson",
)
PHYSICAL_FILE = locate_file(
    "Physical_Assessment_Capacity_Recheck.csv",
    "Physical_Assessment_Progress.csv",
)

OPTIONAL_LAYERS = {
    "Universities": ["Accra_Universities.geojson", "Accra_Universities(2).geojson"],
    "Markets": ["Accra_Markets.geojson", "Accra_Markets(2).geojson"],
    "Shopping malls": ["Accra_Malls.geojson", "Accra_Malls(2).geojson"],
    "Transport terminals": [
        "Accra_Transport_Terminal.geojson",
        "Accra_Transport_Terminal(2).geojson",
    ],
    "Electrical substations": ["Accra_Substations.geojson", "Accra_Substations(1).geojson"],
}


def locate_optional(names: list[str]) -> Path | None:
    try:
        return locate_file(*names)
    except FileNotFoundError:
        return None


# ---------------------------------------------------------------------------
# 2. Helpers
# ---------------------------------------------------------------------------

issues: list[dict] = []
summary: list[dict] = []


def add_issue(dataset: str, record_id: str, issue_type: str,
              severity: str, details: str) -> None:
    issues.append(
        {
            "Dataset": dataset,
            "Record_ID": record_id,
            "Issue_Type": issue_type,
            "Severity": severity,
            "Details": details,
        }
    )


def first_existing_column(frame: pd.DataFrame, candidates: list[str]) -> str | None:
    for column in candidates:
        if column in frame.columns:
            return column
    return None


def clean_text(series: pd.Series) -> pd.Series:
    # Convert missing numeric, string and datetime values consistently. GeoPandas
    # may import an empty date as pandas.NaT, which would otherwise become the
    # literal text "NaT" and be incorrectly counted as a documented date.
    values = series.astype("object").where(series.notna(), "").astype(str).str.strip()
    return values.replace({"NaT": "", "nan": "", "None": ""})


def record_ids(frame: gpd.GeoDataFrame) -> pd.Series:
    column = first_existing_column(frame, ["Station_ID", "@id", "id", "osm_id", "name"])
    if column is None:
        return pd.Series([f"row_{i + 1}" for i in range(len(frame))], index=frame.index)
    values = clean_text(frame[column])
    fallback = pd.Series([f"row_{i + 1}" for i in range(len(frame))], index=frame.index)
    return values.where(values.ne(""), fallback)


def ensure_projected(frame: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    if frame.crs is None:
        raise ValueError("Dataset has no CRS; assign its correct CRS before auditing distances.")
    if frame.crs.is_geographic:
        return frame.to_crs("EPSG:32630")
    return frame


def audit_layer(dataset: str, frame: gpd.GeoDataFrame,
                near_duplicate_distance_m: float = 20.0) -> dict:
    ids = record_ids(frame)
    n = len(frame)

    empty_geometry = frame.geometry.isna() | frame.geometry.is_empty
    invalid_geometry = (~frame.geometry.is_valid) & (~empty_geometry)
    non_point = (~frame.geometry.geom_type.isin(["Point", "MultiPoint"])) & (~empty_geometry)

    for idx in frame.index[empty_geometry]:
        add_issue(dataset, ids.loc[idx], "Missing geometry", "Critical",
                  "Record has no usable geometry and cannot enter spatial analysis.")
    for idx in frame.index[invalid_geometry]:
        add_issue(dataset, ids.loc[idx], "Invalid geometry", "Critical",
                  "Geometry failed the validity check.")
    for idx in frame.index[non_point]:
        add_issue(dataset, ids.loc[idx], "Unexpected geometry type", "Moderate",
                  f"Expected a point feature but found {frame.geometry.loc[idx].geom_type}.")

    id_column = first_existing_column(frame, ["Station_ID", "@id", "id", "osm_id"])
    duplicate_ids = 0
    if id_column:
        id_values = clean_text(frame[id_column])
        duplicated = id_values.ne("") & id_values.duplicated(keep=False)
        duplicate_ids = int(duplicated.sum())
        for idx in frame.index[duplicated]:
            add_issue(dataset, ids.loc[idx], "Duplicate identifier", "Critical",
                      f"Identifier {id_values.loc[idx]} occurs more than once.")

    name_column = first_existing_column(frame, ["name", "Name", "station_name", "branch"])
    missing_names = 0
    if name_column:
        names = clean_text(frame[name_column])
        missing = names.eq("")
        missing_names = int(missing.sum())
        for idx in frame.index[missing]:
            add_issue(dataset, ids.loc[idx], "Missing name", "Minor",
                      "The point remains spatially usable, but its descriptive name is absent.")

    valid = frame.loc[~empty_geometry].copy()
    exact_duplicate_records: set[int] = set()
    near_duplicate_pairs: list[tuple[int, int, float]] = []
    if len(valid) > 1:
        projected = ensure_projected(valid)
        xy = np.column_stack([projected.geometry.x, projected.geometry.y])
        indices = list(projected.index)
        for a in range(len(indices) - 1):
            distances = np.sqrt(np.sum((xy[a + 1:] - xy[a]) ** 2, axis=1))
            for offset in np.where(distances <= near_duplicate_distance_m)[0]:
                b = a + 1 + int(offset)
                distance = float(distances[offset])
                ia, ib = indices[a], indices[b]
                if distance < 0.01:
                    exact_duplicate_records.update([ia, ib])
                    label = "Exact coordinate duplicate"
                    severity = "Critical"
                else:
                    label = "Near-duplicate location"
                    severity = "Moderate"
                near_duplicate_pairs.append((ia, ib, distance))
                add_issue(
                    dataset,
                    f"{ids.loc[ia]} | {ids.loc[ib]}",
                    label,
                    severity,
                    f"Points are {distance:.2f} m apart; inspect whether they represent the same feature.",
                )

    # Broad Greater Accra plausibility bounds. These identify obvious coordinate
    # errors, not whether a site lies inside a particular administrative polygon.
    outside_accra = 0
    if len(valid) and valid.crs is not None:
        geographic = valid.to_crs("EPSG:4326")
        outside = ~(
            geographic.geometry.x.between(-0.65, 0.35)
            & geographic.geometry.y.between(5.25, 6.25)
        )
        outside_accra = int(outside.sum())
        for idx in geographic.index[outside]:
            add_issue(dataset, ids.loc[idx], "Coordinate outside plausibility bounds", "Critical",
                      "Location falls outside the broad Greater Accra verification envelope.")

    summary_row = {
        "Dataset": dataset,
        "Number_of_Records": n,
        "Missing_Geometries": int(empty_geometry.sum()),
        "Invalid_Geometries": int(invalid_geometry.sum()),
        "Unexpected_Geometry_Types": int(non_point.sum()),
        "Missing_Names": missing_names,
        "Duplicate_ID_Records": duplicate_ids,
        "Exact_Coordinate_Duplicate_Records": len(exact_duplicate_records),
        "Near_Duplicate_Pairs_Within_20m": sum(
            1 for _, _, distance in near_duplicate_pairs if distance >= 0.01
        ),
        "Coordinates_Outside_Accra_Bounds": outside_accra,
        "CRS": str(frame.crs),
    }
    summary.append(summary_row)
    return summary_row


# ---------------------------------------------------------------------------
# 3. Fuel-station layer and source-to-final consistency
# ---------------------------------------------------------------------------

fuel_final = gpd.read_file(FUEL_FINAL)
fuel_source = gpd.read_file(FUEL_SOURCE)

if fuel_source.crs is None:
    # The Overpass export is longitude/latitude even when its GeoJSON does not
    # explicitly carry a CRS member.
    fuel_source = fuel_source.set_crs("EPSG:4326")

audit_layer("Fuel stations - final MCDA", fuel_final)
audit_layer("Fuel stations - source", fuel_source)

station_id_col = first_existing_column(fuel_final, ["Station_ID"])
osm_final_col = first_existing_column(fuel_final, ["@id", "id", "osm_id"])
osm_source_col = first_existing_column(fuel_source, ["@id", "id", "osm_id"])

if station_id_col is None or osm_final_col is None or osm_source_col is None:
    raise KeyError("Fuel-station identifiers needed for the source-to-final audit were not found.")

final_ids = clean_text(fuel_final[station_id_col])
final_osm = clean_text(fuel_final[osm_final_col])
source_osm = clean_text(fuel_source[osm_source_col])

source_lookup = fuel_source.copy()
source_lookup["_osm_key"] = source_osm
source_lookup = source_lookup.drop_duplicates("_osm_key").set_index("_osm_key")

fuel_details = pd.DataFrame(
    {
        "Station_ID": final_ids,
        "OSM_ID": final_osm,
        "Recorded_Name": clean_text(fuel_final["name"]) if "name" in fuel_final else "",
        "Recorded_Brand": clean_text(fuel_final["brand"]) if "brand" in fuel_final else "",
        "Recorded_Operator": clean_text(fuel_final["operator"]) if "operator" in fuel_final else "",
        "Has_Source_Match": final_osm.isin(source_lookup.index),
    }
)

identity_missing = (
    fuel_details[["Recorded_Name", "Recorded_Brand", "Recorded_Operator"]]
    .eq("")
    .all(axis=1)
)
fuel_details["Identity_Fields_All_Missing"] = identity_missing

for idx in fuel_details.index[~fuel_details["Has_Source_Match"]]:
    add_issue("Fuel stations - final MCDA", fuel_details.loc[idx, "Station_ID"],
              "No matching source identifier", "Critical",
              "The final analytical record could not be matched to the original source layer.")

for idx in fuel_details.index[identity_missing]:
    add_issue("Fuel stations - final MCDA", fuel_details.loc[idx, "Station_ID"],
              "Missing descriptive identity", "Moderate",
              "Name, brand and operator are all absent; coordinates remain the analytical identifier.")

# Compare source and final coordinates after harmonising the CRS.
source_projected = fuel_source.to_crs(fuel_final.crs)
source_projected["_osm_key"] = clean_text(source_projected[osm_source_col])
source_projected = source_projected.drop_duplicates("_osm_key").set_index("_osm_key")

coordinate_differences = []
for idx, key in final_osm.items():
    if key in source_projected.index:
        difference = fuel_final.geometry.loc[idx].distance(source_projected.geometry.loc[key])
        coordinate_differences.append(float(difference))
        if difference > 1.0:
            add_issue("Fuel stations - final MCDA", final_ids.loc[idx],
                      "Source-to-final coordinate mismatch", "Critical",
                      f"Final geometry differs from the source geometry by {difference:.2f} m.")
    else:
        coordinate_differences.append(np.nan)
fuel_details["Source_to_Final_Distance_m"] = coordinate_differences

# OpenStreetMap freshness information is sparse; absence is documented rather
# than treated as proof that a record is incorrect.
check_column = first_existing_column(fuel_final, ["check_date", "survey:date", "source:date"])
if check_column:
    check_text = clean_text(fuel_final[check_column])
    fuel_details["Recorded_Check_Date"] = check_text
    fuel_details["Check_Date_Missing"] = check_text.eq("")
else:
    fuel_details["Recorded_Check_Date"] = ""
    fuel_details["Check_Date_Missing"] = True


# ---------------------------------------------------------------------------
# 4. Manual verification of the 22 shortlisted stations
# ---------------------------------------------------------------------------

physical = pd.read_csv(PHYSICAL_FILE)
physical["Station_ID"] = clean_text(physical["Station_ID"])
physical["Assessment_Notes"] = clean_text(physical["Assessment_Notes"])

verification_pattern = re.compile(
    r"(rather than|unnamed station as recorded|does not permit confirmation|"
    r"physically unverified|candidate-type mismatch|LPG/gas-related facility)",
    flags=re.IGNORECASE,
)

physical["Manual_Cross_Check_Documented"] = physical["Assessment_Notes"].ne("")

physical["Identity_or_Type_Verification_Flag"] = physical["Assessment_Notes"].apply(
    lambda text: bool(verification_pattern.search(text))
)
physical["Verification_Extract"] = physical["Assessment_Notes"].apply(
    lambda text: text if verification_pattern.search(text) else ""
)

fuel_details = fuel_details.merge(
    physical[
        [
            "Station_ID",
            "Imagery_Date",
            "Manual_Cross_Check_Documented",
            "Identity_or_Type_Verification_Flag",
            "Verification_Extract",
        ]
    ],
    on="Station_ID",
    how="left",
)
fuel_details["Shortlisted_for_Physical_Screening"] = fuel_details["Imagery_Date"].notna()
fuel_details["Identity_or_Type_Verification_Flag"] = (
    fuel_details["Identity_or_Type_Verification_Flag"]
    .astype("boolean")
    .fillna(False)
    .astype(bool)
)
fuel_details["Manual_Cross_Check_Documented"] = (
    fuel_details["Manual_Cross_Check_Documented"]
    .astype("boolean")
    .fillna(False)
    .astype(bool)
)

# Explicit inconsistencies stated in the screening notes are retained in the
# issue register. They are not used to recalculate the original GIS scores.
for _, row in physical[physical["Identity_or_Type_Verification_Flag"]].iterrows():
    add_issue(
        "Physical screening",
        row["Station_ID"],
        "Manual identity/type verification note",
        "Documented",
        row["Assessment_Notes"],
    )

missing_shortlist_ids = sorted(set(physical["Station_ID"]) - set(final_ids))
for station_id in missing_shortlist_ids:
    add_issue("Physical screening", station_id, "Shortlist ID absent from MCDA layer", "Critical",
              "The physical-assessment record could not be linked to the analytical dataset.")


# ---------------------------------------------------------------------------
# 5. Activity-centre and substation layers
# ---------------------------------------------------------------------------

for dataset, names in OPTIONAL_LAYERS.items():
    path = locate_optional(names)
    if path is None:
        add_issue(dataset, "dataset", "Dataset not located", "Critical",
                  "The audit script could not find this input layer in the project directory.")
        continue
    layer = gpd.read_file(path)
    if layer.crs is None:
        layer = layer.set_crs("EPSG:4326")
    audit_layer(dataset, layer)


# ---------------------------------------------------------------------------
# 6. Save reproducible audit outputs
# ---------------------------------------------------------------------------

summary_df = pd.DataFrame(summary)
issues_df = pd.DataFrame(issues)

if not issues_df.empty:
    severity_order = pd.CategoricalDtype(
        ["Critical", "Moderate", "Minor", "Documented"], ordered=True
    )
    issues_df["Severity"] = issues_df["Severity"].astype(severity_order)
    issues_df = issues_df.sort_values(
        ["Severity", "Dataset", "Issue_Type", "Record_ID"], na_position="last"
    )
    issues_df["Severity"] = issues_df["Severity"].astype(str)

summary_path = RESULTS_DIR / "Spatial_Data_Quality_Audit_Summary.csv"
issues_path = RESULTS_DIR / "Spatial_Data_Quality_Audit_Issues.csv"
details_path = RESULTS_DIR / "Fuel_Station_Data_Quality_Details.csv"

summary_df.to_csv(summary_path, index=False)
issues_df.to_csv(issues_path, index=False)
fuel_details.to_csv(details_path, index=False)

print("\nSpatial-data quality audit completed successfully.\n")
print(summary_df.to_string(index=False))

print("\nFuel-station source-to-final consistency:")
print(f"  Final records: {len(fuel_final)}")
print(f"  Unique Station_ID values: {final_ids.nunique()}")
print(f"  Source identifiers matched: {fuel_details['Has_Source_Match'].sum()}")
print(f"  Records with name, brand and operator all missing: {identity_missing.sum()}")
print(f"  Records without a documented check date: {fuel_details['Check_Date_Missing'].sum()}")
print(
    "  Shortlisted records with material identity/type concerns: "
    f"{fuel_details['Identity_or_Type_Verification_Flag'].sum()}"
)
print(
    "  Shortlisted records with documented manual cross-checks: "
    f"{fuel_details['Manual_Cross_Check_Documented'].sum()}"
)
if coordinate_differences:
    print(
        "  Maximum source-to-final coordinate difference: "
        f"{np.nanmax(coordinate_differences):.3f} m"
    )

print("\nOutputs saved successfully:")
print(summary_path)
print(issues_path)
print(details_path)

