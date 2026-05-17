import pandas as pd
import mysql.connector

# -----------------------------
# STEP 1: LOAD DATA
# -----------------------------
df = pd.read_csv("Responses.csv")
df.columns = df.columns.str.strip()

print("Initial shape:", df.shape)

# -----------------------------
# STEP 2: DROP UNUSED COLUMNS
# -----------------------------
drop_cols = ["Timestamp", "Your NAME"]
df = df.drop(columns=[col for col in drop_cols if col in df.columns])

# -----------------------------
# STEP 3: IDENTIFY QUESTION COLUMNS PROPERLY
# -----------------------------

# Keep only numeric columns (these are your answers)
question_cols = []

for col in df.columns:
    if col not in ["Age group", "Occupation", "When I feel stressed, I prefer to:"]:
        # try converting first row to numeric
        try:
            float(df[col].iloc[0])
            question_cols.append(col)
        except:
            continue

# Sort columns to keep order stable
question_cols = sorted(question_cols)

# Rename them to q1–q30
rename_map = {col: f"q{i+1}" for i, col in enumerate(question_cols)}

df = df.rename(columns=rename_map)

# Rename meta columns
df = df.rename(columns={
    "Age group": "age_group",
    "Occupation": "occupation"
})
# -----------------------------
# STEP 4: REMOVE DUPLICATES
# -----------------------------
df = df.loc[:, ~df.columns.duplicated()]

# -----------------------------
# STEP 5: VALIDATION
# -----------------------------
required_columns = ["age_group", "occupation"]
missing_columns = [col for col in required_columns if col not in df.columns]

if missing_columns:
    raise KeyError(f"Missing required columns: {missing_columns}")

q_cols = [col for col in df.columns if col.startswith("q")]

if len(q_cols) < 30:
    raise ValueError(f"Expected 30 questions, found {len(q_cols)}")

# Convert to numeric
df[q_cols] = df[q_cols].apply(pd.to_numeric, errors="coerce")

# Drop rows with missing values
before = df.shape[0]
df = df.dropna(subset=q_cols)
after = df.shape[0]

print(f"Removed {before - after} rows due to missing values")

# Ensure values are between 1–5
for col in q_cols:
    df = df[(df[col] >= 1) & (df[col] <= 5)]

print("After validation shape:", df.shape)

# Clean text fields
df["age_group"] = df["age_group"].str.strip()
df["occupation"] = df["occupation"].str.strip()

# -----------------------------
# STEP 6: FEATURE ENGINEERING
# -----------------------------
df["negative_score"] = df[q_cols[0:10]].mean(axis=1)
df["neutral_score"] = df[q_cols[10:20]].mean(axis=1)
df["positive_score"] = df[q_cols[20:30]].mean(axis=1)

# -----------------------------
# STEP 7: LABEL GENERATION
# -----------------------------
def get_label(row):
    if row["negative_score"] > row["neutral_score"] and row["negative_score"] > row["positive_score"]:
        return "Negative"
    elif row["positive_score"] > row["neutral_score"] and row["positive_score"] > row["negative_score"]:
        return "Positive"
    else:
        return "Neutral"

df["dominant_label"] = df.apply(get_label, axis=1)

# -----------------------------
# STEP 8: FINAL DATASET
# -----------------------------
final_df = df[
    ["age_group", "occupation", "negative_score", "neutral_score", "positive_score", "dominant_label"]
]

print("Final dataset preview:")
print(final_df.head())

# -----------------------------
# STEP 9: DATABASE CONNECTION
# -----------------------------
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="mannu",
    database="emotion_app"
)

cursor = conn.cursor()

# -----------------------------
# STEP 10: BULK INSERT (FAST)
# -----------------------------
data_to_insert = list(final_df.itertuples(index=False, name=None))

cursor.executemany("""
    INSERT INTO users (age_group, occupation, negative_score, neutral_score, positive_score, dominant_label)
    VALUES (%s, %s, %s, %s, %s, %s)
""", data_to_insert)

conn.commit()

print(f"{cursor.rowcount} rows inserted successfully 🚀")

cursor.close()
conn.close()