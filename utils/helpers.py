from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

MAX_UPLOAD_BYTES = 100 * 1024 * 1024


@dataclass
class DatasetProfile:
    rows: int
    columns: int
    missing_values: int
    duplicates: int
    column_summary: pd.DataFrame


def read_uploaded_dataset(uploaded: Any) -> pd.DataFrame:
    """Read Streamlit's uploaded file safely based on its suffix."""
    suffix = uploaded.name.rsplit(".", 1)[-1].lower() if "." in uploaded.name else ""
    if suffix == "csv":
        try:
            return pd.read_csv(uploaded)
        except UnicodeDecodeError:
            uploaded.seek(0)
            return pd.read_csv(uploaded, encoding="latin-1")
    if suffix in {"xlsx", "xls"}:
        return pd.read_excel(uploaded)
    raise ValueError("Unsupported format. Upload a CSV, XLSX, or XLS file.")


def build_profile(frame: pd.DataFrame) -> DatasetProfile:
    summary = pd.DataFrame({
        "Column": frame.columns, "Data type": [str(dtype) for dtype in frame.dtypes],
        "Non-null": frame.notna().sum().values, "Missing": frame.isna().sum().values,
        "Unique": frame.nunique(dropna=True).values,
    })
    return DatasetProfile(len(frame), len(frame.columns), int(frame.isna().sum().sum()), int(frame.duplicated().sum()), summary)


def validate_record_count(count: int) -> None:
    if count < 1:
        raise ValueError("Number of records must be at least 1.")
    if count > 1_000_000:
        raise ValueError("For local safety, generate no more than 1,000,000 records at a time.")
