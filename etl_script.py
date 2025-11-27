# etl_script.py
# read -> clean -> write with logging and error handling

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional

import pandas as pd

# logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
# Configure logging early so all code can use it
logging.basicConfig(
    filename="etl.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)


def read_data(input_path: str) -> Optional[pd.DataFrame]:
    """Read a CSV into a DataFrame with robust error handling."""
    p = Path(input_path)
    try:
        if not p.exists():
            logger.error("Input file not found: %s", input_path)
            return None
        df = pd.read_csv(p)
        if df.empty:
            logger.warning("Input CSV is empty: %s", input_path)
        logger.info("Loaded %d rows from %s", len(df), input_path)
        return df
    except pd.errors.EmptyDataError:
        logger.exception("CSV file contains no data or is corrupted: %s", input_path)
        return None
    except pd.errors.ParserError as e:
        logger.exception("CSV parsing error for %s: %s", input_path, e)
        return None
    except Exception as e:
        logger.exception("Unexpected error while reading %s: %s", input_path, e)
        return None


def _find_first_matching_column(df: pd.DataFrame, candidates):
    """Return first candidate column name present in df, else None."""
    for c in candidates:
        if c in df.columns:
            return c
    return None


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean the input DataFrame and return a cleaned copy.

    Behavior:
    - Try to find an 'id' column from common names (id, identifier, emp_id).
    - Try to find a 'value' column from common names (value, salary, amount, amt).
    - Coerce 'value' to numeric (bad values -> NaN) and drop those rows.
    - Coerce 'id' to int when possible (or create a sequential id).
    - Remove duplicates on id, reset index, return cleaned df.
    """
    df = df.copy()

    # Attempt to map common alternatives to required columns
    id_candidates = ["id", "identifier", "emp_id", "empid"]
    value_candidates = ["value", "salary", "amount", "amt"]

    id_col = _find_first_matching_column(df, id_candidates)
    value_col = _find_first_matching_column(df, value_candidates)

    logger.debug("Detected id_col=%s value_col=%s", id_col, value_col)

    # If value column missing, cannot proceed meaningfully
    if value_col is None:
        logger.error("No column found for 'value'. Tried: %s", value_candidates)
        raise ValueError("Missing required column for 'value' (salary/amount/value)")

    # If id missing, create one from index (but log it)
    if id_col is None:
        logger.warning(
            "No id column found. Creating synthetic 'id' from the row index. "
            "If you have an id column, rename it to one of: %s",
            id_candidates,
        )
        df.insert(0, "id", df.index.astype(int))
        id_col = "id"
    else:
        # if id_col exists but not named 'id', rename to 'id' to simplify downstream
        if id_col != "id":
            df = df.rename(columns={id_col: "id"})
            id_col = "id"

    # Normalize value column to 'value' name
    if value_col != "value":
        df = df.rename(columns={value_col: "value"})

    # Coerce 'value' to numeric; bad parses -> NaN
    df["value"] = pd.to_numeric(df["value"], errors="coerce")

    # Drop rows with NaN in 'value' or 'id'
    before = len(df)
    df = df.dropna(subset=["value", "id"])
    dropped = before - len(df)
    if dropped:
        logger.info("Dropped %d rows due to missing or invalid id/value", dropped)

    # Coerce id to int where possible
    try:
        df["id"] = df["id"].astype(int)
    except Exception:
        # keep only rows where id looks like digits
        df = df[df["id"].apply(lambda x: str(x).strip().isdigit())]
        df["id"] = df["id"].astype(int)

    # Optional domain rule: keep non-negative values only (comment out if not desired)
    # df = df[df["value"] >= 0]

    # Drop duplicate ids keeping first
    df = df.drop_duplicates(subset=["id"])

    # Reset index and return
    df = df.reset_index(drop=True)
    logger.info("Cleaning complete. Rows now: %d", len(df))
    return df


def write_outputs(df: pd.DataFrame, csv_path: str, parquet_path: str) -> None:
    """Write DataFrame to CSV and Parquet with logging and error handling."""
    csv_p = Path(csv_path)
    parquet_p = Path(parquet_path)

    try:
        # Ensure directory exists for CSV
        csv_p.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(csv_p, index=False)
        logger.info("Wrote CSV to %s", csv_path)
    except PermissionError:
        logger.exception("Permission denied when writing CSV to %s", csv_path)
        raise
    except Exception as e:
        logger.exception("Error writing CSV %s: %s", csv_path, e)
        raise

    try:
        parquet_p.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(parquet_p, index=False)
        logger.info("Wrote Parquet to %s", parquet_path)
    except Exception as e:
        logger.exception("Error writing Parquet %s: %s", parquet_path, e)
        # don't fail the whole process if parquet fails; you can decide to raise


def parse_args():
    p = argparse.ArgumentParser(description="Simple ETL script")
    p.add_argument("--input", default="input.csv", help="Input CSV path")
    p.add_argument("--out-csv", default="cleaned_output.csv", help="Output CSV path")
    p.add_argument(
        "--out-parquet", default="cleaned_output.parquet", help="Output parquet path"
    )
    return p.parse_args()


def main():
    args = parse_args()
    df_raw = read_data(args.input)
    if df_raw is None:
        logger.error("Exiting due to read failure.")
        sys.exit(2)

    try:
        df_clean = clean_data(df_raw)
    except ValueError as e:
        logger.exception("Validation/cleaning failed: %s", e)
        sys.exit(3)

    try:
        write_outputs(df_clean, args.out_csv, args.out_parquet)
    except PermissionError:
        logger.error("Permission problem when writing outputs. Exiting.")
        sys.exit(4)
    except Exception:
        logger.error("Unexpected error when writing outputs. Exiting.")
        sys.exit(5)

    logger.info("ETL completed successfully.")


if __name__ == "__main__":
    main()
