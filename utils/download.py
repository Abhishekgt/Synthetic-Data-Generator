from __future__ import annotations

from io import BytesIO
import pandas as pd


def dataframe_to_csv(frame: pd.DataFrame) -> bytes:
    return frame.to_csv(index=False).encode("utf-8")


def dataframe_to_excel(frame: pd.DataFrame) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Synthetic Data")
    return buffer.getvalue()


def generation_log_csv(metadata: dict) -> bytes:
    return pd.DataFrame([metadata]).to_csv(index=False).encode("utf-8")
