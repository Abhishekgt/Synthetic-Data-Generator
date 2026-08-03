"""Synthetic Data Generator Streamlit application."""
from __future__ import annotations

import time
import pandas as pd
import streamlit as st

from utils.download import dataframe_to_csv, dataframe_to_excel, generation_log_csv
from utils.generator import SyntheticDataGenerator
from utils.helpers import MAX_UPLOAD_BYTES, build_profile, read_uploaded_dataset, validate_record_count
from utils.pagination import paginate_dataframe

st.set_page_config(page_title="Synthetic Data Generator", page_icon="✦", layout="wide")


def setup() -> None:
    st.markdown("""<style>
    .block-container{max-width:1450px;padding-top:1.6rem}.hero{padding:1.4rem 1.6rem;border-radius:18px;background:linear-gradient(120deg,#0f172a,#1d4ed8);color:#fff;margin-bottom:1.2rem}.hero h1{margin:0}.hero p{margin:.35rem 0 0;opacity:.9}[data-testid="stSidebar"]{background:linear-gradient(180deg,#0f172a,#172554)}[data-testid="stSidebar"] *{color:#f8fafc}.stButton>button{border-radius:9px;font-weight:600;min-height:2.7rem}</style>""", unsafe_allow_html=True)
    for key, value in {"generated": None, "meta": None, "history": [], "result_page": 1}.items():
        if key not in st.session_state: st.session_state[key] = value


def profile(source: pd.DataFrame) -> None:
    p = build_profile(source)
    st.subheader("Source dataset overview")
    for box, (label, value) in zip(st.columns(4), [("Rows", f"{p.rows:,}"), ("Columns", p.columns), ("Missing values", f"{p.missing_values:,}"), ("Duplicate rows", f"{p.duplicates:,}")]): box.metric(label, value)
    with st.expander("Columns and detected types", expanded=True): st.dataframe(p.column_summary, use_container_width=True, hide_index=True)
    preview, missing, distribution = st.tabs(["Preview", "Missing values", "Distributions"])
    with preview: st.dataframe(source.head(10), use_container_width=True)
    with missing: st.bar_chart(pd.DataFrame({"Missing": source.isna().sum()}))
    with distribution:
        col = st.selectbox("Column distribution", source.columns, key="dist")
        st.bar_chart(source[col].fillna("(missing)").astype(str).value_counts().head(20))


def results() -> None:
    data, meta = st.session_state.generated, st.session_state.meta
    if data is None: return
    st.markdown("<div class='hero'><h1>Generation complete</h1><p>Your full generated dataset is ready to explore and download.</p></div>", unsafe_allow_html=True)
    selected = st.multiselect("Columns to display", data.columns.tolist(), default=data.columns.tolist())
    query = st.text_input("Search all visible columns", placeholder="Enter a keyword")
    sort = st.selectbox("Sort by", ["(none)"] + selected)
    desc = st.checkbox("Descending")
    view = data[selected].copy() if selected else pd.DataFrame(index=data.index)
    if query and not view.empty: view = view[view.astype("string").apply(lambda c: c.str.contains(query, case=False, na=False)).any(axis=1)]
    if sort != "(none)": view = view.sort_values(sort, ascending=not desc, kind="stable")
    size = st.selectbox("Rows per page", [10,20,50,100,250,500,1000], index=2)
    pages = max(1, (len(view) + size - 1) // size); page = min(st.session_state.result_page, pages)
    previous, label, next_ = st.columns([1,2,1])
    if previous.button("← Previous", disabled=page <= 1): st.session_state.result_page = page - 1; st.rerun()
    label.markdown(f"<p style='text-align:center'>Page {page} of {pages}</p>", unsafe_allow_html=True)
    if next_.button("Next →", disabled=page >= pages): st.session_state.result_page = page + 1; st.rerun()
    for box, (label, value) in zip(st.columns(6), [("Total records", f"{len(data):,}"), ("Displayed", f"{len(view):,}"), ("Total columns", len(data.columns)), ("Selected", len(selected)), ("Time", f"{meta['seconds']:.2f}s"), ("Quality", f"{meta['quality']}%")]): box.metric(label, value)
    st.dataframe(paginate_dataframe(view, page, size), use_container_width=True, hide_index=True)
    st.subheader("Download full dataset")
    a,b,c = st.columns(3)
    a.download_button("Download CSV", dataframe_to_csv(data), "synthetic_data.csv", "text/csv", use_container_width=True)
    b.download_button("Download Excel (.xlsx)", dataframe_to_excel(data), "synthetic_data.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
    c.download_button("Download generation log", generation_log_csv(meta), "generation_log.csv", "text/csv", use_container_width=True)


def main() -> None:
    setup()
    with st.sidebar:
        st.markdown("## ✦ Synthetic Data\n### Generator"); st.caption("Local-first realistic data generation")
        upload = st.file_uploader("Upload CSV, XLSX, or XLS", type=["csv", "xlsx", "xls"])
        st.divider(); st.subheader("Generation settings")
        count = int(st.number_input("Number of records", 1, 1_000_000, 1000, 100))
        quality = st.slider("Data quality %", 50, 100, 80)
        st.caption(f"{quality}% closely follows the original patterns; the remainder includes realistic variation.")
        seed_text = st.text_input("Random seed (optional)", placeholder="e.g. 42")
        seed = int(seed_text) if seed_text.isdigit() else None
        generate = st.button("✦ Generate Synthetic Data", type="primary", use_container_width=True)
        st.divider(); st.caption("Built with Streamlit, Pandas, Faker and NumPy")
    st.markdown("<div class='hero'><h1>Synthetic Data Generator</h1><p>Generate privacy-conscious, schema-preserving datasets from CSV or Excel files.</p></div>", unsafe_allow_html=True)
    source = None
    if upload:
        try:
            if upload.size > MAX_UPLOAD_BYTES: raise ValueError("This file exceeds the 100 MB upload limit.")
            source = read_uploaded_dataset(upload)
            if source.empty: raise ValueError("The uploaded dataset is empty.")
            profile(source)
        except ValueError as error: st.error(str(error))
        except Exception: st.error("The file could not be read. Confirm it is valid and non-corrupted.")
    else: st.info("Upload a CSV, XLSX, or XLS file from the sidebar to begin.")
    if generate:
        if source is None: st.error("Upload a valid, non-empty dataset before generating records.")
        else:
            try:
                validate_record_count(count); bar = st.progress(10, text="Learning source patterns…"); started = time.perf_counter()
                output = SyntheticDataGenerator(source, quality, seed).generate(count, lambda done: bar.progress(90, text=f"Generated {done:,} records"))
                elapsed = time.perf_counter() - started; bar.progress(100, text="Completed")
                meta = {"records": count, "columns": len(output.columns), "quality": quality, "seconds": elapsed, "seed": seed if seed is not None else "random", "generated_at": pd.Timestamp.now().isoformat()}
                st.session_state.generated, st.session_state.meta, st.session_state.result_page = output, meta, 1; st.session_state.history.append(meta); st.success("Generation completed successfully.")
            except ValueError as error: st.error(str(error))
    results()
    if st.session_state.history:
        with st.expander("Session history"): st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True, hide_index=True)


if __name__ == "__main__": main()
