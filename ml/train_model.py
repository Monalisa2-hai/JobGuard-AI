"""
train_model.py
---------------
Trains the fraud-detection classifier for the AI-Powered Fake Job
Detection Platform (Chapter Three, 3.3.4 Implementation).

USAGE
-----
    python train_model.py

By default this looks for the REAL dataset at:
    data/fake_job_postings.csv

Get the real dataset (EMSCAD - Employment Scam Aegean Dataset) from
either of these legitimate public sources and save it at that path:

    1. Kaggle:      https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction
    2. HuggingFace:  https://huggingface.co/datasets/victor/real-or-fake-fake-jobposting-prediction

If that file is not found, this script automatically falls back to
data/sample_seed.csv (a small real-row sample + a few illustrative
fraud examples) purely so you can test that the whole pipeline runs
end-to-end. Do NOT use the fallback sample to report real accuracy
numbers in Chapter Five -- swap in the full real dataset first.

OUTPUT
------
    ml/model.joblib        - trained classifier
    ml/vectorizer.joblib    - fitted TF-IDF vectorizer
    ml/metrics.json         - accuracy / precision / recall / F1 / confusion matrix
"""

import os
import json
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, confusion_matrix, classification_report
)
from scipy.sparse import hstack, csr_matrix

from preprocessing import add_derived_features

HERE = os.path.dirname(os.path.abspath(__file__))
REAL_DATA_PATH = os.path.join(HERE, "..", "data", "fake_job_postings.csv")
SAMPLE_DATA_PATH = os.path.join(HERE, "..", "data", "sample_seed.csv")

MODEL_PATH = os.path.join(HERE, "model.joblib")
VECTORIZER_PATH = os.path.join(HERE, "vectorizer.joblib")
METRICS_PATH = os.path.join(HERE, "metrics.json")

MODEL_VERSION = "v1.0-random_forest"


def load_dataset():
    if os.path.exists(REAL_DATA_PATH):
        print(f"Loading REAL dataset from {REAL_DATA_PATH}")
        df = pd.read_csv(REAL_DATA_PATH)
        using_sample = False
    else:
        print("!! Real dataset not found at data/fake_job_postings.csv")
        print("!! Falling back to data/sample_seed.csv for a pipeline smoke-test only.")
        print("!! Download the real EMSCAD dataset before training for your final report.")
        df = pd.read_csv(SAMPLE_DATA_PATH)
        using_sample = True

    if "fraudulent" not in df.columns:
        raise ValueError("Dataset must contain a 'fraudulent' label column (0/1).")

    return df, using_sample


def main():
    df, using_sample = load_dataset()
    df = df.dropna(subset=["fraudulent"])
    df["fraudulent"] = df["fraudulent"].astype(int)

    df = add_derived_features(df)

    X_text = df["full_text"]
    y = df["fraudulent"]

    structured_cols = [
        "telecommuting", "has_company_logo", "has_questions",
        "has_company_profile", "has_requirements", "has_benefits",
        "description_length",
    ]
    X_structured = df[structured_cols].values

    # Guard against a tiny sample dataset having only one class for stratify
    stratify = y if y.nunique() > 1 and y.value_counts().min() >= 2 else None

    (X_text_train, X_text_test,
     X_struct_train, X_struct_test,
     y_train, y_test) = train_test_split(
        X_text, X_structured, y,
        test_size=0.2, random_state=42, stratify=stratify
    )

    vectorizer = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),
        stop_words="english",
        min_df=1 if using_sample else 3,
    )
    X_text_train_vec = vectorizer.fit_transform(X_text_train)
    X_text_test_vec = vectorizer.transform(X_text_test)

    X_train = hstack([X_text_train_vec, csr_matrix(X_struct_train)])
    X_test = hstack([X_text_test_vec, csr_matrix(X_struct_test)])

    if using_sample:
        # Small sample -> simpler, less overfit-prone model
        model = LogisticRegression(max_iter=1000, class_weight="balanced")
    else:
        model = RandomForestClassifier(
    n_estimators=300,
    max_depth=None,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1,
    oob_score=True
)
        

    model.fit(X_train, y_train)
    if not using_sample:
     print(f"Out-of-Bag Score: {model.oob_score_:.4f}")
    y_pred = model.predict(X_test)

    metrics = {
        "using_sample_fallback": using_sample,
        "model_version": MODEL_VERSION,
        "n_train": int(X_train.shape[0]),
        "n_test": int(X_test.shape[0]),
        "accuracy": accuracy_score(y_test, y_pred),
        "precision": precision_score(y_test, y_pred, zero_division=0),
        "recall": recall_score(y_test, y_pred, zero_division=0),
        "f1_score": f1_score(y_test, y_pred, zero_division=0),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
    }

    print("\n=== Evaluation ===")
    print(json.dumps(metrics, indent=2))
    print("\n" + classification_report(y_test, y_pred, zero_division=0))

    joblib.dump(model, MODEL_PATH)
    joblib.dump(vectorizer, VECTORIZER_PATH)
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)

    print(f"\nSaved model -> {MODEL_PATH}")
    print(f"Saved vectorizer -> {VECTORIZER_PATH}")
    print(f"Saved metrics -> {METRICS_PATH}")


if __name__ == "__main__":
    main()
