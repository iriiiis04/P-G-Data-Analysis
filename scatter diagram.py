
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from adjustText import adjust_text
from pathlib import Path


FILE_PATH = "/Users/iriiiis/Desktop/PG_Baby_Care_Data.xlsx"


SHEET_NAME = 0


OUTPUT_DIR = Path("PG_Analysis_Output")
OUTPUT_DIR.mkdir(exist_ok=True)


MIN_SAMPLE_SIZE = 1


MAX_BRANDS = 30


X_PADDING_RATIO = 0.15
Y_PADDING_RATIO = 0.20


NAVY = "#17365D"
BLUE = "#3282B8"
RED = "#D9534F"
GREY = "#9AA6B2"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
})


df = pd.read_excel(
    FILE_PATH,
    sheet_name=SHEET_NAME,
    engine="openpyxl"
)

df.columns = [
    " ".join(str(col).split())
    for col in df.columns
]

BRAND = "Brand"
RATING = "CSAT Survey: CX Rating"
INTENT = "CSAT Survey: CX Purchase Intent Change Score"

required_columns = [BRAND, RATING, INTENT]

for col in required_columns:
    if col not in df.columns:
        raise ValueError(f"Missing column: {col}")

print(f"Total records: {len(df):,}")


df[BRAND] = df[BRAND].astype("string").str.strip()

df["_rating"] = pd.to_numeric(
    df[RATING],
    errors="coerce"
)

df["_intent"] = pd.to_numeric(
    df[INTENT],
    errors="coerce"
)


df.loc[
    ~df["_rating"].between(1, 5),
    "_rating"
] = np.nan


df.loc[
    ~df["_intent"].isin([-1, 0, 1]),
    "_intent"
] = np.nan

df = df.dropna(
    subset=[BRAND, "_rating", "_intent"]
).copy()

df = df[df[BRAND] != ""]

print(f"Valid paired responses: {len(df):,}")


summary = df.groupby(BRAND).agg(
    sample_size=("_intent", "size"),
    avg_rating=("_rating", "mean"),
    decline_rate=(
        "_intent",
        lambda x: (x == -1).mean() * 100
    )
)


summary = summary[
    summary["sample_size"] >= MIN_SAMPLE_SIZE
]


summary = (
    summary
    .sort_values("sample_size", ascending=False)
    .head(MAX_BRANDS)
    .copy()
)

if summary.empty:
    raise ValueError(
        "No brands meet the minimum sample requirement."
    )


selected_df = df[df[BRAND].isin(summary.index)]

overall_rating = selected_df["_rating"].mean()

overall_decline = (
    selected_df["_intent"].eq(-1).mean() * 100
)

print("\nBrand Statistics:")
print(summary.round(2).to_string())


x_min = summary["avg_rating"].min()
x_max = summary["avg_rating"].max()

y_min = summary["decline_rate"].min()
y_max = summary["decline_rate"].max()


x_padding = max(
    (x_max - x_min) * X_PADDING_RATIO,
    0.08
)

y_padding = max(
    (y_max - y_min) * Y_PADDING_RATIO,
    2
)

x_limits = (
    max(1, x_min - x_padding),
    min(5, x_max + x_padding)
)

y_limits = (
    max(0, y_min - y_padding),
    min(100, y_max + y_padding)
)


fig, ax = plt.subplots(figsize=(14, 9))

max_n = summary["sample_size"].max()


bubble_sizes = (
    40
    + 350 * np.sqrt(
        summary["sample_size"] / max_n
    )
)

ax.scatter(
    summary["avg_rating"],
    summary["decline_rate"],
    s=bubble_sizes,
    color=BLUE,
    alpha=0.65,
    edgecolors=NAVY,
    linewidths=0.8,
    zorder=3
)


ax.axvline(
    overall_rating,
    color=GREY,
    linestyle="--",
    linewidth=1.5,
    zorder=1
)

ax.axhline(
    overall_decline,
    color=GREY,
    linestyle="--",
    linewidth=1.5,
    zorder=1
)


texts = []

for brand, row in summary.iterrows():
    text = ax.text(
        row["avg_rating"],
        row["decline_rate"],
        str(brand),
        fontsize=9,
        color=NAVY,
        ha="center",
        va="center"
    )

    texts.append(text)


ax.set_xlim(x_limits)
ax.set_ylim(y_limits)


adjust_text(
    texts,
    ax=ax,
    expand=(1.15, 1.3),
    force_text=(0.5, 0.7),
    force_static=(0.3, 0.5),
    arrowprops=dict(
        arrowstyle="-",
        color=GREY,
        lw=0.8
    )
)


ax.set_title(
    "Brand Satisfaction vs Purchase Intention Risk",
    fontsize=17,
    fontweight="bold",
    color=NAVY,
    pad=20
)

ax.set_xlabel(
    "Average CX Rating (1–5)",
    fontsize=12
)

ax.set_ylabel(
    "Purchase Intention Decline Rate (%)",
    fontsize=12
)

ax.grid(
    alpha=0.15,
    linestyle="-",
    zorder=0
)

ax.set_axisbelow(True)


ax.text(
    0.02,
    0.98,
    f"Overall Average CX Rating: {overall_rating:.2f}\n"
    f"Overall Decline Rate: {overall_decline:.1f}%",
    transform=ax.transAxes,
    fontsize=10,
    va="top",
    color=NAVY,
    bbox=dict(
        boxstyle="round,pad=0.5",
        facecolor="white",
        edgecolor="#D0D5DD",
        alpha=0.95
    )
)


fig.text(
    0.5,
    0.025,
    "Bubble size represents valid paired responses. "
    "Axes zoomed for readability.",
    ha="center",
    fontsize=10,
    color="#667085"
)

plt.tight_layout(rect=[0, 0.05, 1, 1])


output_file = (
    OUTPUT_DIR /
    "01_brand_satisfaction_risk_ZOOMED.png"
)

plt.savefig(
    output_file,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

print("\nChart generated successfully!")
print("Saved to:", output_file.resolve())
