# app.py
# HOW TO RUN:
# 1) pip install streamlit pandas
# 2) streamlit run app.py
#
# WHAT IT DOES:
# - Upload a CSV
# - Pick a column and filter mode (equals/contains/regex)
# - Manually tick rows to exclude in an editable table
# - Download the cleaned CSV

import io
import re
import pandas as pd
import streamlit as st

st.set_page_config(page_title="CSV Filter & Prune", layout="wide")
st.title("CSV Filter & Prune")

uploaded = st.file_uploader("Upload a CSV", type=["csv"])
if not uploaded:
    st.stop()

# Read CSV with best-effort encoding/quoting handling
@st.cache_data
def load_csv(file):
    try:
        return pd.read_csv(file)
    except Exception:
        file.seek(0)
        return pd.read_csv(file, engine="python", on_bad_lines="skip")

df = load_csv(uploaded)
st.success(f"Loaded {len(df):,} rows × {len(df.columns)} cols")

# Filtering controls
with st.expander("Filter", expanded=True):
    col = st.selectbox("Column to filter", df.columns.tolist())
    mode = st.selectbox("Mode", ["equals", "contains", "regex"])
    query = st.text_input("Value / pattern", "")

    if query:
        if mode == "equals":
            mask = df[col].astype(str) == query
        elif mode == "contains":
            mask = df[col].astype(str).str.contains(query, na=False)
        else:  # regex
            try:
                rx = re.compile(query)
                mask = df[col].astype(str).str.match(rx)
            except re.error as e:
                st.error(f"Invalid regex: {e}")
                mask = pd.Series([True] * len(df))
    else:
        mask = pd.Series([True] * len(df))

filtered = df[mask].copy()

st.write("### Manually exclude rows")
if "_exclude" not in filtered.columns:
    filtered["_exclude"] = False

# Show an editable view; users tick _exclude = True to drop those rows
edited = st.data_editor(
    filtered,
    use_container_width=True,
    key="editor",
    num_rows="fixed",  # don't allow adding rows
    hide_index=True,
    column_config={"_exclude": st.column_config.CheckboxColumn("Exclude?")},
)

# Apply exclusions
result = edited[~edited["_exclude"]].drop(columns=["_exclude"])

left, right = st.columns([1, 1])
with left:
    st.metric("Rows after filter", len(filtered))
with right:
    st.metric("Rows after manual exclusions", len(result))

# Download cleaned CSV
buff = io.StringIO()
result.to_csv(buff, index=False)
st.download_button(
    "⬇️ Download cleaned CSV",
    buff.getvalue().encode("utf-8"),
    file_name="cleaned.csv",
    mime="text/csv",
)

st.caption("Tip: For huge CSVs (>1–2M rows), try Modern CSV or VisiData for speed.")
