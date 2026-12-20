"""
Project:
Spatial Decision Support Framework for EV Charging Infrastructure Planning

Script:
13A_Alternative_Normalization.py

Research Objective:
Test the robustness of the baseline fuel-station ranking to an
alternative, rank-based percentile normalisation method.

Methodological Note:
The submitted baseline uses min-max normalisation. This script does not
replace that model. It recalculates RDI, DDI, GAI and OSI using percentile
ranks and compares the resulting station ordering with the baseline.

Author:
Sufyan Yakubu
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd
from scipy.stats import spearmanr


# =====================================================
# 1. Project folders and input file
# =====================================================

# The script may be stored in either a folder named ``scripts`` or
# ``Python``. In both cases, its parent is the project root.
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent

FINAL_DATA = PROJECT_DIR / "Data" / "Final"
RESULTS = PROJECT_DIR / "Results"
RESULTS.mkdir(parents=True, exist_ok=True)

input_file = FINAL_DATA / "Fuel_Stations_MCDA_Baseline.geojson"
fuel_stations = gpd.read_file(input_file)

print("Baseline MCDA dataset loaded successfully.")
print("Number of fuel stations:", len(fuel_stations))
print("Dataset CRS:", fuel_stations.crs)


# =====================================================
# 2. Validate the required fields
# =====================================================

raw_variables = [
    "Residential_Population_1km",
    "Distance_to_University_m",
    "Distance_to_Market_m",
    "Distance_to_Mall_m",
    "Distance_to_Transport_Terminal_m",
    "Distance_to_Substation_m",
]

baseline_fields = [
    "Station_ID",
    "Overall_Suitability_Index",
    "Overall_Suitability_Rank",
]

required_fields = raw_variables + baseline_fields
missing_fields = [
    field for field in required_fields
    if field not in fuel_stations.columns
]

if missing_fields:
    raise ValueError(
        "Required fields are missing: " + ", ".join(missing_fields)
    )

if fuel_stations[required_fields].isnull().any().any():
    raise ValueError(
        "The analytical fields contain missing values. "
        "Resolve them before running the sensitivity test."
    )

n_stations = len(fuel_stations)

if n_stations < 2:
    raise ValueError("At least two stations are required.")


# =====================================================
# 3. Rank-based percentile normalisation
# =====================================================

def percentile_benefit(series):
    """Return 0-1 percentile scores where a larger value is preferred."""
    ranks = series.rank(method="average", ascending=True)
    return (ranks - 1) / (len(series) - 1)


def percentile_cost(series):
    """Return 0-1 percentile scores where a smaller value is preferred."""
    ranks = series.rank(method="average", ascending=True)
    return (len(series) - ranks) / (len(series) - 1)


fuel_stations["Pct_Residential_Population"] = percentile_benefit(
    fuel_stations["Residential_Population_1km"]
)

distance_variables = {
    "Distance_to_University_m": "Pct_University_Proximity",
    "Distance_to_Market_m": "Pct_Market_Proximity",
    "Distance_to_Mall_m": "Pct_Mall_Proximity",
    "Distance_to_Transport_Terminal_m": (
        "Pct_Transport_Terminal_Proximity"
    ),
    "Distance_to_Substation_m": "Pct_Substation_Proximity",
}

for raw_field, percentile_field in distance_variables.items():
    fuel_stations[percentile_field] = percentile_cost(
        fuel_stations[raw_field]
    )


# =====================================================
# 4. Recalculate RDI, DDI, GAI and equal-weight OSI
# =====================================================

fuel_stations["Percentile_RDI"] = fuel_stations[
    "Pct_Residential_Population"
]

destination_fields = [
    "Pct_University_Proximity",
    "Pct_Market_Proximity",
    "Pct_Mall_Proximity",
    "Pct_Transport_Terminal_Proximity",
]

fuel_stations["Percentile_DDI"] = fuel_stations[
    destination_fields
].mean(axis=1)

fuel_stations["Percentile_GAI"] = fuel_stations[
    "Pct_Substation_Proximity"
]

fuel_stations["Percentile_OSI"] = fuel_stations[[
    "Percentile_RDI",
    "Percentile_DDI",
    "Percentile_GAI",
]].mean(axis=1)

fuel_stations["Percentile_OSI_Rank"] = (
    fuel_stations["Percentile_OSI"]
    .rank(method="min", ascending=False)
    .astype(int)
)


# =====================================================
# 5. Compare percentile and baseline rankings
# =====================================================

fuel_stations["Absolute_Rank_Change"] = (
    fuel_stations["Percentile_OSI_Rank"]
    - fuel_stations["Overall_Suitability_Rank"]
).abs()

rank_correlation, p_value = spearmanr(
    fuel_stations["Overall_Suitability_Rank"],
    fuel_stations["Percentile_OSI_Rank"],
)

baseline_top_10 = set(
    fuel_stations.loc[
        fuel_stations["Overall_Suitability_Rank"] <= 10,
        "Station_ID",
    ]
)

percentile_top_10 = set(
    fuel_stations.loc[
        fuel_stations["Percentile_OSI_Rank"] <= 10,
        "Station_ID",
    ]
)

baseline_top_22 = set(
    fuel_stations.loc[
        fuel_stations["Overall_Suitability_Rank"] <= 22,
        "Station_ID",
    ]
)

percentile_top_22 = set(
    fuel_stations.loc[
        fuel_stations["Percentile_OSI_Rank"] <= 22,
        "Station_ID",
    ]
)

top_10_overlap = len(baseline_top_10 & percentile_top_10)
top_22_overlap = len(baseline_top_22 & percentile_top_22)

summary = pd.DataFrame([{
    "Alternative_Normalisation": "Rank-based percentile",
    "Number_of_Stations": n_stations,
    "Spearman_Rho": rank_correlation,
    "Spearman_P_Value": p_value,
    "Mean_Absolute_Rank_Change": (
        fuel_stations["Absolute_Rank_Change"].mean()
    ),
    "Median_Absolute_Rank_Change": (
        fuel_stations["Absolute_Rank_Change"].median()
    ),
    "Maximum_Absolute_Rank_Change": (
        fuel_stations["Absolute_Rank_Change"].max()
    ),
    "Baseline_Top_10_Retained": top_10_overlap,
    "Baseline_Top_10_Retained_Percent": top_10_overlap / 10 * 100,
    "Baseline_Top_22_Retained": top_22_overlap,
    "Baseline_Top_22_Retained_Percent": top_22_overlap / 22 * 100,
}])


# =====================================================
# 6. Save reproducible outputs
# =====================================================

comparison_fields = [
    "Station_ID",
    "name",
    "Overall_Suitability_Index",
    "Overall_Suitability_Rank",
    "Percentile_RDI",
    "Percentile_DDI",
    "Percentile_GAI",
    "Percentile_OSI",
    "Percentile_OSI_Rank",
    "Absolute_Rank_Change",
]

comparison = fuel_stations[comparison_fields].sort_values(
    "Percentile_OSI_Rank"
)

summary_file = RESULTS / "Alternative_Normalization_Summary.csv"
comparison_file = RESULTS / "Alternative_Normalization_Rankings.csv"
spatial_file = FINAL_DATA / "Fuel_Stations_Percentile_Normalization.geojson"

summary.to_csv(summary_file, index=False)
comparison.to_csv(comparison_file, index=False)
fuel_stations.to_file(spatial_file, driver="GeoJSON")


# =====================================================
# 7. Display the main findings
# =====================================================

print("\nAlternative-normalisation summary:")
print(summary.to_string(index=False))

print("\nTop 10 stations under percentile normalisation:")
print(comparison.head(10).to_string(index=False))

print("\nStations entering the top 22:")
print(sorted(percentile_top_22 - baseline_top_22))

print("\nStations leaving the top 22:")
print(sorted(baseline_top_22 - percentile_top_22))

print("\nOutputs saved successfully:")
print(summary_file)
print(comparison_file)
print(spatial_file)
