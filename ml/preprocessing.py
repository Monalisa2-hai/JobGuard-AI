"""
preprocessing.py
----------------
Text cleaning and feature preparation for the AI-Powered Fake Job
Detection Platform.

Matches the methodology described in Chapter Three (3.7 Tools for
Application Development): Python + Scikit-learn, TF-IDF style text
vectorization for the fraud-detection classifier.
"""

import re
import string

TEXT_COLUMNS = [
    "title",
    "company_profile",
    "description",
    "requirements",
    "benefits",
    "employment_type",
    "required_experience",
    "required_education",
    "industry",
    "function",]


def clean_text(text: str) -> str:
    """Lowercase, strip URLs/emails/phone placeholders and punctuation noise."""
    if text is None:
        return ""
    text = str(text)
    text = text.lower()
    # EMSCAD dataset masks URLs/emails/phones as #URL_xxx#, #EMAIL_xxx#, #PHONE_xxx#
    text = re.sub(r"#url_[a-z0-9]+#", " ", text)
    text = re.sub(r"#email_[a-z0-9]+#", " ", text)
    text = re.sub(r"#phone_[a-z0-9]+#", " ", text)
    text = re.sub(r"http\S+|www\.\S+", " ", text)
    text = re.sub(r"\S+@\S+", " ", text)
    text = text.translate(str.maketrans(string.punctuation, " " * len(string.punctuation)))
    text = re.sub(r"\d+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def build_full_text(row: dict) -> str:
    """
    Concatenate all relevant free-text fields of a job advertisement
    into a single string for vectorization, mirroring the 'full_text'
    approach used in the literature review (Dutta & Bandyopadhyay, 2020).
    """
    parts = []
    for col in TEXT_COLUMNS:
        value = row.get(col, "")
        if value:
            parts.append(str(value))
    return clean_text(" ".join(parts))


def add_derived_features(df):
    """
    Add lightweight structural features that the EMSCAD literature
    identifies as informative fraud signals:
      - has_company_profile / has_requirements / has_benefits (missingness)
      - description_length
      - telecommuting, has_company_logo, has_questions (already binary in EMSCAD)
    """
    df = df.copy()
    df["full_text"] = df.apply(lambda r: build_full_text(r), axis=1)
    df["has_company_profile"] = df.get("company_profile", "").fillna("").astype(str).str.len().gt(0).astype(int)
    df["has_requirements"] = df.get("requirements", "").fillna("").astype(str).str.len().gt(0).astype(int)
    df["has_benefits"] = df.get("benefits", "").fillna("").astype(str).str.len().gt(0).astype(int)
    df["description_length"] = df["full_text"].str.split().apply(len)

    for col in ["telecommuting", "has_company_logo", "has_questions"]:
        if col not in df.columns:
            df[col] = 0
        df[col] = df[col].fillna(0).astype(int)

    return df
