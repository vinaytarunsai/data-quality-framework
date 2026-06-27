# Python Data Quality Framework

A reusable Python framework for automated data validation, schema checks, and anomaly detection across CSV and JSON datasets.

## Features

- **Schema Validation** - Validates column presence, data types, and required field enforcement
- **Data Validation** - Checks for duplicates, unique constraints, range bounds, allowed values, regex patterns, and null thresholds
- **Anomaly Detection** - Identifies statistical outliers using Z-Score and IQR methods
- **Consolidated Reporting** - Generates pass/fail reports with detailed error breakdowns in human-readable and JSON formats
- **Config-Driven** - All validation rules defined in JSON config files for easy reuse across datasets

## Project Structure

```
data-quality-framework/
├── data_quality/
│   ├── __init__.py
│   ├── schema_validator.py    # Column-level schema checks
│   ├── data_validator.py      # Value-level data validation
│   ├── anomaly_detector.py    # Statistical anomaly detection
│   └── report.py              # Consolidated quality report
├── configs/
│   ├── employees_config.json  # Sample config for CSV data
│   └── orders_config.json     # Sample config for JSON data
├── sample_data/
│   ├── employees.csv          # Sample CSV with intentional issues
│   └── orders.json            # Sample JSON with intentional issues
├── tests/
│   └── test_framework.py      # Unit tests
├── main.py                    # CLI runner
├── requirements.txt
└── README.md
```

## Setup

```bash
git clone https://github.com/yourusername/data-quality-framework.git
cd data-quality-framework
pip install -r requirements.txt
```

## Usage

### Command Line

```bash
# Validate CSV data
python main.py --data sample_data/employees.csv --config configs/employees_config.json

# Validate JSON data
python main.py --data sample_data/orders.json --config configs/orders_config.json

# Save report to file
python main.py --data sample_data/employees.csv --config configs/employees_config.json --output report.json
```

### Python API

```python
import pandas as pd
from data_quality import SchemaValidator, DataValidator, AnomalyDetector, QualityReport

df = pd.read_csv("your_data.csv")

# Option 1: Run individual checks
schema_result = SchemaValidator(schema_config).validate(df)
data_result = DataValidator(rules).validate(df)
anomaly_result = AnomalyDetector(method="zscore").detect(df)

# Option 2: Run all checks with a consolidated report
report = QualityReport(config)
report.run(df)
print(report.summary())
report.to_json("report.json")
```

### Config Format

```json
{
    "schema": {
        "columns": {
            "id": {"type": "int", "required": true},
            "name": {"type": "str", "required": true},
            "amount": {"type": "float", "required": false}
        }
    },
    "rules": [
        {"check": "unique", "columns": ["id"]},
        {"check": "range", "column": "amount", "min": 0, "max": 10000},
        {"check": "allowed_values", "column": "status", "values": ["active", "inactive"]},
        {"check": "pattern", "column": "email", "regex": "^[\\w.]+@[\\w.]+\\.\\w+$"},
        {"check": "null_threshold", "column": "name", "max_pct": 5.0}
    ],
    "anomaly": {
        "method": "zscore",
        "threshold": 3.0,
        "columns": ["amount"]
    }
}
```

## Validation Checks

| Check | Description |
|-------|-------------|
| Schema - Missing Columns | Flags expected columns not present in the dataset |
| Schema - Extra Columns | Flags unexpected columns not defined in schema |
| Schema - Type Mismatch | Validates column data types match expectations |
| Schema - Required Fields | Ensures required columns have no null values |
| Data - Duplicates | Detects fully duplicate rows |
| Data - Unique Constraint | Validates uniqueness on specified column combinations |
| Data - Range | Checks numeric values fall within min/max bounds |
| Data - Allowed Values | Validates values against an allowed list |
| Data - Pattern Match | Validates string values match a regex pattern |
| Data - Null Threshold | Checks null percentage stays within acceptable limits |
| Anomaly - Z-Score | Flags values beyond N standard deviations from mean |
| Anomaly - IQR | Flags values outside interquartile range fences |

## Running Tests

```bash
pytest tests/ -v
```

## Tech Stack

- Python 3.8+
- pandas
- NumPy
- pytest

## License

MIT
