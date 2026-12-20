"""
Illustrative charging-bay operational-capacity analysis.

Purpose
-------
Relate daily charging demand, session duration and bay numbers to the service
capacity of shortlisted fuel stations. This is a planning scenario rather
than a site-specific demand forecast because observed arrival and charging
data are not available for metropolitan Accra.

Outputs
-------
Results/Charging_Bay_Operational_Capacity.csv
Results/Charging_Bay_Demand_Scenarios.csv
Results/Charging_Bay_Operational_Capacity_Summary.txt
"""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd


# =====================================================
# 1. Project folders
# =====================================================

SCRIPT_DIR = Path(__file__).resolve().parent

# The script may be kept in either <project>/Python or <project>/scripts.
if SCRIPT_DIR.name.lower() in {"python", "scripts"}:
    PROJECT_DIR = SCRIPT_DIR.parent
else:
    PROJECT_DIR = SCRIPT_DIR

RESULTS_DIR = PROJECT_DIR / "Results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# =====================================================
# 2. Transparent planning assumptions
# =====================================================

# Illustrative energy delivered per charging session.
SESSION_ENERGY_KWH = 23.3

# Existing daily-energy case used only as a planning reference. Multipliers
# test growth rather than claiming observed site-specific demand.
BASE_DAILY_ENERGY_KWH = 176.0
DEMAND_MULTIPLIERS = [1, 2, 3, 4, 5]

# A 16-hour staffed/accessible operating window is tested. Change this value
# if a different operating schedule is more appropriate.
OPERATING_HOURS_PER_DAY = 16

# The bay is not assumed to be continuously occupied. Seventy per cent is a
# conservative planning utilisation ceiling that preserves operational slack.
TARGET_BAY_UTILISATION = 0.70

# The range reflects uncertainty in plug-in, charging and departure time.
SESSION_DURATIONS_MIN = [32, 37, 42]
BAY_COUNTS = [1, 2, 3]


# =====================================================
# 3. Bay service-capacity scenarios
# =====================================================

capacity_rows = []
available_minutes = OPERATING_HOURS_PER_DAY * 60

for duration in SESSION_DURATIONS_MIN:
    for bays in BAY_COUNTS:
        theoretical_sessions = bays * available_minutes / duration
        planning_sessions = math.floor(
            theoretical_sessions * TARGET_BAY_UTILISATION + 1e-9
        )
        capacity_rows.append(
            {
                "Number_of_Bays": bays,
                "Session_Duration_min": duration,
                "Operating_Hours_per_Day": OPERATING_HOURS_PER_DAY,
                "Target_Bay_Utilisation": TARGET_BAY_UTILISATION,
                "Theoretical_Sessions_per_Day": theoretical_sessions,
                "Planning_Sessions_per_Day": planning_sessions,
                "Planning_Energy_Throughput_kWh_per_Day": (
                    planning_sessions * SESSION_ENERGY_KWH
                ),
            }
        )

capacity = pd.DataFrame(capacity_rows)


# =====================================================
# 4. Demand-growth scenarios and required bays
# =====================================================

demand_rows = []

for multiplier in DEMAND_MULTIPLIERS:
    daily_energy = BASE_DAILY_ENERGY_KWH * multiplier
    daily_sessions = daily_energy / SESSION_ENERGY_KWH

    for duration in SESSION_DURATIONS_MIN:
        occupied_minutes = daily_sessions * duration
        effective_minutes_per_bay = available_minutes * TARGET_BAY_UTILISATION
        required_bays = math.ceil(occupied_minutes / effective_minutes_per_bay)

        demand_rows.append(
            {
                "Demand_Multiplier": multiplier,
                "Daily_Energy_Demand_kWh": daily_energy,
                "Energy_per_Session_kWh": SESSION_ENERGY_KWH,
                "Estimated_Sessions_per_Day": daily_sessions,
                "Session_Duration_min": duration,
                "Operating_Hours_per_Day": OPERATING_HOURS_PER_DAY,
                "Target_Bay_Utilisation": TARGET_BAY_UTILISATION,
                "Required_Bays": required_bays,
            }
        )

demand = pd.DataFrame(demand_rows)


# =====================================================
# 5. Save and report
# =====================================================

capacity_path = RESULTS_DIR / "Charging_Bay_Operational_Capacity.csv"
demand_path = RESULTS_DIR / "Charging_Bay_Demand_Scenarios.csv"
summary_path = RESULTS_DIR / "Charging_Bay_Operational_Capacity_Summary.txt"

capacity.to_csv(capacity_path, index=False)
demand.to_csv(demand_path, index=False)

conservative = capacity[capacity["Session_Duration_min"] == 42].copy()
base_demand = demand[
    (demand["Demand_Multiplier"] == 1)
    & (demand["Session_Duration_min"] == 42)
].iloc[0]

summary_lines = [
    "Illustrative charging-bay operational-capacity analysis",
    "",
    f"Energy per session: {SESSION_ENERGY_KWH:.1f} kWh",
    f"Reference daily energy: {BASE_DAILY_ENERGY_KWH:.1f} kWh/day",
    f"Operating window: {OPERATING_HOURS_PER_DAY} hours/day",
    f"Planning utilisation ceiling: {TARGET_BAY_UTILISATION:.0%}",
    "Session-duration range: "
    + ", ".join(str(x) for x in SESSION_DURATIONS_MIN)
    + " minutes",
    "",
    "Conservative 42-minute-session capacity:",
]

for row in conservative.itertuples(index=False):
    summary_lines.append(
        f"  {row.Number_of_Bays} bay(s): "
        f"{row.Planning_Sessions_per_Day} sessions/day, "
        f"{row.Planning_Energy_Throughput_kWh_per_Day:.1f} kWh/day"
    )

summary_lines.extend(
    [
        "",
        "Reference-demand result under the conservative 42-minute case:",
        f"  Estimated sessions: {base_demand.Estimated_Sessions_per_Day:.2f}/day",
        f"  Required bays: {int(base_demand.Required_Bays)}",
        "",
        "Interpretation:",
        "  The three-bay screen is a conservative physical-planning benchmark.",
        "  It is not evidence that three chargers are immediately required at",
        "  every station. Final bay and charger numbers require observed arrival",
        "  profiles, operator schedules, dwell times, queueing targets, electrical",
        "  capacity and field-verified site layouts.",
    ]
)

summary_path.write_text("\n".join(summary_lines), encoding="utf-8")

print("\nCharging-bay service capacity:")
print(capacity.to_string(index=False))

print("\nDemand-growth scenarios:")
print(demand.to_string(index=False))

print("\nOutputs saved successfully:")
print(capacity_path)
print(demand_path)
print(summary_path)

