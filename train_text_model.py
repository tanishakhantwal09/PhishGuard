"""Train the text/SMS model on two public datasets:
1. UCI SMS Spam Collection (ham / spam)
2. SMS Phishing Dataset, Mishra & Soni, Mendeley Data 2022 (ham / spam / smishing)
"""
import csv
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "text"
LABELS = {"ham": 0, "spam": 1, "smishing": 1}


def load_data():
    # QUOTE_NONE: some UCI messages contain a lone " mark, which would otherwise merge rows
    uci = pd.read_csv(DATA / "SMSSpamCollection", sep="\t", names=["label", "text"],
                      quoting=csv.QUOTE_NONE, encoding="utf-8")
    mendeley = pd.read_csv(DATA / "smishing" / "Dataset_5971.csv", encoding="utf-8")
    mendeley = mendeley.rename(columns={"LABEL": "label", "TEXT": "text"})[["label", "text"]]

    both = pd.concat([uci.assign(source="UCI"), mendeley.assign(source="Mendeley")],
                     ignore_index=True)
    both["y"] = both["label"].str.strip().str.lower().map(LABELS)
    if both["y"].isna().any():
        raise ValueError("Unknown label found in the data")
    both["y"] = both["y"].astype(int)

    # Remove exact copies. The UCI copy is kept, so "Mendeley" means "not exactly in UCI"
    clean = both.drop_duplicates("text").reset_index(drop=True)
    return both, clean


def split(clean):
    return train_test_split(clean, test_size=0.2, stratify=clean["y"], random_state=42)


def print_balance(title, df):
    print(f"\n{title}: {len(df)} messages")
    print(pd.crosstab(df["source"], df["y"], margins=True)
          .rename(columns={0: "ham (0)", 1: "spam+smishing (1)"}))


def print_metrics(title, y_true, y_pred):
    print(f"\n{title} ({len(y_true)} messages)")
    print(f"Accuracy : {accuracy_score(y_true, y_pred):.4f}")
    print(f"Precision: {precision_score(y_true, y_pred, zero_division=0):.4f}")
    print(f"Recall   : {recall_score(y_true, y_pred, zero_division=0):.4f}")
    print(f"F1       : {f1_score(y_true, y_pred, zero_division=0):.4f}")
    print("Confusion matrix (rows = actual, columns = predicted):")
    print(pd.DataFrame(confusion_matrix(y_true, y_pred, labels=[0, 1]),
                       index=["ham", "spam"], columns=["ham", "spam"]))


def main():
    both, clean = load_data()
    print_balance("Before removing duplicates", both)
    print_balance("After removing duplicates", clean)

    # === Split: 80% to learn from, 20% to test on (same spam share in both) ===
    train, test = split(clean)

    # === Train ===
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2), min_df=2, stop_words="english")),
        ("clf", LogisticRegression(class_weight="balanced", max_iter=1000)),
    ])
    pipeline.fit(train["text"], train["y"])

    # === Evaluate ===
    pred = pd.Series(pipeline.predict(test["text"]), index=test.index)
    print_metrics("Combined test set", test["y"], pred)
    for source in ("UCI", "Mendeley"):
        part = test["source"] == source
        print_metrics(f"{source} test part", test["y"][part], pred[part])

    # === Save ===
    joblib.dump(pipeline, ROOT / "text_model.pkl")
    print("\nModel saved as text_model.pkl")


if __name__ == "__main__":
    main()
