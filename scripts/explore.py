import pandas as pd

df = pd.read_csv("data/AESH.csv")
df["Created"] = pd.to_datetime(df["Created"], format="%d/%m/%Y %H:%M")
df["Resolved"] = pd.to_datetime(df["Resolved"], format="%d/%m/%Y %H:%M")

print("Rows:", len(df))
print("Date range:", df["Created"].min(), "to", df["Resolved"].max())
print()
print(df["Resolution"].value_counts(dropna=False))
print()
print(df["Issue Type"].value_counts())
print()
print("Tasks resolved per year:")
print(df["Resolved"].dt.year.value_counts().sort_index())
