# Accra EV-Charging Suitability

Python-based GIS and multi-criteria decision analysis (MCDA) workflow for prioritising existing fuel stations for electric-vehicle charging infrastructure in metropolitan Accra, Ghana.

## Study overview

The revised workflow evaluates 232 unique fuel stations after two confirmed duplicate OpenStreetMap representations were removed from the original 234-record extract. It combines three spatial dimensions:

- residential demand, represented by population within a 1 km baseline buffer;
- destination demand, represented by proximity to universities, markets, shopping malls and transport terminals; and
- grid accessibility, represented by proximity to electrical substations.

The component indices are combined using an equal-weight MCDA model. Stations are ranked and classified using Jenks Natural Breaks before a non-compensatory physical and operational screening stage. The repository also contains the revision analyses used to test population-buffer choice, criterion and destination-category weights, alternative normalisation, alternative aggregation, spatial coverage and redundancy, three-bay feasibility, operational capacity and spatial-data quality.

## Repository structure

```text
accra-ev-charging-suitability/
├── README.md
├── CHANGELOG.md
├── requirements.txt
├── scripts/
├── Data/
├── Results/
└── Maps/
```

Large source datasets, intermediate spatial outputs and imagery used for desktop assessment are not redistributed.

## Software and setup

Python 3.11 or later is recommended. From the project root, run:

```bash
python -m pip install -r requirements.txt
```

`tkinter`, used by the physical-assessment interface, is supplied with most standard Python installations. All scripts obtain the project root from `scripts/config.py`. Users may override the detected root through the `EV_CHARGING_PROJECT_DIR` environment variable.

## Data preparation and duplicate correction

Download the source data described in [Data/README.md](Data/README.md) and preserve the stated folder structure. If starting from the archived 234-record fuel-station extract, run `13H_Remove_Confirmed_Fuel_Station_Duplicates.py` once before the main workflow. It backs up the original file, removes the confirmed duplicate records FS170 and FS103, preserves the retained station identifiers and writes a deduplication audit log. Do not run it on an already corrected 232-record file.

## Recommended execution order

1. `01_Load_Data.py` — inspect source datasets.
2. `13H_Remove_Confirmed_Fuel_Station_Duplicates.py` — one-time correction when using the original 234-record fuel-station extract.
3. `02_Data_Preparation.py` — clean and project vector data.
4. `03_Distance_Analysis.py` — calculate nearest-feature distances.
5. `04_Population_Analysis.py` — estimate population within the 1 km baseline buffer.
6. `05_Normalization.py` — normalise population and proximity variables.
7. `06_Destination_Demand_Index.py` — construct the Destination Demand Index while preserving existing station identifiers.
8. `07_Grid_Suitability_Analysis.py` — construct the Grid Accessibility Index.
9. `08_MCDA_Analysis.py` — calculate the baseline Overall Suitability Index.
10. `09_Suitability_Mapping.py` — classify and map suitability results.
11. `10_Candidate_Site_Selection.py` — identify the 22 Very High-suitability stations.
12. `10B_Physical_Assessment_Tool.py` and `10C_Physical_Assessment_Results.py` — record and process desktop screening.
13. `11_Sensitivity_Analysis.py` and `11B_Population_Buffer_Sensitivity.py` — test MCDA weights and population buffers.
14. `13A_Alternative_Normalization.py` and `13B_Alternative_Aggregation.py` — test percentile normalisation and geometric-mean aggregation.
15. `13C_Spatial_Coverage_and_Redundancy.py` — assess nested deployment sets.
16. `13D_Physical_Capacity_Recheck.py` and `13E_Charging_Bay_Operational_Capacity.py` — document the three-bay recheck and illustrative capacity scenarios.
17. `13F_DDI_Weight_Sensitivity.py` — test internal destination-category weights.
18. `13G_Spatial_Data_Quality_Audit.py` — produce the final spatial-data audit.
19. `12_Manuscript_Figures_and_Tables.py`, `12C_Final_Publication_Map.py`, `12E_Study_Area_Map.py`, `13I_Analytical_Framework_and_System_Model.py` and `13J_TRIP_Graphical_Abstract.py` — generate publication outputs.

Example:

```bash
python scripts/02_Data_Preparation.py
```

## Publication figures

| Output | Generating script |
|---|---|
| Analytical framework and system model | `13I_Analytical_Framework_and_System_Model.py` |
| Fuel-station study-area map | `12E_Study_Area_Map.py` |
| Suitability-score and class distributions | `12_Manuscript_Figures_and_Tables.py` |
| Overall Suitability Index classes | `09_Suitability_Mapping.py` |
| Population-buffer sensitivity | `12_Manuscript_Figures_and_Tables.py` |
| Physical-screening outcomes | `12C_Final_Publication_Map.py` |
| Spatial coverage and redundancy | `13C_Spatial_Coverage_and_Redundancy.py` |
| Graphical abstract | `13J_TRIP_Graphical_Abstract.py` |

## Revision-check outputs

Checked summary CSV files are included in `Results/revision_checks/`. They document the alternative normalisation and aggregation tests, destination-weight sensitivity, spatial coverage, charging-bay capacity scenarios and duplicate resolution. Full spatial outputs can be regenerated after the source datasets have been supplied.

## Methodological limitation

The Grid Accessibility Index is a proximity proxy. It does not measure feeder capacity, transformer loading, voltage compatibility, connection cost or reinforcement requirements. Field measurement, operator consultation, utility assessment and engineering design remain necessary before an investment decision.

## Data and code availability

Source data are available from their providers as documented in [Data/README.md](Data/README.md). The scripts reproduce the cleaned 232-station workflow and revision-specific validation analyses when the required source data are supplied.

## Author

Sufyan Yakubu

## Citation

The formal citation for the associated manuscript and a permanent repository DOI will be added when available.
