"""
Project:
Spatial Decision Support Framework for EV Charging Infrastructure Planning

Script:
13C_Spatial_Coverage_and_Redundancy.py

Research Objective:
Evaluate collective spatial coverage, concentration and redundancy for:
1. the 22 GIS-shortlisted stations;
2. the 14 retained or conditionally retained stations; and
3. the 10 stations retained for immediate further consideration.

Interpretation:
Coverage is measured across the 232 audited fuel-station locations, which
represent the candidate-network footprint. It is not a measure of unique
population coverage, road-network travel time or realised charging demand.

Author:
Sufyan Yakubu
"""

from itertools import combinations
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist, pdist, squareform


# =====================================================
# 1. Project folders and input files
# =====================================================

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent

FINAL_DATA = PROJECT_DIR / "Data" / "Final"
RESULTS = PROJECT_DIR / "Results"
FIGURES = PROJECT_DIR / "Maps" / "Manuscript_Figures"

RESULTS.mkdir(parents=True, exist_ok=True)
FIGURES.mkdir(parents=True, exist_ok=True)

baseline_file = FINAL_DATA / "Fuel_Stations_MCDA_Baseline.geojson"

assessment_candidates = [
    RESULTS / "Physical_Assessment_Progress.csv",
    FINAL_DATA / "Physical_Assessment_Progress.csv",
]

assessment_file = next(
    (path for path in assessment_candidates if path.exists()),
    None,
)

if not baseline_file.exists():
    raise FileNotFoundError(
        f"Baseline MCDA file not found:\n{baseline_file}"
    )

if assessment_file is None:
    searched = "\n".join(str(path) for path in assessment_candidates)
    raise FileNotFoundError(
        "Physical-assessment file not found. Searched:\n" + searched
    )


# =====================================================
# 2. Load and validate the station data
# =====================================================

with open(baseline_file, "r", encoding="utf-8") as file:
    baseline_geojson = json.load(file)

features = baseline_geojson.get("features", [])

station_records = []

for feature in features:
    properties = feature.get("properties", {})
    geometry = feature.get("geometry") or {}

    if geometry.get("type") != "Point":
        raise ValueError("All fuel-station geometries must be points.")

    coordinates = geometry.get("coordinates", [])

    if len(coordinates) < 2:
        raise ValueError("A station has missing coordinates.")

    station_records.append({
        "Station_ID": properties.get("Station_ID"),
        "name": properties.get("name"),
        "Overall_Suitability_Rank": properties.get(
            "Overall_Suitability_Rank"
        ),
        "Easting_m": float(coordinates[0]),
        "Northing_m": float(coordinates[1]),
    })

stations = pd.DataFrame(station_records)

required_station_fields = [
    "Station_ID",
    "Overall_Suitability_Rank",
    "Easting_m",
    "Northing_m",
]

if stations[required_station_fields].isnull().any().any():
    raise ValueError("The baseline station data contain missing analytical values.")

if stations["Station_ID"].duplicated().any():
    raise ValueError("Duplicate Station_ID values were found.")

EXPECTED_STATION_COUNT = 232

if len(stations) != EXPECTED_STATION_COUNT:
    print(
        f"Warning: expected {EXPECTED_STATION_COUNT} fuel stations but found",
        len(stations),
    )


# =====================================================
# 3. Load physical-screening decisions
# =====================================================

assessments = pd.read_csv(assessment_file)

category_candidates = [
    "Physical_Category",
    "Physical_Suitability_Category",
    "Overall_Physical_Category",
    "Space_Category",
]

category_column = next(
    (
        column for column in category_candidates
        if column in assessments.columns
    ),
    None,
)

if category_column is None:
    raise ValueError(
        "No recognised physical-screening category column was found."
    )

if "Station_ID" not in assessments.columns:
    raise ValueError("Station_ID is missing from the assessment file.")

assessments[category_column] = (
    assessments[category_column]
    .astype(str)
    .str.strip()
    .str.title()
)

spatial_shortlist = set(
    stations.loc[
        stations["Overall_Suitability_Rank"] <= 22,
        "Station_ID",
    ]
)

retained_and_conditional = set(
    assessments.loc[
        assessments[category_column].isin(["High", "Medium"]),
        "Station_ID",
    ]
)

retained_immediate = set(
    assessments.loc[
        assessments[category_column].eq("High"),
        "Station_ID",
    ]
)

analysis_sets = {
    "Spatial shortlist": spatial_shortlist,
    "Retained + conditional": retained_and_conditional,
    "Retained": retained_immediate,
}

expected_counts = {
    "Spatial shortlist": 22,
    "Retained + conditional": 14,
    "Retained": 10,
}

for scenario, station_ids in analysis_sets.items():
    if len(station_ids) != expected_counts[scenario]:
        raise ValueError(
            f"{scenario} should contain {expected_counts[scenario]} "
            f"stations but contains {len(station_ids)}."
        )

    unknown_ids = station_ids - set(stations["Station_ID"])
    if unknown_ids:
        raise ValueError(
            f"{scenario} contains unknown Station_ID values: "
            + ", ".join(sorted(unknown_ids))
        )


# =====================================================
# 4. Coverage and redundancy metrics
# =====================================================

radii_m = [1000, 2000, 3000, 5000]
all_coordinates = stations[["Easting_m", "Northing_m"]].to_numpy()

summary_rows = []
node_diagnostics = stations.copy()
pair_rows = []

for scenario, station_ids in analysis_sets.items():
    selected = (
        stations[stations["Station_ID"].isin(station_ids)]
        .sort_values("Overall_Suitability_Rank")
        .reset_index(drop=True)
    )

    selected_coordinates = selected[[
        "Easting_m",
        "Northing_m",
    ]].to_numpy()

    distances_to_selected = cdist(
        all_coordinates,
        selected_coordinates,
        metric="euclidean",
    )

    nearest_distance = distances_to_selected.min(axis=1)
    nearest_index = distances_to_selected.argmin(axis=1)
    nearest_station_ids = selected.iloc[
        nearest_index
    ]["Station_ID"].to_numpy()

    scenario_key = (
        scenario.lower()
        .replace(" + ", "_")
        .replace(" ", "_")
    )

    node_diagnostics[
        f"Nearest_{scenario_key}_Station_ID"
    ] = nearest_station_ids

    node_diagnostics[
        f"Nearest_{scenario_key}_Distance_m"
    ] = nearest_distance

    selected_distance_matrix = squareform(
        pdist(selected_coordinates)
    )
    np.fill_diagonal(selected_distance_matrix, np.inf)
    nearest_selected_distance = selected_distance_matrix.min(axis=1)

    pair_distances = pdist(selected_coordinates)

    for first_index, second_index in combinations(
        range(len(selected)),
        2,
    ):
        distance = selected_distance_matrix[
            first_index,
            second_index,
        ]
        pair_rows.append({
            "Scenario": scenario,
            "Station_ID_1": selected.loc[first_index, "Station_ID"],
            "Station_Name_1": selected.loc[first_index, "name"],
            "Station_ID_2": selected.loc[second_index, "Station_ID"],
            "Station_Name_2": selected.loc[second_index, "name"],
            "Pairwise_Distance_m": distance,
            "Overlapping_1km_Catchments": distance <= 2000,
        })

    for radius in radii_m:
        number_within_radius = (
            distances_to_selected <= radius
        ).sum(axis=1)

        covered = number_within_radius >= 1
        multiply_covered = number_within_radius >= 2

        node_diagnostics[
            f"{scenario_key}_Sites_within_{radius}m"
        ] = number_within_radius

        summary_rows.append({
            "Scenario": scenario,
            "Number_of_Selected_Sites": len(selected),
            "Radius_m": radius,
            "Network_Nodes_Covered": int(covered.sum()),
            "Network_Coverage_Percent": (
                covered.mean() * 100
            ),
            "Network_Nodes_Multiply_Covered": int(
                multiply_covered.sum()
            ),
            "Network_Redundancy_Percent": (
                multiply_covered.mean() * 100
            ),
            "Mean_Selected_Sites_within_Radius": (
                number_within_radius.mean()
            ),
            "Maximum_Selected_Sites_within_Radius": int(
                number_within_radius.max()
            ),
            "Mean_Nearest_Selected_Distance_m": (
                nearest_distance.mean()
            ),
            "Median_Nearest_Selected_Distance_m": (
                np.median(nearest_distance)
            ),
            "P90_Nearest_Selected_Distance_m": (
                np.percentile(nearest_distance, 90)
            ),
            "Maximum_Nearest_Selected_Distance_m": (
                nearest_distance.max()
            ),
            "Minimum_Selected_Nearest_Neighbour_m": (
                nearest_selected_distance.min()
            ),
            "Median_Selected_Nearest_Neighbour_m": (
                np.median(nearest_selected_distance)
            ),
            "Mean_Selected_Nearest_Neighbour_m": (
                nearest_selected_distance.mean()
            ),
            "Maximum_Selected_Nearest_Neighbour_m": (
                nearest_selected_distance.max()
            ),
            "Selected_Site_Pairs_within_500m": int(
                (pair_distances <= 500).sum()
            ),
            "Selected_Site_Pairs_within_1000m": int(
                (pair_distances <= 1000).sum()
            ),
            "Selected_Site_Pairs_with_Overlapping_1km_Catchments": int(
                (pair_distances <= 2000).sum()
            ),
        })


# =====================================================
# 5. Save tabular outputs
# =====================================================

summary = pd.DataFrame(summary_rows)
pairs = pd.DataFrame(pair_rows).sort_values([
    "Scenario",
    "Pairwise_Distance_m",
])

summary_file = RESULTS / "Spatial_Coverage_Redundancy_Summary.csv"
node_file = RESULTS / "Spatial_Coverage_Node_Diagnostics.csv"
pair_file = RESULTS / "Spatial_Coverage_Selected_Pairs.csv"

summary.to_csv(summary_file, index=False)
node_diagnostics.to_csv(node_file, index=False)
pairs.to_csv(pair_file, index=False)


# =====================================================
# 6. Create a comparative coverage figure
# =====================================================

scenario_colours = {
    "Spatial shortlist": "#C0392B",
    "Retained + conditional": "#D68910",
    "Retained": "#1E8449",
}

fig, axes = plt.subplots(
    1,
    3,
    figsize=(15, 5.5),
    sharex=True,
    sharey=True,
    constrained_layout=True,
)

for axis, (scenario, station_ids) in zip(
    axes,
    analysis_sets.items(),
):
    selected = stations[
        stations["Station_ID"].isin(station_ids)
    ]
    colour = scenario_colours[scenario]

    axis.scatter(
        stations["Easting_m"] / 1000,
        stations["Northing_m"] / 1000,
        s=9,
        color="#9E9E9E",
        alpha=0.65,
        label="All candidate stations",
        zorder=2,
    )

    for _, site in selected.iterrows():
        circle = Circle(
            (
                site["Easting_m"] / 1000,
                site["Northing_m"] / 1000,
            ),
            radius=2,
            facecolor=colour,
            edgecolor=colour,
            alpha=0.08,
            linewidth=0.7,
            zorder=1,
        )
        axis.add_patch(circle)

    axis.scatter(
        selected["Easting_m"] / 1000,
        selected["Northing_m"] / 1000,
        s=34,
        color=colour,
        edgecolor="white",
        linewidth=0.5,
        label=f"Selected sites (n = {len(selected)})",
        zorder=3,
    )

    axis.set_title(scenario, fontsize=11, fontweight="bold")
    axis.set_xlabel("Easting (km)")
    axis.set_aspect("equal", adjustable="box")
    axis.grid(color="#D9D9D9", linewidth=0.4, alpha=0.6)
    axis.legend(loc="lower left", fontsize=8, frameon=True)

axes[0].set_ylabel("Northing (km)")
fig.suptitle(
    "Spatial coverage and redundancy of candidate deployment sets\n"
    "Translucent circles indicate 2 km straight-line proximity zones",
    fontsize=13,
    fontweight="bold",
)

figure_png = FIGURES / "Spatial_Coverage_and_Redundancy.png"
figure_pdf = FIGURES / "Spatial_Coverage_and_Redundancy.pdf"

fig.savefig(figure_png, dpi=300, bbox_inches="tight")
fig.savefig(figure_pdf, bbox_inches="tight")
plt.close(fig)


# =====================================================
# 7. Display the principal findings
# =====================================================

display_columns = [
    "Scenario",
    "Number_of_Selected_Sites",
    "Radius_m",
    "Network_Coverage_Percent",
    "Network_Redundancy_Percent",
    "Median_Nearest_Selected_Distance_m",
    "Maximum_Nearest_Selected_Distance_m",
    "Median_Selected_Nearest_Neighbour_m",
    "Selected_Site_Pairs_with_Overlapping_1km_Catchments",
]

print("\nSpatial coverage and redundancy summary:")
print(
    summary[display_columns]
    .round(2)
    .to_string(index=False)
)

print("\nOutputs saved successfully:")
print(summary_file)
print(node_file)
print(pair_file)
print(figure_png)
print(figure_pdf)
