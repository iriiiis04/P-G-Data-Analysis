
import re
from pathlib import Path
from collections import Counter

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


FILE_PATH = "/Users/iriiiis/Desktop/Book5.xlsx"
OUTPUT = Path("Always_Analysis_Output")
OUTPUT.mkdir(exist_ok=True)


ALREADY_ALWAYS_ONLY = True

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.dpi": 300
})

BLUE = "#285D83"
RED = "#C75B5B"
GREEN = "#4A9679"
GREY = "#A5ADB4"

def save_chart(name):
    plt.tight_layout()
    plt.savefig(
        OUTPUT / name,
        dpi=300,
        bbox_inches="tight"
    )
    plt.close()


df = pd.read_excel(FILE_PATH)


df.columns = [
    " ".join(str(c).split())
    for c in df.columns
]

df["source_excel_row"] = np.arange(len(df)) + 2

if "Brand" in df.columns:
    df = df[
        df["Brand"]
        .astype("string")
        .str.strip()
        .str.casefold()
        .eq("always")
    ].copy()

elif not ALREADY_ALWAYS_ONLY:
    raise ValueError(
        "没有找到 Brand 列。请使用完整数据，"
        "或确认文件全部是 Always 后，"
        "将 ALREADY_ALWAYS_ONLY 改成 True。"
    )

if df.empty:
    raise ValueError("没有找到 Always 品牌的记录。")

print(f"Always total records: {len(df)}")


rating_col = "CSAT Survey: CX Rating"
intent_col = "CSAT Survey: CX Purchase Intent Change Score"
intent_text_col = "CSAT Survey: CX Purchase Intent Change"

if rating_col in df.columns:
    df["rating"] = pd.to_numeric(
        df[rating_col], errors="coerce"
    )
    df.loc[
        ~df["rating"].isin([1, 2, 3, 4, 5]),
        "rating"
    ] = np.nan
else:
    df["rating"] = np.nan
    print("WARNING: CX Rating column not found.")

if intent_col in df.columns:
    intent = pd.to_numeric(
        df[intent_col], errors="coerce"
    )
else:
    intent = pd.Series(np.nan, index=df.index)


if intent_text_col in df.columns:
    def parse_intent(value):
        if pd.isna(value):
            return np.nan

        s = str(value).strip().casefold()

        if "less likely" in s:
            return -1
        if "more likely" in s:
            return 1
        if "no change" in s or "nochange" in s:
            return 0

        return np.nan

    fallback = df[intent_text_col].map(parse_intent)
    intent = intent.fillna(fallback)

df["intent_change"] = intent.where(
    intent.isin([-1, 0, 1])
)

if "Case Origin" in df.columns:
    def normalise_channel(value):
        if pd.isna(value):
            return "Missing"

        s = str(value).strip().casefold()

        if s == "phone":
            return "Phone"
        if s in ("email", "e-mail"):
            return "Email"
        if s in ("message", "messaging"):
            return "Message"

        return "Other"

    df["channel"] = df["Case Origin"].map(
        normalise_channel
    )
else:
    df["channel"] = "Not available"

comment_cols = [
    "CSAT Survey: CX Rating Comments",
    "CSAT Survey: CX Purchase Intent Comment"
]

available_comments = [
    c for c in comment_cols if c in df.columns
]

if not available_comments:
    raise ValueError("没有找到评论字段，请检查 Excel 列名。")

PLACEHOLDERS = {
    "n/a", "na", "none", "null", "nan",
    "no comment", "no comments",
    "nothing", "nothing to add",
    "see above", "same as above",
    "not applicable", "idk"
}

LOW_DETAIL = {
    "ok", "okay", "good", "great", "fine",
    "yes", "no", "nice", "thanks",
    "thank you", "excellent", "bad"
}

def clean_text(value):
    if pd.isna(value):
        return ""
    return " ".join(str(value).split()).strip()

def comment_quality(text):
    t = text.casefold().strip()

    if not t:
        return "Blank"

    if t in PLACEHOLDERS:
        return "Placeholder"

    if not re.search(r"[a-zA-Z\u4e00-\u9fff]", t):
        return "Invalid / numeric"

    if t in LOW_DETAIL:
        return "Low detail"

    return "Informative"

for col in available_comments:
    df[col + "_clean"] = df[col].map(clean_text)

def merge_comments(row):
    texts = []

    for col in available_comments:
        t = row[col + "_clean"]

        if comment_quality(t) == "Informative":
            if t.casefold() not in [
                x.casefold() for x in texts
            ]:
                texts.append(t)

    return " | ".join(texts)

def overall_quality(row):
    statuses = [
        comment_quality(row[col + "_clean"])
        for col in available_comments
    ]

    if "Informative" in statuses:
        return "Informative"
    if "Low detail" in statuses:
        return "Low detail"
    if all(s == "Blank" for s in statuses):
        return "Blank"

    return "Placeholder / invalid"

df["comment_text"] = df.apply(merge_comments, axis=1)
df["comment_quality"] = df.apply(
    overall_quality, axis=1
)
df["has_informative_comment"] = (
    df["comment_quality"] == "Informative"
)


TOPICS = {
    "Support & after-sales": [
        r"\bcustomer service\b",
        r"\bcustomer support\b",
        r"\bsupport team\b",
        r"\bservice representative\b",
        r"\badvisor\b",
        r"\bagent\b",
        r"\bcontacted\b",
        r"\bemailed\b",
        r"\bcalled\b",
        r"\brepl(?:y|ied|ies)\b",
        r"\bresponse\b",
        r"\brespond(?:ed|ing)?\b",
        r"\bcomplain(?:t|ed|ing)\b",
        r"\brefund\b",
        r"\breplacement\b",
        r"\breturn(?:ed|ing)?\b",
        r"\bcoupon\b",
        r"\bvoucher\b",
        r"\bcompensation\b",
        r"\bescalat\w*\b",
        r"\bcallback\b",
        r"\bcall back\b",
        r"\bfollow[\s-]?up\b"
    ],

    "Product performance": [
        r"\bleak\w*\b",
        r"\babsorb\w*\b",
        r"\bcomfort\w*\b",
        r"\buncomfort\w*\b",
        r"\birritat\w*\b",
        r"\brash\b",
        r"\bodou?r\b",
        r"\bthin\b",
        r"\bthick\b",
        r"\bfit\b",
        r"\bquality\b",
        r"\bperformance\b"
    ],

    "Price & value": [
        r"\bprice\b",
        r"\bexpensive\b",
        r"\bcheap\w*\b",
        r"\bvalue\b",
        r"\bworth\b",
        r"\bcost\b"
    ],

    "Packaging & availability": [
        r"\bpackaging\b",
        r"\bpackage\b",
        r"\bpack\b",
        r"\bavailable\b",
        r"\bavailability\b",
        r"\bout of stock\b",
        r"\bstore\b",
        r"\bshelf\b",
        r"\bstock\b"
    ],

    "Usage guidance": [
        r"\bhow to use\b",
        r"\binstructions?\b",
        r"\bguidance\b",
        r"\badvice\b",
        r"\bwhich size\b",
        r"\bhow do i\b",
        r"\bhow should i\b"
    ]
}


SUPPORT_SUBTOPICS = {
    "Irrelevant / generic response": [
        r"\bcopy[\s-]?paste\b",
        r"\bgeneric (reply|response|answer)\b",
        r"\btemplate\b",
        r"\bscripted\b",
        r"\bautomated (reply|response)\b",
        r"\bdid(?:n't| not) (read|understand|answer)\b",
        r"\bnot (address|answer|helpful)\b",
        r"\birrelevant\b"
    ],

    "Delay / follow-up": [
        r"\bno response\b",
        r"\bno reply\b",
        r"\bnever heard back\b",
        r"\bwaiting\b",
        r"\bwaited\b",
        r"\bfollow[\s-]?up\b",
        r"\bcall[\s-]?back\b",
        r"\bslow response\b"
    ],

    "Resolution / escalation": [
        r"\bunresolved\b",
        r"\bnot resolved\b",
        r"\bresolve\w*\b",
        r"\bsolv\w*\b",
        r"\bescalat\w*\b",
        r"\bcomplain\w*\b"
    ],

    "Refund / compensation": [
        r"\brefund\b",
        r"\bcoupon\b",
        r"\bvoucher\b",
        r"\bcompensat\w*\b",
        r"\breplacement\b",
        r"\breimburse\w*\b"
    ],

    "Empathy / communication": [
        r"\brude\b",
        r"\bpolite\b",
        r"\bfriendly\b",
        r"\blisten\w*\b",
        r"\bempat\w*\b",
        r"\bunderstand\w*\b",
        r"\bhelpful\b",
        r"\bdismissive\b"
    ],

    "AI / automation": [
        r"\bchatbot\b",
        r"\bchat bot\b",
        r"\bautomated\b",
        r"\brobotic\b",
        r"\bvirtual assistant\b",
        r"\bai assistant\b"
    ]
}

def match_topics(text, dictionary):
    if not text:
        return []

    matches = []

    for category, patterns in dictionary.items():
        if any(
            re.search(p, text, flags=re.IGNORECASE)
            for p in patterns
        ):
            matches.append(category)

    return matches

df["topic_list"] = df["comment_text"].map(
    lambda x: match_topics(x, TOPICS)
)

df["support_subtopic_list"] = df["comment_text"].map(
    lambda x: match_topics(x, SUPPORT_SUBTOPICS)
)

df["after_sales_candidate"] = df["topic_list"].map(
    lambda x: "Support & after-sales" in x
)

STAGE_PATTERNS = {
    "First-time use": r"\bfirst[\s-]?time\b|\bfirst use\b",
    "Middle age": r"\bmiddle[\s-]?aged?\b",
    "Menopause": r"\bmenopaus\w*\b"
}

def get_stage(text):
    return "; ".join(
        name for name, pattern in STAGE_PATTERNS.items()
        if re.search(pattern, text, re.IGNORECASE)
    )

df["life_stage_cues"] = df["comment_text"].map(get_stage)



POSITIVE = [
    r"\bhelpful\b", r"\bfriendly\b",
    r"\bexcellent\b", r"\bgreat\b",
    r"\bsatisfied\b", r"\bthank\w*\b",
    r"\bquick\b", r"\bresolved\b",
    r"\bappreciat\w*\b"
]

NEGATIVE = [
    r"\bdisappoint\w*\b", r"\bfrustrat\w*\b",
    r"\brude\b", r"\bunhelpful\b",
    r"\bnot helpful\b", r"\bno response\b",
    r"\bno reply\b", r"\bunresolved\b",
    r"\bnever heard back\b",
    r"\bpoor service\b", r"\bnot satisfied\b"
]

def preliminary_sentiment(text):
    if not text:
        return "Uncertain"


    t = re.sub(
        r"\bno more leaks?\b",
        " issue resolved ",
        text,
        flags=re.IGNORECASE
    )
    t = re.sub(
        r"\bnot bad\b",
        " acceptable ",
        t,
        flags=re.IGNORECASE
    )

    p = sum(bool(re.search(x, t, re.I)) for x in POSITIVE)
    n = sum(bool(re.search(x, t, re.I)) for x in NEGATIVE)

    if p > 0 and n == 0:
        return "Positive"
    if n > 0 and p == 0:
        return "Negative"
    if p > 0 and n > 0:
        return "Mixed / review"

    return "Uncertain"

df["sentiment_preliminary"] = df["comment_text"].map(
    preliminary_sentiment
)


paired = df.dropna(
    subset=["rating", "intent_change"]
).copy()

if not paired.empty:
    table = pd.crosstab(
        paired["rating"].astype(int),
        paired["intent_change"].astype(int)
    ).reindex(
        index=[1, 2, 3, 4, 5],
        columns=[-1, 0, 1],
        fill_value=0
    )

    table.to_csv(
        OUTPUT / "01_rating_intent_counts.csv"
    )

    pct = table.div(
        table.sum(axis=1).replace(0, np.nan),
        axis=0
    ).fillna(0) * 100

    fig, ax = plt.subplots(figsize=(9, 5.5))

    bottom = np.zeros(5)

    labels = {
        -1: ("Decreased", RED),
        0: ("Unchanged", GREY),
        1: ("Increased", GREEN)
    }

    for score in [-1, 0, 1]:
        label, color = labels[score]
        values = pct[score].to_numpy()

        ax.bar(
            range(1, 6),
            values,
            bottom=bottom,
            label=label,
            color=color,
            width=0.65
        )
        bottom += values

    for rating in range(1, 6):
        n = int(table.loc[rating].sum())
        ax.text(
            rating, 102, f"n={n}",
            ha="center", fontsize=9
        )

    ax.set_ylim(0, 110)
    ax.set_xticks(range(1, 6))
    ax.set_xlabel("CX Rating (1-5)")
    ax.set_ylabel("Purchase Intent Change (%)")
    ax.set_title(
        "Always | CX Rating vs Purchase Intent Change",
        fontsize=14, fontweight="bold"
    )
    ax.legend(frameon=False, ncol=3)
    save_chart("01_rating_vs_purchase_intent.png")

    if (
        len(paired) >= 3
        and paired["rating"].nunique() > 1
        and paired["intent_change"].nunique() > 1
    ):
        correlation = paired["rating"].corr(
            paired["intent_change"],
            method="spearman"
        )
    else:
        correlation = np.nan

    print("Paired valid observations:", len(paired))
    print("Spearman correlation:", correlation)

else:
    correlation = np.nan
    print("Skipped rating-intent chart: no paired data.")


STOPWORDS = set("""
a an the and or but if it is are was were be been
being i me my we our you your he she they their
to of in for on at with as from by this that
these those have has had do does did not no yes
so very just really would could should can will
about after before when what which who how all
one two more much some any there here because
also get got getting make made them then than
its it's im ive i'm i've dont don't didnt didn't
product products always pg png p g
""".split())

def word_counter(texts):
    result = Counter()

    for text in texts:
        words = re.findall(
            r"[a-zA-Z]+(?:'[a-z]+)?",
            text.casefold()
        )

        for w in words:
            if len(w) >= 3 and w not in STOPWORDS:
                result[w] += 1

    return result

def plot_top_words(counter, filename, title):
    top = counter.most_common(20)

    if not top:
        return

    words = [x[0] for x in top][::-1]
    counts = [x[1] for x in top][::-1]

    fig, ax = plt.subplots(figsize=(9, 7))
    ax.barh(words, counts, color=BLUE)
    ax.set_xlabel("Word frequency")
    ax.set_title(title, fontsize=14, fontweight="bold")

    save_chart(filename)

valid = df[df["has_informative_comment"]].copy()

overall_words = word_counter(valid["comment_text"])

pd.DataFrame(
    overall_words.most_common(),
    columns=["Word", "Frequency"]
).to_csv(
    OUTPUT / "02_all_word_frequency.csv",
    index=False
)

plot_top_words(
    overall_words,
    "02_top_words.png",
    "Always | Most Frequent Comment Words"
)

support_comments = valid[
    valid["after_sales_candidate"]
]

support_words = word_counter(
    support_comments["comment_text"]
)

pd.DataFrame(
    support_words.most_common(),
    columns=["Word", "Frequency"]
).to_csv(
    OUTPUT / "03_support_word_frequency.csv",
    index=False
)

plot_top_words(
    support_words,
    "03_support_top_words.png",
    "Always | Consumer Support Comment Words"
)


quality_counts = df["comment_quality"].value_counts()

quality_table = pd.DataFrame({
    "Count": quality_counts,
    "Percentage": quality_counts / len(df) * 100
})

quality_table.to_csv(
    OUTPUT / "04_comment_quality.csv"
)

fig, ax = plt.subplots(figsize=(9, 5))

quality_table["Percentage"].sort_values().plot(
    kind="barh", ax=ax, color=BLUE
)

ax.set_xlabel("Share of Always records (%)")
ax.set_title(
    "Always | Comment Information Quality",
    fontsize=14, fontweight="bold"
)

save_chart("04_comment_quality.png")


if "Case Origin" in df.columns:
    channel_quality = pd.crosstab(
        df["channel"],
        df["comment_quality"]
    )

    channel_quality.to_csv(
        OUTPUT / "05_channel_comment_quality.csv"
    )

    channel_pct = channel_quality.div(
        channel_quality.sum(axis=1),
        axis=0
    ) * 100

    channel_pct.plot(
        kind="bar",
        stacked=True,
        figsize=(10, 5.5),
        colormap="tab20c"
    )

    plt.ylabel("Share within channel (%)")
    plt.xlabel("Case Origin")
    plt.title(
        "Always | Comment Quality by Support Channel",
        fontsize=14, fontweight="bold"
    )
    plt.legend(
        title="Comment quality",
        bbox_to_anchor=(1.02, 1),
        loc="upper left",
        frameon=False
    )

    save_chart("05_channel_quality.png")


topic_rows = []

for topic in TOPICS:
    subset = valid[
        valid["topic_list"].map(
            lambda x: topic in x
        )
    ]

    row = {
        "Topic": topic,
        "Comment_Count": len(subset),
        "Valid_Rating_N": subset["rating"].notna().sum(),
        "Mean_CX_Rating": subset["rating"].mean(),
        "Low_Rating_Share": (
            subset["rating"].dropna().le(2).mean() * 100
            if subset["rating"].notna().any()
            else np.nan
        )
    }
    topic_rows.append(row)

topic_summary = pd.DataFrame(topic_rows)
topic_summary = topic_summary.sort_values(
    "Comment_Count", ascending=False
)

topic_summary.to_csv(
    OUTPUT / "06_topic_summary.csv",
    index=False
)

fig, ax = plt.subplots(figsize=(10, 5.5))

t = topic_summary.iloc[::-1]

ax.barh(
    t["Topic"],
    t["Comment_Count"],
    color=BLUE
)
ax.set_xlabel("Number of comments mentioning topic")
ax.set_title(
    "Always | Consumer Feedback Topics",
    fontsize=14, fontweight="bold"
)

save_chart("06_comment_topics.png")

if valid["rating"].notna().any():
    heatmap_rows = []

    for topic in TOPICS:
        subset = valid[
            valid["topic_list"].map(
                lambda x: topic in x
            )
        ]

        counts = subset["rating"].value_counts().reindex(
            [1, 2, 3, 4, 5],
            fill_value=0
        )

        total = counts.sum()

        if total > 0:
            heatmap_rows.append(
                counts.to_numpy() / total * 100
            )
        else:
            heatmap_rows.append([np.nan] * 5)

    matrix = np.array(heatmap_rows, dtype=float)

    fig, ax = plt.subplots(figsize=(10, 5.5))
    im = ax.imshow(
        np.ma.masked_invalid(matrix),
        cmap="Blues",
        vmin=0,
        vmax=100,
        aspect="auto"
    )

    ax.set_xticks(range(5))
    ax.set_xticklabels(["1", "2", "3", "4", "5"])
    ax.set_yticks(range(len(TOPICS)))
    ax.set_yticklabels(list(TOPICS.keys()))

    ax.set_xlabel("CX Rating")

    ax.set_title(
        "Always | Comment Topic vs CX Rating (%)",
        fontsize=14, fontweight="bold"
    )

    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            if not np.isnan(matrix[i, j]):
                ax.text(
                    j, i, f"{matrix[i, j]:.1f}%",
                    ha="center",
                    va="center",
                    fontsize=9,
                    color=(
                        "white" if matrix[i, j] >= 55
                        else "black"
                    )
                )

    fig.colorbar(
        im,
        ax=ax,
        label="Share within topic (%)"
    )

    save_chart("07_topic_rating_heatmap.png")


support_counts = {
    name: int(
        valid["support_subtopic_list"].map(
            lambda x: name in x
        ).sum()
    )
    for name in SUPPORT_SUBTOPICS
}

support_summary = pd.DataFrame(
    list(support_counts.items()),
    columns=["Support_Subtopic", "Comment_Count"]
).sort_values(
    "Comment_Count", ascending=False
)

support_summary.to_csv(
    OUTPUT / "08_support_subtopics.csv",
    index=False
)

fig, ax = plt.subplots(figsize=(10, 5.5))

s = support_summary.iloc[::-1]
ax.barh(
    s["Support_Subtopic"],
    s["Comment_Count"],
    color=GREEN
)

ax.set_xlabel("Number of candidate comments")
ax.set_title(
    "Always | Consumer Support Subtopics",
    fontsize=14, fontweight="bold"
)

save_chart("08_support_subtopics.png")



df["topic_tags"] = df["topic_list"].map(
    lambda x: "; ".join(x) if x else "Other"
)

df["support_subtopic_tags"] = (
    df["support_subtopic_list"].map(
        lambda x: "; ".join(x)
    )
)


export_df = df.drop(
    columns=["topic_list", "support_subtopic_list"]
)

export_df.to_excel(
    OUTPUT / "Always_Coded_Data.xlsx",
    index=False
)



review_pool = df[
    df["has_informative_comment"]
    & df["after_sales_candidate"]
].copy()


if not review_pool.empty:
    review_sample = review_pool.sample(
        n=min(150, len(review_pool)),
        random_state=42
    )[
        [
            "source_excel_row",
            "comment_text",
            "topic_tags",
            "support_subtopic_tags",
            "rating",
            "intent_change"
        ]
    ].copy()

    review_sample["manual_after_sales_yes_no"] = ""
    review_sample["manual_correct_topic"] = ""
    review_sample["manual_notes"] = ""

    review_sample.to_excel(
        OUTPUT / "Always_Manual_Review.xlsx",
        index=False
    )


total = len(df)
informative_n = int(df["has_informative_comment"].sum())
after_sales_n = int(
    valid["after_sales_candidate"].sum()
)

lines = [
    "ALWAYS | DATA ANALYSIS SUMMARY",
    "=" * 45,
    f"Total Always records: {total}",
    f"Valid CX ratings: {df['rating'].notna().sum()}",
    f"Valid purchase intent changes: {df['intent_change'].notna().sum()}",
    f"Paired rating & intent records: {len(paired)}",
    f"Spearman correlation: {correlation}",
    "",
    f"Informative comments: {informative_n}",
    f"Informative comment rate: {informative_n / total:.1%}",
    f"Support-related candidate comments: {after_sales_n}",
    (
        "Support candidate share of informative comments: "
        f"{after_sales_n / informative_n:.1%}"
        if informative_n else "No informative comments"
    )
]

summary = "\n".join(lines)

(OUTPUT / "Always_Analysis_Summary.txt").write_text(
    summary,
    encoding="utf-8"
)

print("\n" + summary)
print("\nAnalysis finished.")
print("Results saved to:", OUTPUT.resolve())
