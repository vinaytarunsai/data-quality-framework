"""Unit tests for the data quality framework."""

import pytest
import pandas as pd
from data_quality import SchemaValidator, DataValidator, AnomalyDetector, QualityReport


# ---- Test Data ----

@pytest.fixture
def clean_df():
    return pd.DataFrame({
        "id": [1, 2, 3],
        "name": ["Alice", "Bob", "Charlie"],
        "age": [25, 30, 35],
        "salary": [70000.0, 80000.0, 90000.0]
    })


@pytest.fixture
def dirty_df():
    return pd.DataFrame({
        "id": [1, 2, 2, 4],
        "name": ["Alice", None, "Charlie", "Diana"],
        "age": [25, -5, 35, 200],
        "salary": [70000.0, 80000.0, 500000.0, 90000.0]
    })


# ---- Schema Validator Tests ----

class TestSchemaValidator:

    def test_valid_schema(self, clean_df):
        schema = {
            "columns": {
                "id": {"type": "int", "required": True},
                "name": {"type": "str", "required": True},
                "age": {"type": "int", "required": True},
                "salary": {"type": "float", "required": True}
            }
        }
        result = SchemaValidator(schema).validate(clean_df)
        assert result["passed"] == True
        assert result["total_errors"] == 0

    def test_missing_column(self, clean_df):
        schema = {
            "columns": {
                "id": {"type": "int", "required": True},
                "email": {"type": "str", "required": True}
            }
        }
        result = SchemaValidator(schema).validate(clean_df)
        assert result["passed"] == False
        errors = [e for e in result["errors"] if e["type"] == "missing_column"]
        assert len(errors) == 1
        assert errors[0]["column"] == "email"

    def test_null_in_required(self, dirty_df):
        schema = {
            "columns": {
                "id": {"type": "int", "required": True},
                "name": {"type": "str", "required": True},
                "age": {"type": "int", "required": True},
                "salary": {"type": "float", "required": True}
            }
        }
        result = SchemaValidator(schema).validate(dirty_df)
        assert result["passed"] == False
        null_errors = [e for e in result["errors"] if e["type"] == "null_in_required"]
        assert any(e["column"] == "name" for e in null_errors)


# ---- Data Validator Tests ----

class TestDataValidator:

    def test_no_duplicates(self, clean_df):
        result = DataValidator().validate(clean_df)
        dup_check = [d for d in result["details"] if d["check"] == "duplicate_rows"]
        assert dup_check[0]["passed"] == True

    def test_duplicate_detection(self, dirty_df):
        rules = [{"check": "unique", "columns": ["id"]}]
        result = DataValidator(rules).validate(dirty_df)
        unique_check = [d for d in result["details"] if d["check"] == "unique_constraint"]
        assert unique_check[0]["passed"] == False

    def test_range_check(self, dirty_df):
        rules = [{"check": "range", "column": "age", "min": 0, "max": 120}]
        result = DataValidator(rules).validate(dirty_df)
        range_check = [d for d in result["details"] if d["check"] == "range_check"]
        assert range_check[0]["passed"] == False
        assert range_check[0]["violations"] == 2

    def test_allowed_values(self):
        df = pd.DataFrame({"status": ["active", "inactive", "deleted"]})
        rules = [{"check": "allowed_values", "column": "status", "values": ["active", "inactive"]}]
        result = DataValidator(rules).validate(df)
        av_check = [d for d in result["details"] if d["check"] == "allowed_values"]
        assert av_check[0]["passed"] == False
        assert "deleted" in av_check[0]["invalid_values"]

    def test_pattern_match(self):
        df = pd.DataFrame({"email": ["valid@test.com", "invalid-email"]})
        rules = [{"check": "pattern", "column": "email", "regex": r"^[\w.]+@[\w.]+\.\w+$"}]
        result = DataValidator(rules).validate(df)
        pat_check = [d for d in result["details"] if d["check"] == "pattern_match"]
        assert pat_check[0]["passed"] == False
        assert pat_check[0]["violations"] == 1


# ---- Anomaly Detector Tests ----

class TestAnomalyDetector:

    def test_zscore_clean_data(self, clean_df):
        detector = AnomalyDetector(method="zscore", threshold=3.0)
        result = detector.detect(clean_df, columns=["salary"])
        assert result["total_anomalies"] == 0

    def test_iqr_with_outlier(self):
        df = pd.DataFrame({
            "value": [10, 12, 11, 13, 12, 11, 10, 13, 12, 100]
        })
        detector = AnomalyDetector(method="iqr", threshold=1.5)
        result = detector.detect(df, columns=["value"])
        assert result["total_anomalies"] > 0

    def test_iqr_detection(self, dirty_df):
        detector = AnomalyDetector(method="iqr", threshold=1.5)
        result = detector.detect(dirty_df, columns=["salary"])
        assert result["total_anomalies"] > 0

    def test_auto_detect_numeric_columns(self, clean_df):
        detector = AnomalyDetector()
        result = detector.detect(clean_df)
        assert "salary" in result["details"]
        assert "age" in result["details"]


# ---- Quality Report Tests ----

class TestQualityReport:

    def test_full_report_clean(self, clean_df):
        config = {
            "schema": {
                "columns": {
                    "id": {"type": "int", "required": True},
                    "name": {"type": "str", "required": True},
                    "age": {"type": "int", "required": True},
                    "salary": {"type": "float", "required": True}
                }
            },
            "rules": [
                {"check": "unique", "columns": ["id"]},
                {"check": "range", "column": "age", "min": 0, "max": 120}
            ],
            "anomaly": {"method": "zscore", "threshold": 3.0}
        }
        report = QualityReport(config)
        result = report.run(clean_df)
        assert result["overall_status"] == "PASSED"

    def test_full_report_dirty(self, dirty_df):
        config = {
            "schema": {
                "columns": {
                    "id": {"type": "int", "required": True},
                    "name": {"type": "str", "required": True},
                    "age": {"type": "int", "required": True},
                    "salary": {"type": "float", "required": True}
                }
            },
            "rules": [
                {"check": "unique", "columns": ["id"]},
                {"check": "range", "column": "salary", "min": 0, "max": 300000}
            ],
            "anomaly": {"method": "iqr", "threshold": 1.5}
        }
        report = QualityReport(config)
        result = report.run(dirty_df)
        assert result["overall_status"] == "FAILED"

    def test_summary_output(self, clean_df):
        config = {
            "schema": {
                "columns": {
                    "id": {"type": "int", "required": True},
                    "name": {"type": "str", "required": True},
                    "age": {"type": "int", "required": True},
                    "salary": {"type": "float", "required": True}
                }
            }
        }
        report = QualityReport(config)
        report.run(clean_df)
        summary = report.summary()
        assert "DATA QUALITY REPORT" in summary
        assert "PASSED" in summary
