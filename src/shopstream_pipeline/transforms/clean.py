from __future__ import annotations

import re

import numpy as np
import pandas as pd

from ..config import CONFIG, logger


def standardize_emails(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(r"\s+", "", regex=True)
        .replace({"nan": np.nan, "none": np.nan, "": np.nan})
    )


def validate_emails(series: pd.Series) -> pd.Series:
    """Return boolean Series where True means valid email format."""
    return series.str.match(CONFIG["email_regex"], na=False)


def standardize_phone_numbers(series: pd.Series) -> pd.Series:
    """Normalize phone numbers while preserving '+' prefixes."""

    def clean_phone(phone: object) -> str | float:
        phone_str = str(phone).strip()
        if phone is None or phone_str.lower() in ("", "nan", "none", "<na>", "nat"):
            return np.nan
        has_plus = phone_str.startswith("+")
        digits = re.sub(r"[^\d]", "", phone_str)
        if len(digits) < 7:
            return np.nan
        return f"+{digits}" if has_plus else digits

    return series.apply(clean_phone)


REGION_MAP = {
    "us": "US",
    "usa": "US",
    "united states": "US",
    "north america": "US",
    "na": "US",
    "amer": "US",
    "america": "US",
    "eu": "EU",
    "europe": "EU",
    "emea": "EU",
    "eur": "EU",
    "european union": "EU",
    "apac": "APAC",
    "asia": "APAC",
    "asia pacific": "APAC",
    "ap": "APAC",
    "asia-pacific": "APAC",
}


def standardize_names(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .str.title()
        .replace({"Nan": np.nan, "None": np.nan, "": np.nan})
    )


def standardize_regions(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.lower().map(REGION_MAP)


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Apply all cleaning transformations to unified input."""
    logger.info("STEP 2: Cleaning & Standardization")
    df = df.copy()

    df["email_raw"] = df["email"].copy()
    df["email"] = standardize_emails(df["email"])
    df["email_valid"] = validate_emails(df["email"])

    df["first_name"] = standardize_names(df["first_name"])
    df["last_name"] = standardize_names(df["last_name"])
    df["phone"] = standardize_phone_numbers(df["phone"])
    df["region"] = standardize_regions(df["region"])
    df["registration_date"] = pd.to_datetime(df["registration_date"], errors="coerce")

    invalid_emails = int((~df["email_valid"]).sum())
    null_regions = int(df["region"].isna().sum())
    logger.info(f"  Invalid emails: {invalid_emails}")
    logger.info(f"  Null regions after standardization: {null_regions}")
    logger.info(f"  Records after cleaning: {len(df)}")
    return df


def deduplicate_customers(df: pd.DataFrame) -> pd.DataFrame:
    """Deduplicate customers with source-priority merge strategy."""
    logger.info("STEP 3: Deduplication")
    initial_count = len(df)

    df = df.copy()
    df["source_priority"] = df["source"].map(CONFIG["source_priority"]).fillna(99)
    df = df.sort_values("source_priority")

    def merge_group(group: pd.DataFrame) -> pd.Series:
        best = group.iloc[0].copy()

        for col in ["phone", "region", "first_name", "last_name", "registration_date"]:
            if col in group.columns and pd.isna(best.get(col)):
                non_null = group[col].dropna()
                if len(non_null) > 0:
                    best[col] = non_null.iloc[0]

        if "opt_out" in group.columns:
            best["opt_out"] = group["opt_out"].fillna(0).astype(bool).any()

        best["sources"] = ",".join(group["source"].unique())
        best["source_count"] = len(group["source"].unique())
        return best

    valid_mask = df["email_valid"] == True
    valid_df = df[valid_mask]
    invalid_df = df[~valid_mask]

    merged_rows = [merge_group(group) for _, group in valid_df.groupby("email", sort=False)]
    deduped = pd.DataFrame(merged_rows)

    result = pd.concat([deduped, invalid_df], ignore_index=True)

    removed = initial_count - len(result)
    logger.info(f"  Records before deduplication: {initial_count}")
    logger.info(f"  Duplicate records removed: {removed}")
    logger.info(f"  Records after deduplication: {len(result)}")
    return result
