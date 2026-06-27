"""
Anomaly Detector Module

Detects statistical anomalies in numeric columns:
- Z-Score method (values beyond N standard deviations)
- IQR method (values outside interquartile range fences)
- Summary statistics for context
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional


class AnomalyDetector:
    """Detects statistical anomalies in numeric DataFrame columns."""

    def __init__(self, method: str = "zscore", threshold: float = 3.0):
        """
        Args:
            method: Detection method - 'zscore' or 'iqr'
            threshold: For zscore, number of standard deviations (default 3.0).
                       For iqr, multiplier for IQR fence (default 1.5).
        """
        self.method = method
        self.threshold = threshold if method == "zscore" else 1.5

    def detect(self, df: pd.DataFrame, columns: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Run anomaly detection on specified numeric columns.

        Args:
            df: Input DataFrame
            columns: List of columns to check. If None, checks all numeric columns.

        Returns:
            Dictionary with detection results per column.
        """
        if columns is None:
            columns = df.select_dtypes(include=[np.number]).columns.tolist()

        results = {}
        for col in columns:
            if col not in df.columns:
                continue
            if not pd.api.types.is_numeric_dtype(df[col]):
                continue

            if self.method == "zscore":
                results[col] = self._zscore_detect(df, col)
            elif self.method == "iqr":
                results[col] = self._iqr_detect(df, col)

        total_anomalies = sum(r["anomaly_count"] for r in results.values())

        return {
            "check": "anomaly_detection",
            "method": self.method,
            "threshold": self.threshold,
            "columns_checked": len(results),
            "total_anomalies": total_anomalies,
            "passed": total_anomalies == 0,
            "details": results
        }

    def _zscore_detect(self, df: pd.DataFrame, col: str) -> Dict[str, Any]:
        """Detect anomalies using Z-Score method."""
        series = df[col].dropna()
        if len(series) == 0 or series.std() == 0:
            return self._empty_result(col)

        mean = series.mean()
        std = series.std()
        z_scores = ((series - mean) / std).abs()
        anomaly_mask = z_scores > self.threshold
        anomaly_indices = series[anomaly_mask].index.tolist()

        return {
            "column": col,
            "method": "zscore",
            "threshold": self.threshold,
            "mean": round(float(mean), 4),
            "std": round(float(std), 4),
            "anomaly_count": int(anomaly_mask.sum()),
            "anomaly_indices": anomaly_indices[:20],
            "anomaly_values": series[anomaly_mask].tolist()[:20],
            "stats": self._column_stats(series)
        }

    def _iqr_detect(self, df: pd.DataFrame, col: str) -> Dict[str, Any]:
        """Detect anomalies using IQR (Interquartile Range) method."""
        series = df[col].dropna()
        if len(series) == 0:
            return self._empty_result(col)

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        lower_fence = q1 - (self.threshold * iqr)
        upper_fence = q3 + (self.threshold * iqr)

        anomaly_mask = (series < lower_fence) | (series > upper_fence)
        anomaly_indices = series[anomaly_mask].index.tolist()

        return {
            "column": col,
            "method": "iqr",
            "threshold": self.threshold,
            "q1": round(float(q1), 4),
            "q3": round(float(q3), 4),
            "iqr": round(float(iqr), 4),
            "lower_fence": round(float(lower_fence), 4),
            "upper_fence": round(float(upper_fence), 4),
            "anomaly_count": int(anomaly_mask.sum()),
            "anomaly_indices": anomaly_indices[:20],
            "anomaly_values": series[anomaly_mask].tolist()[:20],
            "stats": self._column_stats(series)
        }

    def _column_stats(self, series: pd.Series) -> Dict[str, float]:
        """Generate summary statistics for a numeric column."""
        return {
            "count": int(series.count()),
            "mean": round(float(series.mean()), 4),
            "median": round(float(series.median()), 4),
            "std": round(float(series.std()), 4),
            "min": round(float(series.min()), 4),
            "max": round(float(series.max()), 4)
        }

    def _empty_result(self, col: str) -> Dict[str, Any]:
        """Return empty result for columns with no valid data."""
        return {
            "column": col,
            "method": self.method,
            "anomaly_count": 0,
            "message": "No valid numeric data to analyze"
        }
