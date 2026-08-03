"""Schema-aware synthetic data generation."""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd
from faker import Faker


@dataclass
class ColumnSpec:
    name: str
    dtype: object
    kind: str
    values: pd.Series
    nullable_rate: float


class SyntheticDataGenerator:
    """Generate data using source distributions and semantic column names."""
    def __init__(self, source: pd.DataFrame, quality: int = 80, seed: int | None = None) -> None:
        self.source, self.quality = source.copy(), quality
        self.rng, self.faker = np.random.default_rng(seed), Faker()
        if seed is not None:
            Faker.seed(seed)
        self.specs = [self._spec(column) for column in self.source.columns]

    def _spec(self, name: str) -> ColumnSpec:
        values, lower = self.source[name].dropna(), name.lower().replace("_", " ")
        if "email" in lower: kind = "email"
        elif any(x in lower for x in ("phone", "mobile", "telephone")): kind = "phone"
        elif re.search(r"\b(first name|last name|full name|name)\b", lower): kind = "name"
        elif "address" in lower: kind = "address"
        elif "city" in lower: kind = "city"
        elif "country" in lower: kind = "country"
        elif any(x in lower for x in ("zip", "postal", "pin code", "pincode")): kind = "postcode"
        elif "uuid" in lower: kind = "uuid"
        elif pd.api.types.is_bool_dtype(self.source[name]) or lower.startswith(("is ", "has ")): kind = "boolean"
        elif pd.api.types.is_datetime64_any_dtype(self.source[name]) or "date" in lower or "time" in lower: kind = "datetime"
        elif lower == "id" or lower.endswith((" id", "_id")): kind = "id"
        elif pd.api.types.is_integer_dtype(self.source[name]): kind = "integer"
        elif pd.api.types.is_float_dtype(self.source[name]): kind = "float"
        elif values.nunique() <= max(20, len(values) * 0.05): kind = "categorical"
        else: kind = "text"
        return ColumnSpec(name, self.source[name].dtype, kind, values, float(self.source[name].isna().mean()))

    def generate(self, n: int, progress: Callable[[int], None] | None = None) -> pd.DataFrame:
        accurate = round(n * self.quality / 100)
        data: dict[str, pd.Series] = {}
        for spec in self.specs:
            column = self._accurate(spec, accurate)
            if n > accurate:
                column = pd.concat([column, self._noisy(spec, n - accurate)], ignore_index=True)
            data[spec.name] = column
        output = pd.DataFrame(data).iloc[self.rng.permutation(n)].reset_index(drop=True)
        for spec in self.specs:
            output[spec.name] = self._restore_dtype(output[spec.name], spec)
        if progress:
            progress(n)
        return output

    def _accurate(self, spec: ColumnSpec, n: int) -> pd.Series:
        if n == 0: return pd.Series([], dtype="object")
        if spec.kind in {"integer", "float"} and not spec.values.empty:
            values = pd.to_numeric(spec.values, errors="coerce").dropna()
            if values.empty: result = self._sample(spec, n)
            else:
                raw = self.rng.choice(values.to_numpy(), n, replace=True)
                jitter = self.rng.normal(0, float(values.std() or 0) * .03, n)
                result = pd.Series(raw + jitter)
                if spec.kind == "integer": result = result.round()
        elif spec.kind == "datetime" and not spec.values.empty:
            dates = pd.to_datetime(spec.values, errors="coerce").dropna()
            result = pd.Series(self.rng.choice(dates.to_numpy(), n, replace=True)) if not dates.empty else self._sample(spec, n)
        else: result = self._sample(spec, n)
        return self._nulls(result, spec.nullable_rate)

    def _sample(self, spec: ColumnSpec, n: int) -> pd.Series:
        return pd.Series([None] * n) if spec.values.empty else pd.Series(self.rng.choice(spec.values.to_numpy(), n, replace=True))

    def _noisy(self, spec: ColumnSpec, n: int) -> pd.Series:
        if spec.kind == "email": values = [self.faker.email() for _ in range(n)]
        elif spec.kind == "phone": values = [self.faker.phone_number() for _ in range(n)]
        elif spec.kind == "name": values = [self.faker.name() for _ in range(n)]
        elif spec.kind == "address": values = [self.faker.address().replace("\n", ", ") for _ in range(n)]
        elif spec.kind == "city": values = [self.faker.city() for _ in range(n)]
        elif spec.kind == "country": values = [self.faker.country() for _ in range(n)]
        elif spec.kind == "postcode": values = [self.faker.postcode() for _ in range(n)]
        elif spec.kind == "uuid": values = [str(uuid.uuid4()) for _ in range(n)]
        elif spec.kind == "boolean": values = self.rng.choice([True, False], n).tolist()
        elif spec.kind in {"integer", "float"} and not spec.values.empty:
            raw = pd.to_numeric(spec.values, errors="coerce").dropna()
            sd = float(raw.std() or max(abs(raw.mean()) * .25, 1)); values = self.rng.normal(float(raw.mean()), sd * 1.8, n).tolist()
            if spec.kind == "integer": values = [round(x) for x in values]
        elif spec.kind == "datetime": values = [self.faker.date_time_between(start_date="-10y", end_date="now") for _ in range(n)]
        elif spec.kind == "id": values = list(range(1, n + 1))
        else: values = [self._vary(x) for x in self._sample(spec, n).tolist()]
        return self._nulls(pd.Series(values), min(.25, spec.nullable_rate + .05))

    def _vary(self, value: object) -> object:
        if value is None or pd.isna(value): return None
        text, mode = str(value), self.rng.integers(0, 4)
        return text.lower() if mode == 0 else text.upper() if mode == 1 else f" {text} " if mode == 2 else text

    def _nulls(self, series: pd.Series, rate: float) -> pd.Series:
        if rate:
            series = series.copy(); series.loc[self.rng.random(len(series)) < rate] = None
        return series

    @staticmethod
    def _restore_dtype(series: pd.Series, spec: ColumnSpec) -> pd.Series:
        if spec.kind == "integer": return pd.to_numeric(series, errors="coerce").round().astype("Int64")
        if spec.kind == "float": return pd.to_numeric(series, errors="coerce")
        if spec.kind == "datetime": return pd.to_datetime(series, errors="coerce")
        if spec.kind == "boolean": return series.astype("boolean")
        return series
