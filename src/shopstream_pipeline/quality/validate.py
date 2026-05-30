from __future__ import annotations

from datetime import datetime

import pandas as pd

from ..config import CONFIG, logger


class DataQualityValidator:
    """Run configurable quality checks and emit pass/fail report."""

    def __init__(self, df: pd.DataFrame, threshold: float = 0.95):
        self.df = df
        self.threshold = threshold
        self.results: list[dict[str, object]] = []
        self.n = len(df)

    def _record(self, check: str, description: str, failed: int, total: int) -> dict[str, object]:
        pass_rate = 1 - (failed / total) if total > 0 else 1.0
        result = {
            "check": check,
            "description": description,
            "total": total,
            "passed": total - failed,
            "failed": failed,
            "pass_rate": round(pass_rate, 4),
            "status": "PASS" if pass_rate >= self.threshold else "FAIL",
        }
        self.results.append(result)
        return result

    def check_not_null(self, column: str, description: str) -> dict[str, object]:
        failed = int(self.df[column].isna().sum())
        return self._record(f"NOT NULL: {column}", description, failed, self.n)

    def check_unique(self, column: str, description: str) -> dict[str, object]:
        non_null = self.df[column].dropna()
        failed = int(non_null.duplicated().sum())
        return self._record(f"UNIQUE: {column}", description, failed, len(non_null))

    def check_regex(self, column: str, pattern: str, description: str) -> dict[str, object]:
        non_null = self.df[column].dropna()
        failed = int((~non_null.str.match(pattern, na=False)).sum())
        return self._record(f"REGEX: {column}", description, failed, len(non_null))

    def check_values_in_set(self, column: str, valid_values: list[str], description: str) -> dict[str, object]:
        non_null = self.df[column].dropna()
        failed = int((~non_null.isin(valid_values)).sum())
        return self._record(f"VALUES IN SET: {column}", description, failed, len(non_null))

    def check_date_range(
        self,
        column: str,
        min_date: str,
        max_date: str,
        description: str,
    ) -> dict[str, object]:
        non_null = self.df[column].dropna()
        in_range = non_null.between(pd.Timestamp(min_date), pd.Timestamp(max_date))
        failed = int((~in_range).sum())
        return self._record(f"DATE RANGE: {column}", description, failed, len(non_null))

    def generate_report(self) -> pd.DataFrame:
        report = pd.DataFrame(self.results)
        logger.info("=" * 60)
        logger.info("DATA QUALITY REPORT")
        logger.info("=" * 60)
        for item in self.results:
            icon = "PASS" if item["status"] == "PASS" else "FAIL"
            logger.info(
                f"  [{icon}] {item['check']}: {item['pass_rate']:.1%} "
                f"({item['failed']} failed of {item['total']})"
            )
        overall = bool((report["status"] == "PASS").all()) if not report.empty else True
        logger.info("=" * 60)
        logger.info(f"  OVERALL: {'ALL CHECKS PASSED' if overall else 'SOME CHECKS FAILED'}")
        logger.info("=" * 60)
        return report


def run_quality_checks(df: pd.DataFrame) -> pd.DataFrame:
    validator = DataQualityValidator(df, threshold=CONFIG["quality_threshold"])
    validator.check_not_null("email", "Every customer must have an email address")
    validator.check_not_null("first_name", "Every customer must have a first name")
    validator.check_not_null("region", "Every customer must be assigned to a region for campaign segmentation")
    validator.check_unique("email", "Emails must be unique after deduplication")
    validator.check_regex("email", CONFIG["email_regex"], "Emails must be in valid format")
    validator.check_values_in_set("region", CONFIG["valid_regions"], "Region must be US, EU, or APAC")
    validator.check_date_range(
        "registration_date",
        "2010-01-01",
        datetime.now().strftime("%Y-%m-%d"),
        "Registration dates must be between 2010 and today",
    )
    return validator.generate_report()
