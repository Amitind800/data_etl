# Simple ETL Script
## What it does
Reads a CSV, cleans data, and writes a transformed CSV. Logs to 'etl.log'.

## Requirements
- Python 3.10+
- See 'requirements.txt'

## Usage
```bash
python etl_script.py --input input.csv --out-csv out.csv --out-parquet out.parquet
