import pandas as pd
import pytest
from etl_script import clean_data


def make_df(rows):
    return pd.DataFrame(rows)


def test_clean_data_removes_null_rows():
    df = make_df([{"id": 1, "value": 10}, {"id": 2, "value": None}])
    out = clean_data(df)
    assert out.shape[0] == 1
    assert out["id"].iloc[0] == 1


def test_clean_data_types_and_range():
    df = make_df([{"id": 1, "value": "20"}, {"id": 2, "value": "bad"}])
    out = clean_data(df)
    # after cleaning, 'value' should be numeric; bad rows dropped
    assert pd.api.types.is_numeric_dtype(out["value"])
    assert out["value"].iloc[0] == 20
