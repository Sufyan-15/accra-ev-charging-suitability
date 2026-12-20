from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle, Wedge


# =====================================================
# 1. Project folders and output files
# =====================================================
# The script is intended to be stored in:
#   EV_Charging_PhD/Python/13J_TRIP_Graphical_Abstract.py
# It therefore finds the project directory without importing config.py.
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent

OUTPUT_DIR = PROJECT_DIR / "Maps" / "Manuscript_Figures"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PNG_OUTPUT = OUTPUT_DIR / "TRIP_Graphical_Abstract.png"
PDF_OUTPUT = OUTPUT_DIR / "TRIP_Graphical_Abstract.pdf"

INK = '#142633'
NAVY = '#245B7A'
BLUE = '#DCEAF5'
GREEN = '#E2F0DD'
YELLOW = '#FFF0C9'
PEACH = '#FCE2D2'
PURPLE = '#E7E0F5'
WHITE = '#FFFFFF'
GREY = '#60717D'
LIGHT_GREY = '#EFF3F5'
RED = '#C84A3D'
AMBER = '#E39A22'
DARK_GREEN = '#238B57'


def rounded_box(ax, x, y, w, h, colour, edge=INK, radius=0.018, lw=1.5):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f'round,pad=0.008,rounding_size={radius}',
        facecolor=colour, edgecolor=edge, linewidth=lw,
    )
    ax.add_patch(patch)
    return patch


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=18,
        linewidth=2.2, color=NAVY, shrinkA=0, shrinkB=0,
    ))


def stage_connector(ax, x1, y1, x2, y2):
    """Compact arrow used only in the gaps between the four main cards."""
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=14,
        linewidth=2.2, color=NAVY, shrinkA=0, shrinkB=0,
    ))


def station_icon(ax, cx, cy, scale=1.0, colour=NAVY):
    # Simple fuel-station pictogram drawn with native vector shapes.
    ax.add_patch(Rectangle((cx - 0.014*scale, cy - 0.026*scale),
                           0.028*scale, 0.052*scale,
                           facecolor=colour, edgecolor=colour))
    ax.add_patch(Rectangle((cx - 0.009*scale, cy + 0.006*scale),
                           0.018*scale, 0.012*scale,
                           facecolor=WHITE, edgecolor=WHITE))
    ax.plot([cx + 0.014*scale, cx + 0.026*scale, cx + 0.026*scale],
            [cy + 0.017*scale, cy + 0.005*scale, cy - 0.015*scale],
            color=colour, linewidth=2.3*scale)
    ax.add_patch(Circle((cx + 0.026*scale, cy - 0.017*scale),
                        0.004*scale, facecolor=colour, edgecolor=colour))


def location_pin(ax, cx, cy, colour=DARK_GREEN, scale=1.0):
    ax.add_patch(Circle((cx, cy + 0.008*scale), 0.012*scale,
                        facecolor=colour, edgecolor=WHITE, linewidth=1.0))
    ax.add_patch(FancyArrowPatch((cx, cy), (cx, cy - 0.022*scale),
                                 arrowstyle='-|>', mutation_scale=11*scale,
                                 color=colour, linewidth=1.5))


fig, ax = plt.subplots(figsize=(13.28, 5.80), dpi=200)
fig.patch.set_facecolor(WHITE)
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis('off')

# Title band
ax.text(0.5, 0.970, 'Prioritising existing fuel stations for EV charging in Accra, Ghana',
        ha='center', va='top', fontsize=17.8, fontweight='bold', color=INK)
ax.text(0.5, 0.875, 'GIS–MCDA ranking, physical screening and network appraisal',
        ha='center', va='top', fontsize=11.4, color=GREY)

# Main stage cards
card_y, card_h = 0.255, 0.545
# Equal horizontal spacing keeps each connector visually centred rather than
# making the arrowhead appear attached to only one of the adjacent cards.
xs = [0.018, 0.271, 0.524, 0.777]
# A slightly narrower card width leaves a genuine white channel for each
# inter-stage connector, including the external padding of FancyBboxPatch.
card_w = 0.205
colours = [BLUE, GREEN, YELLOW, PEACH]
stage_titles = [
    '1  Spatial evidence',
    '2  Suitability ranking',
    '3  Priority shortlist',
    '4  Feasibility screening',
]
for x, c, title in zip(xs, colours, stage_titles):
    rounded_box(ax, x, card_y, card_w, card_h, c)
    ax.text(x + card_w/2, card_y + card_h - 0.045, title,
            ha='center', va='center', fontsize=10.6, fontweight='bold', color=INK)

# Card 1: dataset and inputs
# The station count is deliberately separated from the descriptor to avoid
# competition between a pictogram and the text at graphical-abstract scale.
ax.text(xs[0] + card_w/2, card_y + 0.390, '232', ha='center', va='center',
        fontsize=28, fontweight='bold', color=NAVY)
ax.text(xs[0] + card_w/2, card_y + 0.335, 'existing fuel stations', ha='center',
        va='center', fontsize=10.2, fontweight='bold', color=INK)

input_rows = [
    ('Residential population', '#4A90C2'),
    ('Activity destinations', '#6AA85B'),
    ('Substation proximity', '#C58A2A'),
]
for idx, (label, colour) in enumerate(input_rows):
    yy = card_y + 0.245 - idx*0.070
    ax.add_patch(Circle((xs[0] + 0.045, yy), 0.014, facecolor=colour,
                        edgecolor=WHITE, linewidth=1.0))
    ax.text(xs[0] + 0.060, yy, label, ha='left', va='center',
            fontsize=8.2, color=INK)

ax.text(xs[0] + card_w/2, card_y + 0.035,
        'Verified and harmonised\nspatial layers',
        ha='center', va='center', fontsize=10.3, color=GREY, fontweight='bold')

# Card 2: indices and OSI
index_items = [
    ('RDI', 'Residential\ndemand', '#4A90C2'),
    ('DDI', 'Destination\ndemand', '#6AA85B'),
    ('GAI', 'Grid\naccessibility', '#C58A2A'),
]
# Redistribute the three indices within the narrower card.  This moves RDI
# and DDI slightly left and gives the GAI label adequate right-side clearance.
index_x_offsets = [0.035, 0.100, 0.165]
for x_offset, (abbr, label, colour) in zip(index_x_offsets, index_items):
    cx = xs[1] + x_offset
    cy = card_y + 0.375
    ax.add_patch(Circle((cx, cy), 0.027, facecolor=colour, edgecolor=WHITE,
                        linewidth=1.2))
    ax.text(cx, cy, abbr, ha='center', va='center', fontsize=9.0,
            fontweight='bold', color=WHITE)
    ax.text(cx, cy - 0.060, label, ha='center', va='top', fontsize=7.1,
            color=INK, linespacing=1.18)

ax.text(xs[1] + card_w/2, card_y + 0.205, 'Equal weights',
        ha='center', va='center', fontsize=9.3, fontweight='bold', color=INK)
arrow(ax, xs[1] + card_w/2, card_y + 0.175,
      xs[1] + card_w/2, card_y + 0.115)
# Centre the OSI box within panel 2.
osi_box_w = 0.135
osi_box_x = xs[1] + (card_w - osi_box_w) / 2
rounded_box(ax, osi_box_x, card_y + 0.043, osi_box_w, 0.073,
            WHITE, edge=NAVY, radius=0.012, lw=1.3)
ax.text(xs[1] + card_w/2, card_y + 0.079,
        'Overall Suitability\nIndex (OSI)',
        ha='center', va='center', fontsize=9.0, fontweight='bold', color=NAVY,
        linespacing=1.12)

# Card 3: shortlist and robustness
for i in range(11):
    for j in range(2):
        location_pin(ax, xs[2] + 0.038 + i*0.013,
                     card_y + 0.430 - j*0.056,
                     colour=DARK_GREEN if (i+j) % 3 else '#3D9E68', scale=0.55)
ax.text(xs[2] + card_w/2, card_y + 0.310, '22',
        ha='center', va='center', fontsize=32, fontweight='bold', color=DARK_GREEN)
ax.text(xs[2] + card_w/2, card_y + 0.235,
        'Very High-suitability\nstations',
        ha='center', va='center', fontsize=8.7, fontweight='bold', color=INK,
        linespacing=1.15)

# Centre the robustness box within panel 3.
robust_box_w = 0.171
robust_box_x = xs[2] + (card_w - robust_box_w) / 2
rounded_box(ax, robust_box_x, card_y + 0.070, robust_box_w, 0.105,
            WHITE, edge=DARK_GREEN, radius=0.012, lw=1.2)
ax.text(xs[2] + card_w/2, card_y + 0.122,
        'Rankings remained robust\nacross sensitivity tests',
        ha='center', va='center', fontsize=8.3, color=INK, fontweight='bold',
        linespacing=1.18)
ax.text(xs[2] + card_w/2, card_y + 0.025,
        'Priority set for site-level review',
        ha='center', va='center', fontsize=8.3, color=GREY)

# Card 4: screening outcomes as a compact ring and labels
outcomes = [
    ('Retained', 10, DARK_GREEN),
    ('Conditional', 4, AMBER),
    ('Field check', 1, NAVY),
    ('Excluded', 6, RED),
    ('Ineligible', 1, GREY),
]
total = sum(v for _, v, _ in outcomes)
start = 90
cx, cy = xs[3] + 0.103, card_y + 0.355
for _, value, colour in outcomes:
    extent = 360 * value / total
    ax.add_patch(Wedge((cx, cy), 0.090, start, start + extent,
                       width=0.036, facecolor=colour, edgecolor=WHITE,
                       linewidth=1.0))
    start += extent
ax.text(cx, cy + 0.010, '22', ha='center', va='center', fontsize=22,
        fontweight='bold', color=INK)
ax.text(cx, cy - 0.028, 'screened', ha='center', va='center', fontsize=9.5,
        color=GREY)

for idx, (label, value, colour) in enumerate(outcomes):
    yy = card_y + 0.210 - idx*0.036
    ax.add_patch(Rectangle((xs[3] + 0.032, yy - 0.009), 0.014, 0.018,
                           facecolor=colour, edgecolor=colour))
    ax.text(xs[3] + 0.053, yy, f'{value}  {label}', ha='left', va='center',
            fontsize=9.4, color=INK, fontweight='bold' if idx == 0 else 'normal')

ax.text(xs[3] + card_w/2, card_y + 0.035,
        'Minimum three-bay feasibility recheck',
        ha='center', va='center', fontsize=7.4, color=GREY, fontweight='bold')

# Arrows between cards
# FancyBboxPatch uses 0.008 units of external padding.  Keep the connector
# endpoints farther into the white inter-panel gap so neither the shaft nor
# arrowhead overlaps the coloured cards.
arrow_gap = 0.012
for i in range(3):
    stage_connector(ax, xs[i] + card_w + arrow_gap, card_y + card_h/2,
                    xs[i+1] - arrow_gap, card_y + card_h/2)

# Bottom implementation message
rounded_box(ax, 0.10, 0.045, 0.80, 0.145, PURPLE, edge=INK, radius=0.018, lw=1.5)
ax.text(0.50, 0.142,
        'NETWORK IMPLICATION: 10 retained sites cover 63.4% of the candidate network within 5 km',
        ha='center', va='center', fontsize=8.9, color=INK, fontweight='bold')
ax.text(0.50, 0.092,
        'Field measurement, utility assessment, operator consultation and engineering design remain essential',
        ha='center', va='center', fontsize=7.8, color=GREY, fontweight='bold')

# =====================================================
# 2. Save publication-quality outputs
# =====================================================
fig.savefig(PNG_OUTPUT, dpi=600, bbox_inches='tight',
            pad_inches=0.08, facecolor=WHITE)
fig.savefig(PDF_OUTPUT, bbox_inches='tight',
            pad_inches=0.08, facecolor=WHITE)
plt.close(fig)

print("Graphical abstract generated successfully.")
print(f"PNG saved: {PNG_OUTPUT}")
print(f"PDF saved: {PDF_OUTPUT}")

