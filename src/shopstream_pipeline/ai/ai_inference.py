from __future__ import annotations

import json

import anthropic
import pandas as pd

from ..config import CONFIG, logger


def infer_region_with_llm(df: pd.DataFrame) -> pd.DataFrame:
    """Infer missing region values using Claude and keep original regions untouched."""
    client = anthropic.Anthropic()
    null_region_mask = df["region"].isna()
    null_count = int(null_region_mask.sum())

    if null_count == 0:
        logger.info("No null regions to infer.")
        df = df.copy()
        df["region_inferred"] = False
        return df

    logger.info(f"Inferring region for {null_count} records using LLM...")
    df = df.copy()
    df["region_inferred"] = False

    null_records = df[null_region_mask].copy()
    batch_size = 10
    inferred_regions: dict[int, str] = {}

    for offset in range(0, len(null_records), batch_size):
        batch = null_records.iloc[offset : offset + batch_size]
        records_text = "\n".join(
            [
                f"  - Index {index}: email={row.get('email', 'unknown')}, "
                f"name={row.get('first_name', '')} {row.get('last_name', '')}"
                for index, row in batch.iterrows()
            ]
        )

        prompt = f"""You are a data engineer. Based on the following customer records,
infer the most likely geographic region for each. The only valid regions are:
- US (United States and Canada)
- EU (Europe, Middle East, Africa)
- APAC (Asia Pacific, Australia, New Zealand)

Use email domains, name patterns, and any other available signals.
If you truly cannot infer, respond with UNKNOWN.

Records:
{records_text}

Respond ONLY in JSON format like:
{{"results": [{{"index": <index>, "region": "<US|EU|APAC|UNKNOWN>", "confidence": "<high|medium|low>", "reason": "<brief reason>"}}]}}"""

        try:
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}],
            )
            result = json.loads(response.content[0].text)
            for item in result["results"]:
                index = item["index"]
                region = item["region"]
                if region in CONFIG["valid_regions"]:
                    inferred_regions[index] = region
                    logger.info(
                        f"  Inferred region for index {index}: {region} "
                        f"(confidence: {item['confidence']}, reason: {item['reason']})"
                    )
        except Exception as exc:
            logger.warning(f"  LLM inference failed for batch {offset}-{offset + batch_size}: {exc}")

    for index, region in inferred_regions.items():
        df.at[index, "region"] = region
        df.at[index, "region_inferred"] = True

    inferred_count = int(df["region_inferred"].sum())
    still_null = int(df["region"].isna().sum())
    logger.info(f"  Regions inferred by LLM: {inferred_count}")
    logger.info(f"  Regions still null (UNKNOWN or inference failed): {still_null}")
    return df
