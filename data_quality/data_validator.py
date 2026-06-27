"""
Data Validator Module

Validates data values within a DataFrame:
- Duplicate row detection
- Unique constraint enforcement
- Range validation (min/max bounds)
- Allowed values (enum-style checks)
- Regex pattern matching
- Null percentage thresholds
"""

import re
import pandas as pd
from typing import Dict, List, Any, Optional


class DataValidator:
    """Validates data values against configurable rules."""

    def __init__(self, rules: Optional[List[Dict[str, Any]]] = None):
        r"""
        Args:
            rules: List of validation rule dictionaries.
                Example:
                [
                    {"check": "unique", "columns": ["id"]},
                    {"check": "range", "column": "age", "min": 0, "max": 120},
                    {"check": "allowed_values", "column": "status", "values": ["active", "inactive"]},
                    {"check": "pattern", "column": "email", "regex": r"^[\w.]+@[\w.]+\.\w+$"},
                    {"check": "null_threshold", "column": "name", "max_pct": 5.0}
                ]
        """
        self.rules = rules or []
        self.results = []

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Run all validation rules and return results."""
        self.results = []

        self._check_duplicates(df)

        for rule in self.rules:
            check_type = rule.get("check")
            if check_type == "unique":
                self._check_unique(df, rule)
            elif check_type == "range":
                self._check_range(df, rule)
            elif check_type == "allowed_values":
                self._check_allowed_values(df, rule)
            elif check_type == "pattern":
                self._check_pattern(df, rule)
            elif check_type == "null_threshold":
                self._check_null_threshold(df, rule)

        errors = [r for r in self.results if not r["passed"]]

        return {
            "check": "data_validation",
            "passed": len(errors) == 0,
            "total_checks": len(self.results),
            "failed_checks": len(errors),
            "details": self.results
        }

    def _check_duplicates(self, df: pd.DataFrame):
        """Check for fully duplicate rows in the dataset."""
        dup_count = df.duplicated().sum()
        self.results.append({
            "check": "duplicate_rows",
            "passed": dup_count == 0,
            "duplicate_count": int(dup_count),
            "message": f"Found {dup_count} duplicate rows" if dup_count > 0 else "No duplicate rows"
        })

    def _check_unique(self, df: pd.DataFrame, rule: Dict):
        """Check uniqueness constraint on specified columns."""
        columns = rule.get("columns", [])
        cols_in_df = [c for c in columns if c in df.columns]
        if not cols_in_df:
            return

        dup_count = df.duplicated(subset=cols_in_df).sum()
        self.results.append({
            "check": "unique_constraint",
            "columns": cols_in_df,
            "passed": dup_count == 0,
            "duplicate_count": int(dup_count),
            "message": f"Columns {cols_in_df} have {dup_count} duplicate combinations"
            if dup_count > 0 else f"Columns {cols_in_df} are unique"
        })

    def _check_range(self, df: pd.DataFrame, rule: Dict):
        """Validate numeric column values fall within min/max bounds."""
        col = rule.get("column")
        if col not in df.columns:
            return

        min_val = rule.get("min")
        max_val = rule.get("max")
        violations = 0
        series = df[col].dropna()

        if min_val is not None:
            violations += (series < min_val).sum()
        if max_val is not None:
            violations += (series > max_val).sum()

        self.results.append({
            "check": "range_check",
            "column": col,
            "min": min_val,
            "max": max_val,
            "passed": violations == 0,
            "violations": int(violations),
            "message": f"Column '{col}' has {violations} out-of-range values"
            if violations > 0 else f"Column '{col}' values within range [{min_val}, {max_val}]"
        })

    def _check_allowed_values(self, df: pd.DataFrame, rule: Dict):
        """Validate column values against a list of allowed values."""
        col = rule.get("column")
        if col not in df.columns:
            return

        allowed = set(rule.get("values", []))
        actual = set(df[col].dropna().unique())
        invalid = actual - allowed

        self.results.append({
            "check": "allowed_values",
            "column": col,
            "passed": len(invalid) == 0,
            "invalid_values": list(invalid),
            "message": f"Column '{col}' has invalid values: {invalid}"
            if invalid else f"Column '{col}' values are all valid"
        })

    def _check_pattern(self, df: pd.DataFrame, rule: Dict):
        """Validate column values match a regex pattern."""
        col = rule.get("column")
        if col not in df.columns:
            return

        pattern = rule.get("regex", "")
        series = df[col].dropna().astype(str)
        non_matching = series[~series.str.match(pattern, na=False)]

        self.results.append({
            "check": "pattern_match",
            "column": col,
            "pattern": pattern,
            "passed": len(non_matching) == 0,
            "violations": len(non_matching),
            "message": f"Column '{col}' has {len(non_matching)} values not matching pattern"
            if len(non_matching) > 0 else f"Column '{col}' all values match pattern"
        })

    def _check_null_threshold(self, df: pd.DataFrame, rule: Dict):
        """Check that null percentage does not exceed threshold."""
        col = rule.get("column")
        if col not in df.columns:
            return

        max_pct = rule.get("max_pct", 0.0)
        null_pct = (df[col].isnull().sum() / len(df)) * 100

        self.results.append({
            "check": "null_threshold",
            "column": col,
            "max_allowed_pct": max_pct,
            "actual_pct": round(null_pct, 2),
            "passed": null_pct <= max_pct,
            "message": f"Column '{col}' null rate {null_pct:.2f}% exceeds threshold {max_pct}%"
            if null_pct > max_pct else f"Column '{col}' null rate {null_pct:.2f}% within threshold"
        })
