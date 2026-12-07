
import pandas as pd
from pathlib import Path

#
FILE_PATH = "/Users/iriiiis/Desktop/data.xlsx"

OUTPUT_DIR = Path("Always_Comments")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


df = pd.read_excel(FILE_PATH)


df.columns = [" ".join(str(c).split()) for c in df.columns]

df = df[
    df["Brand"]
    .astype("string")
    .str.strip()
    .str.lower()
    .eq("always")
].copy()

print("Always 总记录数:", len(df))

comment_cols = [
    "CSAT Survey: CX Rating Comments",
    "CSAT Survey: CX Purchase Intent Comment"
]


for col in comment_cols:
    df[col] = df[col].astype("string").str.strip()


has_comment = pd.Series(False, index=df.index)

for col in comment_cols:
    valid = (
        df[col].notna()
        & df[col].ne("")
        & ~df[col].str.lower().isin(
            ["nan", "none", "null", "n/a"]
        ).fillna(False)
    )
    has_comment = has_comment | valid

df = df[has_comment].copy()

print("有 Comment 的 Always 记录数:", len(df))


df["_channel"] = (
    df["Case Origin"]
    .astype("string")
    .str.strip()
    .str.lower()
)

channels = {
    "Phone": ["phone"],
    "Email": ["email", "e-mail"],
    "Message": ["message", "messaging"]
}


for channel_name, channel_values in channels.items():

    filtered = df[
        df["_channel"].isin(channel_values)
    ].copy()

    filtered = filtered.drop(columns=["_channel"])

    output_path = (
        OUTPUT_DIR / f"Always_{channel_name}_Comments.xlsx"
    )

    filtered.to_excel(
        output_path,
        index=False
    )

    print(
        f"{channel_name}: {len(filtered)} 条记录"
    )

print("\n筛选完成！")
print("文件保存位置:", OUTPUT_DIR.resolve())
