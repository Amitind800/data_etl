import pandas as pd

df = pd.read_csv("input.csv")
print("Before:", len(df))

# Drop rows with any missing value
df_dropna = df.dropna()
print("After dropna:", len(df_dropna))

# Drop exact duplicates
df_nodup = df.drop_duplicates()
print("After drop duplicates:", len(df_nodup))

# Safe type conversion: coerce invalid age to NaN then drop or fill
df["age"] = pd.to_numeric(df["age"], errors="coerce")
df["age"] = df["age"].fillna(0).astype(int)  # replace missing with 0 then int

print(df)
