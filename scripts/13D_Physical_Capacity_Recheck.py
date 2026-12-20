"""
Project:
Spatial Decision Support Framework for EV Charging Infrastructure Planning

Script:
13D_Physical_Capacity_Recheck.py

Research Objective:
Recheck the 22 shortlisted fuel stations using an explicit visual benchmark
of apparent space for at least three passenger-vehicle charging bays.

Important Interpretation:
This revision-stage check does not establish a compliant site layout or a
verified charger count. Field measurements, safety design, electrical
assessment and operator consultation remain necessary.

The original Physical_Assessment_Progress.csv is not modified. Results are
saved to Physical_Assessment_Capacity_Recheck.csv.

Author:
Sufyan Yakubu
"""

from pathlib import Path
import webbrowser

import pandas as pd
import tkinter as tk
from tkinter import messagebox
from tkinter import ttk


# =====================================================
# 1. Project folders and files
# =====================================================

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
RESULTS_DIR = PROJECT_DIR / "Results"

input_file = RESULTS_DIR / "Physical_Assessment_Progress.csv"
output_file = RESULTS_DIR / "Physical_Assessment_Capacity_Recheck.csv"

if not input_file.exists():
    raise FileNotFoundError(
        f"Physical-assessment input file not found:\n{input_file}"
    )


# =====================================================
# 2. Load prior progress or initialise the recheck
# =====================================================

if output_file.exists():
    assessment_data = pd.read_csv(output_file)
    print("Existing capacity-recheck progress loaded.")
else:
    assessment_data = pd.read_csv(input_file)
    print("New capacity-oriented recheck started.")

assessment_data = assessment_data.sort_values(
    "Overall_Suitability_Rank"
).reset_index(drop=True)

new_columns = [
    "Capacity_Check_Category",
    "Capacity_Check_Notes",
    "Capacity_Check_Date",
]

for column in new_columns:
    if column not in assessment_data.columns:
        assessment_data[column] = ""


# =====================================================
# 3. Assessment categories
# =====================================================

capacity_choices = [
    "Select",
    "At least 3 bays apparent",
    "3 bays possible with reconfiguration",
    "Fewer than 3 bays apparent",
    "Uncertain",
]

benchmark_text = (
    "Assess whether the available imagery reasonably indicates space for "
    "at least three passenger-vehicle charging bays without obvious "
    "obstruction to fuel pumps, tanker access or principal vehicle "
    "circulation. This is a visual planning benchmark, not a measured "
    "engineering layout."
)


# =====================================================
# 4. Helper functions
# =====================================================

def clean_text(value):
    if pd.isna(value):
        return ""
    return str(value)


def existing_choice(value):
    cleaned = clean_text(value)
    if cleaned in capacity_choices:
        return cleaned
    return "Select"


def completed_count():
    values = assessment_data["Capacity_Check_Category"]
    completed = (
        values.notna()
        & values.astype(str).str.strip().ne("")
        & values.astype(str).str.strip().ne("Select")
    ).sum()
    return int(completed)


def save_current_station(show_message=False):
    category = capacity_variable.get().strip()

    if category == "Select":
        messagebox.showwarning(
            "Capacity category required",
            "Select a capacity category before saving.",
        )
        return False

    assessment_data.at[
        current_position,
        "Capacity_Check_Category",
    ] = category

    assessment_data.at[
        current_position,
        "Capacity_Check_Notes",
    ] = capacity_notes.get("1.0", tk.END).strip()

    assessment_data.at[
        current_position,
        "Capacity_Check_Date",
    ] = check_date_variable.get().strip()

    assessment_data.to_csv(output_file, index=False)
    update_progress()

    if show_message:
        messagebox.showinfo(
            "Saved",
            f"Capacity recheck saved to:\n{output_file}",
        )

    return True


def update_progress():
    progress_variable.set(
        f"Station {current_position + 1} of {len(assessment_data)} | "
        f"Completed: {completed_count()}"
    )


# =====================================================
# 5. Application window
# =====================================================

application = tk.Tk()
application.title("EV Charging Three-Bay Capacity Recheck")
application.geometry("1020x860")
application.minsize(940, 760)

current_position = 0

station_heading = tk.StringVar()
station_information = tk.StringVar()
existing_assessment_variable = tk.StringVar()
progress_variable = tk.StringVar()
capacity_variable = tk.StringVar(value="Select")
check_date_variable = tk.StringVar()


# =====================================================
# 6. Header and benchmark statement
# =====================================================

ttk.Label(
    application,
    text="Revision-Stage Charging-Bay Capacity Recheck",
    font=("Arial", 16, "bold"),
).pack(pady=(14, 4))

ttk.Label(
    application,
    textvariable=progress_variable,
    font=("Arial", 10),
).pack(pady=(0, 8))

benchmark_frame = ttk.LabelFrame(
    application,
    text="Three-bay visual benchmark",
)
benchmark_frame.pack(fill="x", padx=20, pady=6)

ttk.Label(
    benchmark_frame,
    text=benchmark_text,
    wraplength=920,
    justify="left",
    font=("Arial", 10, "italic"),
).pack(anchor="w", padx=12, pady=10)


# =====================================================
# 7. Station and existing-assessment information
# =====================================================

station_frame = ttk.LabelFrame(application, text="Candidate station")
station_frame.pack(fill="x", padx=20, pady=6)

ttk.Label(
    station_frame,
    textvariable=station_heading,
    font=("Arial", 14, "bold"),
).pack(anchor="w", padx=12, pady=(10, 4))

ttk.Label(
    station_frame,
    textvariable=station_information,
    justify="left",
    font=("Arial", 10),
).pack(anchor="w", padx=12, pady=(0, 8))

ttk.Label(
    station_frame,
    textvariable=existing_assessment_variable,
    wraplength=920,
    justify="left",
    font=("Arial", 9),
).pack(anchor="w", padx=12, pady=(0, 10))


# =====================================================
# 8. Map controls
# =====================================================

map_frame = ttk.Frame(application)
map_frame.pack(pady=5)


def open_google_maps():
    row = assessment_data.iloc[current_position]
    if "Google_Maps_Link" in assessment_data.columns:
        link = clean_text(row.get("Google_Maps_Link", ""))
    else:
        link = ""

    if not link:
        latitude = row.get("Latitude")
        longitude = row.get("Longitude")
        link = f"https://www.google.com/maps?q={latitude},{longitude}"

    webbrowser.open(link)


def open_google_earth():
    row = assessment_data.iloc[current_position]
    latitude = row.get("Latitude")
    longitude = row.get("Longitude")
    webbrowser.open(
        f"https://earth.google.com/web/search/{latitude},{longitude}"
    )


ttk.Button(
    map_frame,
    text="Open Google Maps",
    command=open_google_maps,
).grid(row=0, column=0, padx=8)

ttk.Button(
    map_frame,
    text="Open Google Earth",
    command=open_google_earth,
).grid(row=0, column=1, padx=8)


# =====================================================
# 9. Capacity-recheck form
# =====================================================

form_frame = ttk.LabelFrame(
    application,
    text="Capacity-oriented visual judgement",
)
form_frame.pack(fill="both", expand=True, padx=20, pady=6)

ttk.Label(
    form_frame,
    text="Apparent three-bay capacity:",
).grid(row=0, column=0, sticky="w", padx=12, pady=8)

capacity_box = ttk.Combobox(
    form_frame,
    textvariable=capacity_variable,
    values=capacity_choices,
    state="readonly",
    width=38,
)
capacity_box.grid(row=0, column=1, sticky="w", padx=12, pady=8)

ttk.Label(
    form_frame,
    text="Recheck date:",
).grid(row=1, column=0, sticky="w", padx=12, pady=8)

ttk.Entry(
    form_frame,
    textvariable=check_date_variable,
    width=26,
).grid(row=1, column=1, sticky="w", padx=12, pady=8)

ttk.Label(
    form_frame,
    text="Capacity judgement and visible evidence:",
).grid(row=2, column=0, sticky="nw", padx=12, pady=8)

capacity_notes = tk.Text(
    form_frame,
    width=72,
    height=9,
    wrap="word",
)
capacity_notes.grid(row=2, column=1, sticky="nsew", padx=12, pady=8)

form_frame.columnconfigure(1, weight=1)
form_frame.rowconfigure(2, weight=1)


# =====================================================
# 10. Load and navigate stations
# =====================================================

def load_station():
    row = assessment_data.iloc[current_position]

    station_id = clean_text(row.get("Station_ID"))
    station_name = clean_text(row.get("name")) or "Unnamed station"

    station_heading.set(f"{station_id} — {station_name}")

    evidence = clean_text(row.get("Evidence_File", ""))
    station_information.set(
        f"Overall rank: {int(row['Overall_Suitability_Rank'])}\n"
        f"Existing physical category: {clean_text(row.get('Space_Category'))}\n"
        f"Existing bay-space assessment: "
        f"{clean_text(row.get('Bay_Space_Assessment'))}\n"
        f"Imagery date: {clean_text(row.get('Imagery_Date'))}\n"
        f"Evidence file(s): {evidence}"
    )

    existing_assessment_variable.set(
        "Existing assessment notes: "
        + clean_text(row.get("Assessment_Notes", ""))
    )

    capacity_variable.set(
        existing_choice(row.get("Capacity_Check_Category", ""))
    )
    check_date_variable.set(
        clean_text(row.get("Capacity_Check_Date", ""))
    )
    capacity_notes.delete("1.0", tk.END)
    capacity_notes.insert(
        "1.0",
        clean_text(row.get("Capacity_Check_Notes", "")),
    )

    update_progress()


def go_next():
    global current_position
    if not save_current_station():
        return
    if current_position < len(assessment_data) - 1:
        current_position += 1
        load_station()
    else:
        messagebox.showinfo(
            "Recheck complete",
            "You have reached the final shortlisted station.",
        )


def go_previous():
    global current_position
    if current_position > 0:
        current_position -= 1
        load_station()


button_frame = ttk.Frame(application)
button_frame.pack(pady=(4, 14))

ttk.Button(
    button_frame,
    text="Previous",
    command=go_previous,
).grid(row=0, column=0, padx=6)

ttk.Button(
    button_frame,
    text="Save",
    command=lambda: save_current_station(show_message=True),
).grid(row=0, column=1, padx=6)

ttk.Button(
    button_frame,
    text="Save and Next",
    command=go_next,
).grid(row=0, column=2, padx=6)

ttk.Button(
    button_frame,
    text="Close",
    command=application.destroy,
).grid(row=0, column=3, padx=6)


load_station()
application.mainloop()
