"""
Schema Validator Module

Validates DataFrame structure against a defined schema config:
- Column presence and naming
- Data type checks
- Required (non-nullable) column enforcement
"""

import pandas as pd
from typing import Dict, List, Any


class SchemaValidator:
    """Validates a DataFrame against an expected schema definition."""

    def __init__(self, schema: Dict[str, Any]):
        """
        Args:
            schema: Dictionary defining expected schema.
                Example:
                {
                    "columns": {
                        "id": {"type": "int", "required": True},
                        "name": {"type": "str", "required": True},
                        "amount": {"type": "float", "required": False}
                    }
                }
        """
        self.schema = schema
        self.errors = []

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Run all schema checks and return results."""
        self.errors = []
        self._check_missing_columns(df)
        self._check_extra_columns(df)
        self._check_data_types(df)
        self._check_required_fields(df)

        return {
            "check": "schema_validation",
            "passed": len(self.errors) == 0,
            "total_errors": len(self.errors),
            "errors": self.errors
        }

    def _check_missing_columns(self, df: pd.DataFrame):
        """Check if any expected columns are missing from the DataFrame."""
        expected = set(self.schema.get("columns", {}).keys())
        actual = set(df.columns)
        missing = expected - actual
        for col in missing:
            self.errors.append({
                "type": "missing_column",
                "column": col,
                "message": f"Expected column '{col}' not found in dataset"
            })

    def _check_extra_columns(self, df: pd.DataFrame):
        """Check for unexpected columns not defined in schema."""
        expected = set(self.schema.get("columns", {}).keys())
        actual = set(df.columns)
        extra = actual - expected
        for col in extra:
            self.errors.append({
                "type": "extra_column",
                "column": col,
                "message": f"Unexpected column '{col}' found in dataset"
            })

    def _check_data_types(self, df: pd.DataFrame):
        """Validate that columns match expected data types."""
        type_mapping = {
            "int": ["int64", "int32", "Int64", "Int32"],
            "float": ["float64", "float32", "Float64"],
            "str": ["object", "string", "str"],
            "bool": ["bool", "boolean"],
            "datetime": ["datetime64[ns]"]
        }

        columns = self.schema.get("columns", {})
        for col, config in columns.items():
            if col not in df.columns:
                continue

            expected_type = config.get("type")
            if not expected_type:
                continue

            actual_type = str(df[col].dtype)
            valid_types = type_mapping.get(expected_type, [expected_type])

            if actual_type not in valid_types:
                self.errors.append({
                    "type": "type_mismatch",
                    "column": col,
                    "expected": expected_type,
                    "actual": actual_type,
                    "message": f"Column '{col}' expected type '{expected_type}' but got '{actual_type}'"
                })

    def _check_required_fields(self, df: pd.DataFrame):
        """Check that required columns have no null values."""
        columns = self.schema.get("columns", {})
        for col, config in columns.items():
            if col not in df.columns:
                continue

            if config.get("required", False):
                null_count = df[col].isnull().sum()
                if null_count > 0:
                    self.errors.append({
                        "type": "null_in_required",
                        "column": col,
                        "null_count": int(null_count),
                        "message": f"Required column '{col}' has {null_count} null values"
                    })
