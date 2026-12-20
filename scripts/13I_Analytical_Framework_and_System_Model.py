"""
Generate the revised two-panel analytical-framework and system-model figure.

The script is standalone and can be run directly in Spyder. If it is stored in
EV_Charging_PhD/Python, the project directory is detected automatically and
the outputs are saved in EV_Charging_PhD/Maps/Manuscript_Figures.
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


# -----------------------------------------------------------------------------
# 1. Project folders and output files
# -----------------------------------------------------------------------------

try:
    SCRIPT_FILE = Path(__file__).resolve()
    PROJECT_DIR = SCRIPT_FILE.parent.parent
except NameError:
    # Fallback for execution in an interactive console.
    PROJECT_DIR = Path.cwd()
    if PROJECT_DIR.name.lower() == "python":
        PROJECT_DIR = PROJECT_DIR.parent

OUTPUT_DIR = PROJECT_DIR / "Maps" / "Manuscript_Figures"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PNG_OUTPUT = OUTPUT_DIR / "Figure_1_Analytical_Framework_and_System_Model.png"
PDF_OUTPUT = OUTPUT_DIR / "Figure_1_Analytical_Framework_and_System_Model.pdf"


# -----------------------------------------------------------------------------
# 2. Figure style and reusable drawing functions
# -----------------------------------------------------------------------------

INK = "#142633"
NAVY = "#245B7A"
LINE = "#263A48"
PASTEL = ["#DCEAF5", "#E2F0DD", "#FFF0C9", "#FCE2D2", "#E7E0F5"]


def add_box(ax, xy, width, height, text, colour, fontsize=8.3, bold=False):
    """Add a rounded rectangular process box and centred text."""
    patch = FancyBboxPatch(
        xy,
        width,
        height,
        boxstyle="round,pad=0.012,rounding_size=0.018",
        linewidth=1.25,
        edgecolor=LINE,
        facecolor=colour,
    )
    ax.add_patch(patch)
    ax.text(
        xy[0] + width / 2,
        xy[1] + height / 2,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        fontweight="bold" if bold else "normal",
        color=INK,
        family="DejaVu Sans",
        linespacing=1.12,
    )


def add_arrow(ax, start, end):
    """Add a directional connector that stops outside the receiving box."""
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=14,
            linewidth=1.7,
            color=NAVY,
            shrinkA=0,
            shrinkB=0,
        )
    )


# -----------------------------------------------------------------------------
# 3. Create the two-panel figure
# -----------------------------------------------------------------------------

fig, axes = plt.subplots(
    1,
    2,
    figsize=(12.0, 8.1),
    gridspec_kw={"wspace": 0.13},
)

for ax in axes:
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")


# Panel (a): analytical framework
ax = axes[0]
ax.text(
    0.5,
    0.965,
    "(a) Analytical framework",
    ha="center",
    va="top",
    fontsize=14,
    fontweight="bold",
    color=INK,
    family="DejaVu Sans",
)

stages = [
    (
        "1",
        "Data preparation and quality control",
        "Fuel stations, population, destinations and substations\n"
        "Audit, duplicate removal and harmonisation",
    ),
    (
        "2",
        "Spatial-variable and index construction",
        "Population extraction, proximity analysis and normalisation\n"
        "RDI, DDI and GAI",
    ),
    (
        "3",
        "Suitability modelling and robustness",
        "Equal-weight MCDA, Jenks classification and sensitivity tests\n"
        "Ranked 22-site spatial shortlist",
    ),
    (
        "4",
        "Physical and operational screening",
        "Imagery-based feasibility assessment and three-bay recheck\n"
        "Retained, conditional, excluded, field-check or ineligible",
    ),
    (
        "5",
        "Network synthesis and implementation",
        "Coverage, separation and redundancy assessment\n"
        "Phased priorities for detailed appraisal",
    ),
]

stage_tops = [0.895, 0.725, 0.555, 0.385, 0.215]

for index, ((number, title, body), top) in enumerate(zip(stages, stage_tops)):
    bottom = top - 0.125
    add_box(ax, (0.08, bottom), 0.84, 0.125, "", PASTEL[index])

    ax.text(
        0.125,
        bottom + 0.086,
        number,
        ha="center",
        va="center",
        fontsize=11,
        fontweight="bold",
        color="white",
        family="DejaVu Sans",
        bbox={
            "boxstyle": "circle,pad=0.34",
            "facecolor": NAVY,
            "edgecolor": NAVY,
        },
    )

    ax.text(
        0.53,
        bottom + 0.088,
        title,
        ha="center",
        va="center",
        fontsize=9.2,
        fontweight="bold",
        color=INK,
        family="DejaVu Sans",
    )

    ax.text(
        0.50,
        bottom + 0.040,
        body,
        ha="center",
        va="center",
        fontsize=7.4,
        color=INK,
        family="DejaVu Sans",
        linespacing=1.15,
    )

    if index < 4:
        add_arrow(
            ax,
            (0.5, bottom - 0.010),
            (0.5, stage_tops[index + 1] + 0.010),
        )


# Panel (b): system model
ax = axes[1]
ax.text(
    0.5,
    0.965,
    "(b) System model",
    ha="center",
    va="top",
    fontsize=14,
    fontweight="bold",
    color=INK,
    family="DejaVu Sans",
)

add_box(
    ax,
    (0.06, 0.805),
    0.88,
    0.085,
    "Spatial inputs\nPopulation | Activity destinations | Electrical substations",
    PASTEL[0],
    8.6,
    True,
)

add_box(ax, (0.06, 0.660), 0.25, 0.095, "RDI\nResidential\ndemand", PASTEL[1], 8.5, True)
add_box(ax, (0.375, 0.660), 0.25, 0.095, "DDI\nDestination\ndemand", PASTEL[1], 8.5, True)
add_box(ax, (0.69, 0.660), 0.25, 0.095, "GAI\nGrid\nproximity", PASTEL[1], 8.5, True)

for x_position in [0.185, 0.5, 0.815]:
    add_arrow(ax, (0.5, 0.795), (x_position, 0.765))

add_box(
    ax,
    (0.24, 0.500),
    0.52,
    0.095,
    "Equal-weight MCDA\nOSI and station ranking",
    PASTEL[2],
    9.2,
    True,
)

for x_position in [0.185, 0.5, 0.815]:
    add_arrow(ax, (x_position, 0.650), (0.5, 0.605))

add_box(
    ax,
    (0.24, 0.355),
    0.52,
    0.085,
    "Jenks classification\n22 Very High-suitability stations",
    PASTEL[2],
    8.8,
    True,
)
add_arrow(ax, (0.5, 0.490), (0.5, 0.450))

add_box(
    ax,
    (0.06, 0.190),
    0.40,
    0.100,
    "Non-compensatory\nphysical screening",
    PASTEL[3],
    9.0,
    True,
)
add_box(
    ax,
    (0.54, 0.190),
    0.40,
    0.100,
    "Network coverage\nand redundancy",
    PASTEL[3],
    9.0,
    True,
)
add_arrow(ax, (0.43, 0.345), (0.26, 0.300))
add_arrow(ax, (0.57, 0.345), (0.74, 0.300))

add_box(
    ax,
    (0.16, 0.035),
    0.68,
    0.090,
    "Phased implementation priorities\n"
    "Field, utility and engineering appraisal",
    PASTEL[4],
    9.0,
    True,
)
add_arrow(ax, (0.26, 0.180), (0.41, 0.135))
add_arrow(ax, (0.74, 0.180), (0.59, 0.135))


# -----------------------------------------------------------------------------
# 4. Save and display the figure
# -----------------------------------------------------------------------------

fig.savefig(
    PNG_OUTPUT,
    dpi=600,
    bbox_inches="tight",
    pad_inches=0.05,
    facecolor="white",
)
fig.savefig(
    PDF_OUTPUT,
    bbox_inches="tight",
    pad_inches=0.05,
    facecolor="white",
)

print("Figure 1 generated successfully.")
print(f"PNG output: {PNG_OUTPUT}")
print(f"PDF output: {PDF_OUTPUT}")

plt.show()

