
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from pathlib import Path

FILE_PATH = "/Users/iriiiis/Desktop/iriiiis/ITMB-S2/ITP/Manchester+University+Data+26-27.xlsx"

OUTPUT_FOLDER = Path("PG_Sector_Analysis")
OUTPUT_FOLDER.mkdir(exist_ok=True)

MIN_SAMPLE_SIZE = 10

SECTOR_COL = "Product Sector"
RATING_COL = "CSAT Survey: CX Rating"
PI_COL = "CSAT Survey: CX Purchase Intent Change Score"


RED = "#D9534F"
GREY = "#B8C2CE"
GREEN = "#239B78"

COLORS = [RED, GREY, GREEN]

df = pd.read_excel(FILE_PATH)

df.columns = df.columns.astype(str).str.strip()

required_columns = [
    SECTOR_COL,
    RATING_COL,
    PI_COL
]

missing = [
    col for col in required_columns
    if col not in df.columns
]

if missing:
    print("Missing columns:", missing)
    print("\nAvailable columns:")
    print(df.columns.tolist())
    raise ValueError("Please check your Excel columns.")


df[SECTOR_COL] = (
    df[SECTOR_COL]
    .astype("string")
    .str.strip()
)

df = df.dropna(subset=[SECTOR_COL])

df = df[
    (df[SECTOR_COL] != "")
    &
    (df[SECTOR_COL].str.lower() != "nan")
].copy()

print("=" * 60)
print("ALL PRODUCT SECTORS")
print("=" * 60)

print(df[SECTOR_COL].value_counts())

print("\nNumber of sectors:", df[SECTOR_COL].nunique())
print("Total records:", len(df))


def create_stacked_chart(
    percentages,
    counts,
    title,
    filename,
    labels,
    averages=None
):

    if percentages.empty:
        print(f"No eligible data for {title}")
        return

    n_sectors = len(percentages)

    fig, ax = plt.subplots(
        figsize=(13, max(4.8, n_sectors * 0.8 + 2)),
        dpi=160
    )

    y = np.arange(n_sectors)
    left = np.zeros(n_sectors)


    for i, column in enumerate(percentages.columns):

        values = percentages[column].to_numpy()

        ax.barh(
            y,
            values,
            left=left,
            color=COLORS[i],
            height=0.65,
            edgecolor="white",
            linewidth=0.7
        )


        for j, value in enumerate(values):

            if value >= 5:

                text_color = (
                    "#17365D" if i == 1 else "white"
                )

                ax.text(
                    left[j] + value / 2,
                    y[j],
                    f"{value:.1f}%",
                    ha="center",
                    va="center",
                    fontsize=10,
                    color=text_color,
                    fontweight="bold"
                )

        left += values


    for j, sector in enumerate(percentages.index):

        sample_n = int(counts.loc[sector])

        if averages is not None:
            avg = averages.loc[sector]
            annotation = f"Avg {avg:.2f}/5   n={sample_n}"
        else:
            annotation = f"n={sample_n}"

        ax.text(
            102,
            j,
            annotation,
            ha="left",
            va="center",
            fontsize=10,
            color="#17365D"
        )

    ax.set_yticks(y)
    ax.set_yticklabels(
        percentages.index,
        fontsize=11
    )


    ax.invert_yaxis()

    ax.set_xlim(0, 135)
    ax.set_xticks(np.arange(0, 101, 20))

    ax.set_xlabel(
        "Percentage of Valid Responses (%)",
        fontsize=11
    )

    ax.set_ylabel(
        "Product Sector",
        fontsize=11
    )

    ax.set_title(
        title,
        fontsize=16,
        fontweight="bold",
        pad=22
    )

    ax.grid(
        axis="x",
        color="#DCE3EA",
        alpha=0.45
    )

    ax.set_axisbelow(True)

    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)

    ax.tick_params(axis="y", length=0)


    legend_items = [
        Patch(
            facecolor=COLORS[i],
            label=labels[i]
        )
        for i in range(3)
    ]

    ax.legend(
        handles=legend_items,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.15),
        ncol=3,
        frameon=False,
        fontsize=10
    )

    plt.tight_layout()

    save_path = OUTPUT_FOLDER / filename

    plt.savefig(
        save_path,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    print(f"\nChart saved: {save_path}")

    plt.show()


print("\n" + "=" * 60)
print("CHART 1: CUSTOMER SATISFACTION")
print("=" * 60)

rating_df = df.copy()

rating_df["Rating"] = pd.to_numeric(
    rating_df[RATING_COL],
    errors="coerce"
)


rating_df = rating_df[
    rating_df["Rating"].isin([1, 2, 3, 4, 5])
].copy()



rating_df["Satisfaction"] = pd.cut(
    rating_df["Rating"],
    bins=[0, 2, 3, 5],
    labels=[
        "Dissatisfied",
        "Neutral",
        "Satisfied"
    ]
)

rating_counts = pd.crosstab(
    rating_df[SECTOR_COL],
    rating_df["Satisfaction"]
).reindex(
    columns=[
        "Dissatisfied",
        "Neutral",
        "Satisfied"
    ],
    fill_value=0
)


rating_counts = rating_counts.loc[
    rating_counts.sum(axis=1) >= MIN_SAMPLE_SIZE
]

if not rating_counts.empty:

    rating_n = rating_counts.sum(axis=1)

    rating_pct = (
        rating_counts.div(rating_n, axis=0) * 100
    )

    # Sort by dissatisfied percentage
    rating_pct = rating_pct.sort_values(
        by="Dissatisfied",
        ascending=False
    )

    rating_n = rating_n.reindex(rating_pct.index)


    rating_avg = (
        rating_df.groupby(SECTOR_COL)["Rating"]
        .mean()
        .reindex(rating_pct.index)
    )

    create_stacked_chart(
        percentages=rating_pct,
        counts=rating_n,
        title="Customer Satisfaction by Product Sector",
        filename="01_Customer_Satisfaction_by_Sector.png",
        labels=[
            "Dissatisfied (1-2)",
            "Neutral (3)",
            "Satisfied (4-5)"
        ],
        averages=rating_avg
    )


    rating_results = rating_pct.copy()

    rating_results["Average CX Rating"] = rating_avg
    rating_results["Valid Responses"] = rating_n

    rating_results.to_csv(
        OUTPUT_FOLDER / "01_Customer_Satisfaction.csv",
        encoding="utf-8-sig"
    )

    print("\nCustomer Satisfaction Results:")
    print(rating_results.round(2).to_string())

else:
    print("No sectors have at least 10 valid ratings.")


print("\n" + "=" * 60)
print("CHART 2: PURCHASE INTENTION CHANGE")
print("=" * 60)

pi_df = df.copy()

pi_df["PI Score"] = pd.to_numeric(
    pi_df[PI_COL],
    errors="coerce"
)


pi_df = pi_df[
    pi_df["PI Score"].isin([-1, 0, 1])
].copy()

pi_counts = pd.crosstab(
    pi_df[SECTOR_COL],
    pi_df["PI Score"]
).reindex(
    columns=[-1, 0, 1],
    fill_value=0
)


pi_counts = pi_counts.loc[
    pi_counts.sum(axis=1) >= MIN_SAMPLE_SIZE
]

if not pi_counts.empty:

    pi_n = pi_counts.sum(axis=1)

    pi_pct = (
        pi_counts.div(pi_n, axis=0) * 100
    )

    pi_pct.columns = [
        "Decreased",
        "Unchanged",
        "Increased"
    ]

    # Sort by purchase intention decline
    pi_pct = pi_pct.sort_values(
        by="Decreased",
        ascending=False
    )

    pi_n = pi_n.reindex(pi_pct.index)

    create_stacked_chart(
        percentages=pi_pct,
        counts=pi_n,
        title="Purchase Intention Change by Product Sector",
        filename="02_Purchase_Intention_by_Sector.png",
        labels=[
            "Decreased",
            "Unchanged",
            "Increased"
        ]
    )

    # Export exact results
    pi_results = pi_pct.copy()

    pi_results["Valid Responses"] = pi_n

    pi_results.to_csv(
        OUTPUT_FOLDER / "02_Purchase_Intention.csv",
        encoding="utf-8-sig"
    )

    print("\nPurchase Intention Results:")
    print(pi_results.round(2).to_string())

else:
    print("No sectors have at least 10 valid PI responses.")


print("\n" + "=" * 60)
print("ANALYSIS COMPLETE")
print("=" * 60)

print("Output folder:", OUTPUT_FOLDER.resolve())
print("Minimum valid responses per sector:", MIN_SAMPLE_SIZE)

print("\nGenerated files may include:")
print("1. 01_Customer_Satisfaction_by_Sector.png")
print("2. 02_Purchase_Intention_by_Sector.png")
print("3. 01_Customer_Satisfaction.csv")
print("4. 02_Purchase_Intention.csv")
