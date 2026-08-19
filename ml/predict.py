"""
predict.py
----------
Loads the trained fraud-detection model and exposes a single function,
predict_fraud(), that the Flask app calls whenever a job seeker submits
a new job advertisement for analysis.
"""

import os
import joblib
import numpy as np
from scipy.sparse import hstack, csr_matrix

from preprocessing import build_full_text

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(HERE, "model.joblib")
VECTORIZER_PATH = os.path.join(HERE, "vectorizer.joblib")

_model = None
_vectorizer = None


def _load():
    global _model, _vectorizer

    if _model is None or _vectorizer is None:
        if not (
            os.path.exists(MODEL_PATH)
            and os.path.exists(VECTORIZER_PATH)
        ):
            raise FileNotFoundError(
                "Model not found. Run `python ml/train_model.py` first."
            )

        _model = joblib.load(MODEL_PATH)
        _vectorizer = joblib.load(VECTORIZER_PATH)

    return _model, _vectorizer


def risk_level_from_score(score: float) -> str:
    if score < 0.30:
        return "Low"
    elif score < 0.55:
        return "Medium"
    else:
        return "High"


def predict_fraud(job: dict) -> dict:
    """
    Predict whether a job advertisement is fraudulent.

    Expected keys:
        title
        company_profile
        description
        requirements
        benefits
        employment_type
        required_experience
        required_education
        industry
        function
        telecommuting
        has_company_logo
        has_questions
    """

    model, vectorizer = _load()

    # Build the same text used during training
    full_text = build_full_text(job)

    text_vec = vectorizer.transform([full_text])

    has_company_profile = int(bool(job.get("company_profile")))
    has_requirements = int(bool(job.get("requirements")))
    has_benefits = int(bool(job.get("benefits")))

    description_length = len(full_text.split())

    structured = np.array([[
        int(job.get("telecommuting", 0)),
        int(job.get("has_company_logo", 0)),
        int(job.get("has_questions", 0)),
        has_company_profile,
        has_requirements,
        has_benefits,
        description_length,
    ]])

    X = hstack([text_vec, csr_matrix(structured)])

    # ------------------------------
    # Machine Learning prediction
    # ------------------------------

    if hasattr(model, "predict_proba"):
        fraud_score = float(model.predict_proba(X)[0][1])
    else:
        fraud_score = float(model.predict(X)[0])

    # ==========================================================
    # Rule-based fraud detection (Hybrid AI)
    # ==========================================================

    text = full_text.lower()

    high_risk_keywords = [

        # Communication outside official channels
        "telegram",
        "whatsapp",
        "signal",
        "wechat",

        # Payment scams
        "crypto",
        "bitcoin",
        "wire transfer",
        "western union",
        "cash app",
        "registration fee",
        "processing fee",
        "deposit required",
        "pay a fee",
        "send money",

        # Classic fake job phrases
        "no experience",
        "no resume",
        "easy money",
        "earn money fast",
        "immediate placement",
        "start today",
        "contact hr directly",
        "click this link"
    ]

    medium_risk_keywords = [
        "work from home",
        "urgent hiring",
        "weekly pay",
    ]

    # High-risk indicators
    for keyword in high_risk_keywords:
        if keyword in text:
            fraud_score += 0.18

    # Medium-risk indicators
    for keyword in medium_risk_keywords:
        if keyword in text:
            fraud_score += 0.08

    # Unrealistically high salary
    salary_keywords = [
        "$50",
        "$60",
        "$70",
        "$80",
        "$100",
        "$500",
        "$1000",
        "1000 usd",
        "500 usd",
        "earn $",
        "salary up to"
    ]

    for keyword in salary_keywords:
        if keyword in text:
            fraud_score += 0.20
            break

    # Missing company profile
    if not job.get("company_profile"):
        fraud_score += 0.05

    # Excessive urgency
    if text.count("!") >= 3:
        fraud_score += 0.10

    if "urgent" in text and "today" in text:
        fraud_score += 0.10

    # Very short descriptions are suspicious
    if description_length < 40:
        fraud_score += 0.08

    # Cap score between 0 and 1
    fraud_score = max(0.0, min(fraud_score, 1.0))

    return {
        "fraud_score": round(fraud_score, 4),
        "risk_level": risk_level_from_score(fraud_score),
        "is_fraudulent": fraud_score >= 0.5,
    }