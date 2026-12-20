"""
Project:
Spatial Decision Support Framework for EV Charging Infrastructure Planning

Script:
13B_Alternative_Aggregation.py

Research Objective:
Test the robustness of the baseline fuel-station ranking using a
less-compensatory weighted geometric mean.

Methodological Note:
The submitted baseline uses an equal-weight weighted linear combination.
This script retains the same min-max-normalised RDI, DDI and GAI values and
the same one-third weights, changing only the aggregation rule. A geometric
mean penalises imbalance among criteria more strongly than an arithmetic
mean. A zero score on any criterion produces a zero aggregate score.

Author:
Sufyan Yakubu
"""

from pathlib import Path

import numpy as np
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

criteria = [
    "Residential_Demand_Index",
    "Destination_Demand_Index",
    "Grid_Accessibility_Index",
]

required_fields = criteria + [
    "Station_ID",
    "Overall_Suitability_Index",
    "Overall_Suitability_Rank",
]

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

outside_unit_interval = (
    (fuel_stations[criteria] < 0)
    | (fuel_stations[criteria] > 1)
).any().any()

if outside_unit_interval:
    raise ValueError("All criterion scores must lie between 0 and 1.")


# =====================================================
# 3. Calculate the weighted geometric mean
# =====================================================

weights = {
    "Residential_Demand_Index": 1 / 3,
    "Destination_Demand_Index": 1 / 3,
    "Grid_Accessibility_Index": 1 / 3,
}

fuel_stations["Geometric_Mean_OSI"] = np.prod(
    [
        np.power(fuel_stations[criterion], weight)
        for criterion, weight in weights.items()
    ],
    axis=0,
)

fuel_stations["Geometric_Mean_OSI_Rank"] = (
    fuel_stations["Geometric_Mean_OSI"]
    .rank(method="min", ascending=False)
    .astype(int)
)


# =====================================================
# 4. Compare alternative and baseline rankings
# =====================================================

fuel_stations["Absolute_Rank_Change"] = (
    fuel_stations["Geometric_Mean_OSI_Rank"]
    - fuel_stations["Overall_Suitability_Rank"]
).abs()

rank_correlation, p_value = spearmanr(
    fuel_stations["Overall_Suitability_Rank"],
    fuel_stations["Geometric_Mean_OSI_Rank"],
)

baseline_top_10 = set(
    fuel_stations.loc[
        fuel_stations["Overall_Suitability_Rank"] <= 10,
        "Station_ID",
    ]
)

geometric_top_10 = set(
    fuel_stations.loc[
        fuel_stations["Geometric_Mean_OSI_Rank"] <= 10,
        "Station_ID",
    ]
)

baseline_top_22 = set(
    fuel_stations.loc[
        fuel_stations["Overall_Suitability_Rank"] <= 22,
        "Station_ID",
    ]
)

geometric_top_22 = set(
    fuel_stations.loc[
        fuel_stations["Geometric_Mean_OSI_Rank"] <= 22,
        "Station_ID",
    ]
)

top_10_overlap = len(baseline_top_10 & geometric_top_10)
top_22_overlap = len(baseline_top_22 & geometric_top_22)

zero_score_count = int(
    (fuel_stations["Geometric_Mean_OSI"] == 0).sum()
)

summary = pd.DataFrame([{
    "Alternative_Aggregation": "Equal-weight geometric mean",
    "Number_of_Stations": len(fuel_stations),
    "Zero_Aggregate_Scores": zero_score_count,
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
# 5. Save reproducible outputs
# =====================================================

comparison_fields = [
    "Station_ID",
    "name",
    "Residential_Demand_Index",
    "Destination_Demand_Index",
    "Grid_Accessibility_Index",
    "Overall_Suitability_Index",
    "Overall_Suitability_Rank",
    "Geometric_Mean_OSI",
    "Geometric_Mean_OSI_Rank",
    "Absolute_Rank_Change",
]

comparison = fuel_stations[comparison_fields].sort_values(
    "Geometric_Mean_OSI_Rank"
)

summary_file = RESULTS / "Alternative_Aggregation_Summary.csv"
comparison_file = RESULTS / "Alternative_Aggregation_Rankings.csv"
spatial_file = FINAL_DATA / "Fuel_Stations_Geometric_Mean.geojson"

summary.to_csv(summary_file, index=False)
comparison.to_csv(comparison_file, index=False)
fuel_stations.to_file(spatial_file, driver="GeoJSON")


# =====================================================
# 6. Display the main findings
# =====================================================

print("\nAlternative-aggregation summary:")
print(summary.to_string(index=False))

print("\nTop 10 stations under geometric-mean aggregation:")
print(comparison.head(10).to_string(index=False))

print("\nStations entering the top 22:")
print(sorted(geometric_top_22 - baseline_top_22))

print("\nStations leaving the top 22:")
print(sorted(baseline_top_22 - geometric_top_22))

print("\nOutputs saved successfully:")
print(summary_file)
print(comparison_file)
print(spatial_file)
