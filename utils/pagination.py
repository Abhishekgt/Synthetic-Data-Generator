from __future__ import annotations

import pandas as pd


def paginate_dataframe(frame: pd.DataFrame, page: int, page_size: int) -> pd.DataFrame:
    """Return a safe one-indexed page of a dataframe."""
    start = max(0, (page - 1) * page_size)
    return frame.iloc[start:start + page_size]
