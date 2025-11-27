# mkdir /tmp/readonly_dir
# chmod 555 /tmp/readonly_dir
# touch /tmp/readonly_dir/test.txt
# chmod 444 /tmp/readonly_dir/test.txt
# python etl_script.py --input data.csv --output /tmp/readonly_dir/out.csv

# expected error
# permissionError: [Errno 13] Permission denied: '/tmp/readonly_dir/out.csv'

# how to handle it

import pandas as pd
import logging
import sys
import argparse
from pathlib import Path

logger = logging.getLogger(__name__)


def write_data(df: pd.DataFrame, output_path: str):
    try:
        df.to_csv(output_path, index=False)
        logger.info("Wrote output to %s", output_path)
    except PermissionError:
        logger.exception("Permission denied when writing to %s", output_path)
        sys.exit(7)
    except FileNotFoundError:
        # parent dir doesn't exist
        logger.exception("Output directory does not exist for %s", output_path)
        sys.exit(8)
    except Exception:
        logger.exception("Unexpected error while writing to %s", output_path)
        sys.exit(9)


# Check if parent directory is writable before writing
# p = Path(output_path)
# if not p.parent.exists():
#     logger.error("Output directory does not exist: %s", p.parent)
#     sys.exit(8)
# if not os.access(p.parent, os.W_OK):
#     logger.error("No write permission for directory: %s", p.parent)
#     sys.exit(7)
