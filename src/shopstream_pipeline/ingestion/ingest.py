from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import CONFIG, logger
from .readers import ingest_crm_json, ingest_erp_fixed_width, ingest_website_csv


STANDARD_SCHEMA = [
    "email",
    "first_name",
    "last_name",
    "phone",
    "region",
    "registration_date",
    "opt_out",
    "source",
]


def align_schema(df: pd.DataFrame, source_name: str) -> pd.DataFrame:
    """Align a source DataFrame to the standard schema."""
    _ = source_name
    for col in STANDARD_SCHEMA:
        if col not in df.columns:
            df[col] = np.nan
    return df[STANDARD_SCHEMA].copy()


def ingest_all_sources() -> pd.DataFrame:
    """Ingest all supported sources and combine into a single DataFrame."""
    logger.info("=" * 60)
    logger.info("STEP 1: Data Ingestion")

    frames = []

    website_df = ingest_website_csv(CONFIG["input_dir"] / "website_customers.csv")
    frames.append(align_schema(website_df, "website"))

    crm_df = ingest_crm_json(CONFIG["input_dir"] / "crm_export.json")
    frames.append(align_schema(crm_df, "crm"))

    erp_df = ingest_erp_fixed_width(CONFIG["input_dir"] / "erp_customers.txt")
    frames.append(align_schema(erp_df, "erp"))

    combined = pd.concat(frames, ignore_index=True)
    logger.info(f"Total records combined: {len(combined)}")
    for source in combined["source"].unique():
        count = int((combined["source"] == source).sum())
        logger.info(f"  {source}: {count} records")

    return combined
