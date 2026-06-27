"""
Quality Report Module

Orchestrates all validation checks and produces a consolidated
data quality report with pass/fail status and summary metrics.
"""

import json
import pandas as pd
from datetime import datetime
from typing import Dict, Any, Optional

from data_quality.schema_validator import SchemaValidator
from data_quality.data_validator import DataValidator
from data_quality.anomaly_detector import AnomalyDetector


class QualityReport:
    """Generates a consolidated data quality report."""

    def __init__(self, config: Dict[str, Any]):
        """
        Args:
            config: Full validation config containing schema, rules, and anomaly settings.
                Example:
                {
                    "schema": { "columns": { ... } },
                    "rules": [ ... ],
                    "anomaly": { "method": "zscore", "threshold": 3.0, "columns": ["amount"] }
                }
        """
        self.config = config
        self.report = {}

    def run(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Execute all configured checks against the DataFrame.

        Args:
            df: Input DataFrame to validate.

        Returns:
            Dictionary containing the full quality report.
        """
        self.report = {
            "timestamp": datetime.now().isoformat(),
            "dataset_info": {
                "rows": len(df),
                "columns": len(df.columns),
                "column_names": df.columns.tolist()
            },
            "checks": {}
        }

        # Schema validation
        schema_config = self.config.get("schema")
        if schema_config:
            validator = SchemaValidator(schema_config)
            self.report["checks"]["schema"] = validator.validate(df)

        # Data validation
        rules = self.config.get("rules")
        if rules:
            validator = DataValidator(rules)
            self.report["checks"]["data"] = validator.validate(df)

        # Anomaly detection
        anomaly_config = self.config.get("anomaly")
        if anomaly_config:
            detector = AnomalyDetector(
                method=anomaly_config.get("method", "zscore"),
                threshold=anomaly_config.get("threshold", 3.0)
            )
            columns = anomaly_config.get("columns")
            self.report["checks"]["anomaly"] = detector.detect(df, columns)

        # Overall status
        all_passed = all(
            check.get("passed", True)
            for check in self.report["checks"].values()
        )
        self.report["overall_status"] = "PASSED" if all_passed else "FAILED"

        return self.report

    def summary(self) -> str:
        """Return a human-readable summary of the report."""
        if not self.report:
            return "No report generated yet. Call run() first."

        lines = []
        lines.append("=" * 60)
        lines.append("DATA QUALITY REPORT")
        lines.append("=" * 60)
        lines.append(f"Timestamp: {self.report['timestamp']}")
        lines.append(f"Dataset: {self.report['dataset_info']['rows']} rows x {self.report['dataset_info']['columns']} columns")
        lines.append(f"Overall Status: {self.report['overall_status']}")
        lines.append("-" * 60)

        for check_name, result in self.report.get("checks", {}).items():
            status = "PASS" if result.get("passed") else "FAIL"
            lines.append(f"\n[{status}] {check_name.upper()}")

            if check_name == "schema":
                lines.append(f"  Errors: {result.get('total_errors', 0)}")
                for err in result.get("errors", [])[:5]:
                    lines.append(f"    - {err['message']}")

            elif check_name == "data":
                lines.append(f"  Checks run: {result.get('total_checks', 0)}")
                lines.append(f"  Failed: {result.get('failed_checks', 0)}")
                for detail in result.get("details", []):
                    if not detail.get("passed"):
                        lines.append(f"    - {detail['message']}")

            elif check_name == "anomaly":
                lines.append(f"  Method: {result.get('method')}")
                lines.append(f"  Total anomalies: {result.get('total_anomalies', 0)}")
                for col, detail in result.get("details", {}).items():
                    if detail.get("anomaly_count", 0) > 0:
                        lines.append(f"    - {col}: {detail['anomaly_count']} anomalies detected")

        lines.append("\n" + "=" * 60)
        return "\n".join(lines)

    def to_json(self, filepath: Optional[str] = None) -> str:
        """Export report as JSON. Optionally save to file."""
        report_json = json.dumps(self.report, indent=2, default=str)
        if filepath:
            with open(filepath, "w") as f:
                f.write(report_json)
        return report_json
