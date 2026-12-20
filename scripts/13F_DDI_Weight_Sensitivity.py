"""
Project:
Spatial Decision Support Framework for EV Charging Infrastructure Planning

Script:
13F_DDI_Weight_Sensitivity.py

Research Objective:
Test whether the equal internal weighting of university, market, shopping-
mall and transport-terminal proximity materially affects the Destination
Demand Index (DDI) or the final Overall Suitability Index (OSI) ranking.

Methodological Note:
The baseline DDI assigns 0.25 to each destination category. Four controlled
scenarios assign 0.40 to one category and 0.20 to each of the remaining
three. RDI, GAI and their top-level OSI weights remain unchanged, ensuring
that the analysis isolates the effect of the internal DDI weights.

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
# 2. Validate the required analytical fields
# =====================================================

destination_fields = {
    "University": "Norm_University_Proximity",
    "Market": "Norm_Market_Proximity",
    "Shopping_Mall": "Norm_Mall_Proximity",
    "Transport_Terminal": "Norm_Transport_Terminal_Proximity",
}

required_fields = [
    "Station_ID",
    "Residential_Demand_Index",
    "Destination_Demand_Index",
    "Grid_Accessibility_Index",
    "Overall_Suitability_Index",
    "Overall_Suitability_Rank",
] + list(destination_fields.values())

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
        "Resolve them before running the DDI sensitivity test."
    )

if not fuel_stations["Station_ID"].is_unique:
    raise ValueError("Station_ID values must be unique.")

for field in destination_fields.values():
    outside_range = ~fuel_stations[field].between(0, 1, inclusive="both")
    if outside_range.any():
        raise ValueError(f"{field} contains values outside the 0-1 range.")

n_stations = len(fuel_stations)


# =====================================================
# 3. Confirm that the stored baseline DDI is reproducible
# =====================================================

recalculated_baseline_ddi = fuel_stations[
    list(destination_fields.values())
].mean(axis=1)

maximum_baseline_difference = (
    recalculated_baseline_ddi
    - fuel_stations["Destination_Demand_Index"]
).abs().max()

recalculated_baseline_osi = (
    fuel_stations["Residential_Demand_Index"]
    + recalculated_baseline_ddi
    + fuel_stations["Grid_Accessibility_Index"]
) / 3

maximum_baseline_osi_difference = (
    recalculated_baseline_osi
    - fuel_stations["Overall_Suitability_Index"]
).abs().max()

if maximum_baseline_difference > 1e-8:
    raise ValueError(
        "The stored baseline DDI does not match the equal-weight "
        f"recalculation. Maximum difference: {maximum_baseline_difference}"
    )

if maximum_baseline_osi_difference > 1e-8:
    raise ValueError(
        "The stored baseline OSI does not match the equal-weight "
        f"recalculation. Maximum difference: {maximum_baseline_osi_difference}"
    )

fuel_stations["Baseline_DDI_Rank"] = (
    fuel_stations["Destination_Demand_Index"]
    .rank(method="min", ascending=False)
    .astype(int)
)


# =====================================================
# 4. Define controlled internal DDI-weight scenarios
# =====================================================

scenarios = {
    "Baseline equal weights": {
        "University": 0.25,
        "Market": 0.25,
        "Shopping_Mall": 0.25,
        "Transport_Terminal": 0.25,
    },
    "University priority": {
        "University": 0.40,
        "Market": 0.20,
        "Shopping_Mall": 0.20,
        "Transport_Terminal": 0.20,
    },
    "Market priority": {
        "University": 0.20,
        "Market": 0.40,
        "Shopping_Mall": 0.20,
        "Transport_Terminal": 0.20,
    },
    "Shopping-mall priority": {
        "University": 0.20,
        "Market": 0.20,
        "Shopping_Mall": 0.40,
        "Transport_Terminal": 0.20,
    },
    "Transport-terminal priority": {
        "University": 0.20,
        "Market": 0.20,
        "Shopping_Mall": 0.20,
        "Transport_Terminal": 0.40,
    },
}

for scenario_name, weights in scenarios.items():
    weight_sum = sum(weights.values())
    if abs(weight_sum - 1.0) > 1e-12:
        raise ValueError(
            f"Weights for {scenario_name} sum to {weight_sum}, not 1."
        )


# =====================================================
# 5. Recalculate DDI, equal-weight OSI and rankings
# =====================================================

def safe_name(scenario_name):
    """Return a compact field-safe version of a scenario name."""
    return (
        scenario_name.lower()
        .replace("-", "_")
        .replace(" ", "_")
    )


scenario_fields = {}

for scenario_name, weights in scenarios.items():
    label = safe_name(scenario_name)
    ddi_field = f"DDI_{label}"
    ddi_rank_field = f"DDI_Rank_{label}"
    osi_field = f"OSI_{label}"
    osi_rank_field = f"OSI_Rank_{label}"

    ddi = sum(
        weights[category] * fuel_stations[field]
        for category, field in destination_fields.items()
    )

    fuel_stations[ddi_field] = ddi
    fuel_stations[ddi_rank_field] = (
        ddi.rank(method="min", ascending=False).astype(int)
    )

    fuel_stations[osi_field] = (
        fuel_stations["Residential_Demand_Index"]
        + fuel_stations[ddi_field]
        + fuel_stations["Grid_Accessibility_Index"]
    ) / 3

    fuel_stations[osi_rank_field] = (
        fuel_stations[osi_field]
        .rank(method="min", ascending=False)
        .astype(int)
    )

    scenario_fields[scenario_name] = {
        "label": label,
        "ddi": ddi_field,
        "ddi_rank": ddi_rank_field,
        "osi": osi_field,
        "osi_rank": osi_rank_field,
    }


# =====================================================
# 6. Compare each priority scenario with the baseline
# =====================================================

baseline_top_10 = set(
    fuel_stations.loc[
        fuel_stations["Overall_Suitability_Rank"] <= 10,
        "Station_ID",
    ]
)

baseline_top_22 = set(
    fuel_stations.loc[
        fuel_stations["Overall_Suitability_Rank"] <= 22,
        "Station_ID",
    ]
)

summary_rows = []
top22_change_rows = []

for scenario_name, weights in scenarios.items():
    if scenario_name == "Baseline equal weights":
        continue

    fields = scenario_fields[scenario_name]

    ddi_abs_change = (
        fuel_stations[fields["ddi_rank"]]
        - fuel_stations["Baseline_DDI_Rank"]
    ).abs()

    osi_abs_change = (
        fuel_stations[fields["osi_rank"]]
        - fuel_stations["Overall_Suitability_Rank"]
    ).abs()

    ddi_rho, ddi_p = spearmanr(
        fuel_stations["Baseline_DDI_Rank"],
        fuel_stations[fields["ddi_rank"]],
    )

    osi_rho, osi_p = spearmanr(
        fuel_stations["Overall_Suitability_Rank"],
        fuel_stations[fields["osi_rank"]],
    )

    scenario_top_10 = set(
        fuel_stations.loc[
            fuel_stations[fields["osi_rank"]] <= 10,
            "Station_ID",
        ]
    )

    scenario_top_22 = set(
        fuel_stations.loc[
            fuel_stations[fields["osi_rank"]] <= 22,
            "Station_ID",
        ]
    )

    entering = sorted(scenario_top_22 - baseline_top_22)
    leaving = sorted(baseline_top_22 - scenario_top_22)

    summary_rows.append({
        "Scenario": scenario_name,
        "University_Weight": weights["University"],
        "Market_Weight": weights["Market"],
        "Shopping_Mall_Weight": weights["Shopping_Mall"],
        "Transport_Terminal_Weight": weights["Transport_Terminal"],
        "DDI_Spearman_Rho": ddi_rho,
        "DDI_Spearman_P_Value": ddi_p,
        "DDI_Mean_Absolute_Rank_Change": ddi_abs_change.mean(),
        "DDI_Median_Absolute_Rank_Change": ddi_abs_change.median(),
        "DDI_Maximum_Absolute_Rank_Change": ddi_abs_change.max(),
        "OSI_Spearman_Rho": osi_rho,
        "OSI_Spearman_P_Value": osi_p,
        "OSI_Mean_Absolute_Rank_Change": osi_abs_change.mean(),
        "OSI_Median_Absolute_Rank_Change": osi_abs_change.median(),
        "OSI_Maximum_Absolute_Rank_Change": osi_abs_change.max(),
        "Baseline_Top_10_Retained": len(
            baseline_top_10 & scenario_top_10
        ),
        "Baseline_Top_10_Retained_Percent": len(
            baseline_top_10 & scenario_top_10
        ) / 10 * 100,
        "Baseline_Top_22_Retained": len(
            baseline_top_22 & scenario_top_22
        ),
        "Baseline_Top_22_Retained_Percent": len(
            baseline_top_22 & scenario_top_22
        ) / 22 * 100,
        "Top_22_Entering_Count": len(entering),
        "Top_22_Leaving_Count": len(leaving),
    })

    for station_id in entering:
        top22_change_rows.append({
            "Scenario": scenario_name,
            "Change": "Entering top 22",
            "Station_ID": station_id,
        })

    for station_id in leaving:
        top22_change_rows.append({
            "Scenario": scenario_name,
            "Change": "Leaving top 22",
            "Station_ID": station_id,
        })


summary = pd.DataFrame(summary_rows)
top22_changes = pd.DataFrame(
    top22_change_rows,
    columns=["Scenario", "Change", "Station_ID"],
)


# =====================================================
# 7. Prepare station-level comparison output
# =====================================================

ranking_fields = [
    "Station_ID",
    "name",
    "Norm_University_Proximity",
    "Norm_Market_Proximity",
    "Norm_Mall_Proximity",
    "Norm_Transport_Terminal_Proximity",
    "Destination_Demand_Index",
    "Baseline_DDI_Rank",
    "Overall_Suitability_Index",
    "Overall_Suitability_Rank",
]

for scenario_name in scenarios:
    if scenario_name == "Baseline equal weights":
        continue
    fields = scenario_fields[scenario_name]
    ranking_fields.extend([
        fields["ddi"],
        fields["ddi_rank"],
        fields["osi"],
        fields["osi_rank"],
    ])

rankings = fuel_stations[ranking_fields].sort_values(
    "Overall_Suitability_Rank"
)


# =====================================================
# 8. Save reproducible outputs
# =====================================================

summary_file = RESULTS / "DDI_Weight_Sensitivity_Summary.csv"
rankings_file = RESULTS / "DDI_Weight_Sensitivity_Rankings.csv"
changes_file = RESULTS / "DDI_Weight_Sensitivity_Top22_Changes.csv"
spatial_file = FINAL_DATA / "Fuel_Stations_DDI_Weight_Sensitivity.geojson"

summary.to_csv(summary_file, index=False)
rankings.to_csv(rankings_file, index=False)
top22_changes.to_csv(changes_file, index=False)
fuel_stations.to_file(spatial_file, driver="GeoJSON")


# =====================================================
# 9. Display the main findings
# =====================================================

print("\nBaseline DDI verification:")
print("Maximum absolute difference:", maximum_baseline_difference)
print("Maximum baseline OSI difference:", maximum_baseline_osi_difference)

print("\nDDI internal-weight sensitivity summary:")
print(summary.to_string(index=False))

for scenario_name in scenarios:
    if scenario_name == "Baseline equal weights":
        continue

    fields = scenario_fields[scenario_name]
    scenario_top_22 = set(
        fuel_stations.loc[
            fuel_stations[fields["osi_rank"]] <= 22,
            "Station_ID",
        ]
    )
    entering = sorted(scenario_top_22 - baseline_top_22)
    leaving = sorted(baseline_top_22 - scenario_top_22)

    print(f"\n{scenario_name}:")
    print("Stations entering the top 22:", entering)
    print("Stations leaving the top 22:", leaving)
    print("Top 10 stations under this scenario:")
    display_fields = [
        "Station_ID",
        "name",
        fields["ddi"],
        fields["ddi_rank"],
        fields["osi"],
        fields["osi_rank"],
    ]
    print(
        fuel_stations[display_fields]
        .sort_values(fields["osi_rank"])
        .head(10)
        .to_string(index=False)
    )

print("\nOutputs saved successfully:")
print(summary_file)
print(rankings_file)
print(changes_file)
print(spatial_file)

