from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from ..config import logger


def ingest_website_csv(filepath: Path) -> pd.DataFrame:
    """Ingest website registration CSV export."""
    logger.info(f"Ingesting website CSV: {filepath}")

    df = pd.read_csv(
        filepath,
        encoding="iso-8859-1",
        dtype={"Phone": str},
        parse_dates=["Registration Date"],
        na_values=["", "N/A", "null", "NULL", "none", "NaN"],
    )

    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(r"[^\\w]", "_", regex=True)
        .str.replace(r"_+", "_", regex=True)
        .str.strip("_")
    )

    df = df.rename(
        columns={
            "customeremail": "email",
            "registration_date": "registration_date",
            "optout": "opt_out",
        }
    )

    test_mask = df["email"].str.contains(r"@test\\.shopstream\\.com$", na=False, case=False)
    removed = int(test_mask.sum())
    df = df[~test_mask].copy()
    logger.info(f"  Removed {removed} test accounts")

    df["source"] = "website"
    logger.info(f"  Ingested {len(df)} records from website CSV")
    return df


def ingest_crm_json(filepath: Path) -> pd.DataFrame:
    """Ingest customer data from CRM JSON export."""
    logger.info(f"Ingesting CRM JSON: {filepath}")

    raw = json.loads(filepath.read_text())
    df = pd.json_normalize(raw["customers"], sep="_")

    df = df.rename(
        columns={
            "profile_first_name": "first_name",
            "profile_last_name": "last_name",
            "registration_date": "registration_date",
        }
    )

    df["registration_date"] = pd.to_datetime(df["registration_date"], errors="coerce")
    df["source"] = "crm"

    logger.info(f"  Ingested {len(df)} records from CRM JSON")
    return df


def ingest_crm_api(api_url: str, api_key: str) -> pd.DataFrame:
    """Ingest customer data from CRM REST API with pagination."""
    logger.info("Ingesting CRM API (paginated)...")
    all_records: list[dict[str, object]] = []
    page = 1

    while True:
        response = requests.get(
            api_url,
            headers={"Authorization": f"Bearer {api_key}"},
            params={"page": page, "per_page": 500},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()

        if not data.get("customers"):
            break

        all_records.extend(data["customers"])
        logger.info(f"  Fetched page {page} ({len(data['customers'])} records)")
        page += 1

        if page > data.get("total_pages", 1):
            break

    df = pd.json_normalize(all_records, sep="_")
    df["source"] = "crm"
    logger.info(f"  Ingested {len(df)} records from CRM API")
    return df


def ingest_erp_fixed_width(filepath: Path) -> pd.DataFrame:
    """Ingest legacy ERP fixed-width text export."""
    logger.info(f"Ingesting ERP fixed-width: {filepath}")

    colspecs = [
        (0, 10),
        (10, 60),
        (60, 120),
        (120, 140),
        (140, 145),
        (145, 155),
        (155, 160),
    ]
    col_names = [
        "customer_id",
        "full_name",
        "email",
        "phone",
        "region_code",
        "registration_date",
        "status",
    ]

    df = pd.read_fwf(
        filepath,
        colspecs=colspecs,
        names=col_names,
        dtype=str,
        encoding="utf-8",
    )

    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

    name_split = df["full_name"].str.split(n=1, expand=True)
    df["first_name"] = name_split[0] if 0 in name_split.columns else np.nan
    df["last_name"] = name_split[1] if 1 in name_split.columns else np.nan

    df["registration_date"] = pd.to_datetime(df["registration_date"], errors="coerce")
    df["region"] = df["region_code"]
    df["source"] = "erp"

    logger.info(f"  Ingested {len(df)} records from ERP")
    return df
