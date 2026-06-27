"""
Data Quality Framework - Main Runner

Usage:
    python main.py --data sample_data/employees.csv --config configs/employees_config.json
    python main.py --data sample_data/orders.json --config configs/orders_config.json
    python main.py --data sample_data/employees.csv --config configs/employees_config.json --output report.json
"""

import argparse
import json
import pandas as pd
from data_quality import QualityReport


def load_data(filepath: str) -> pd.DataFrame:
    """Load CSV or JSON file into a DataFrame."""
    if filepath.endswith(".csv"):
        return pd.read_csv(filepath)
    elif filepath.endswith(".json"):
        return pd.read_json(filepath)
    else:
        raise ValueError(f"Unsupported file format: {filepath}")


def load_config(filepath: str) -> dict:
    """Load validation config from JSON file."""
    with open(filepath, "r") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(description="Run data quality checks")
    parser.add_argument("--data", required=True, help="Path to CSV or JSON data file")
    parser.add_argument("--config", required=True, help="Path to validation config JSON")
    parser.add_argument("--output", default=None, help="Path to save JSON report (optional)")
    args = parser.parse_args()

    # Load data and config
    print(f"Loading data from: {args.data}")
    df = load_data(args.data)

    print(f"Loading config from: {args.config}")
    config = load_config(args.config)

    # Run quality checks
    report = QualityReport(config)
    report.run(df)

    # Print summary
    print(report.summary())

    # Save JSON report if requested
    if args.output:
        report.to_json(args.output)
        print(f"\nFull report saved to: {args.output}")


if __name__ == "__main__":
    main()
