
import streamlit as st
import pandas as pd

from analysis.profiler import profile_dataset

# Page configuration
st.set_page_config(
    page_title="DataPilot AI",
    page_icon="📊",
    layout="wide"
)

st.title("📊 DataPilot AI")
st.subheader("Your intelligent data analysis assistant")

st.write("Upload a dataset to begin analysing it.")

# File uploader
uploaded_file = st.file_uploader(
    "Upload CSV or Excel file",
    type=["csv", "xlsx"]
)

if uploaded_file is not None:

    # Read uploaded file
    if uploaded_file.name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)

    # Profile dataset
    profile = profile_dataset(df)

    st.success("Dataset uploaded successfully!")

    # Display metrics
    col1, col2, col3 = st.columns(3)

    col1.metric("Total Rows", profile["rows"])
    col2.metric("Total Columns", profile["columns"])
    col3.metric("Duplicate Rows", profile["duplicate_rows"])

    # Dataset preview
    st.subheader("Dataset Preview")
    st.dataframe(df.head(10), width="stretch")

    # Column information
    st.subheader("Column Information")

    column_data = pd.DataFrame(
        profile["column_details"]
    ).T

    st.dataframe(column_data, width="stretch")

    # Missing values
    st.subheader("Missing Values")
    st.write(df.isnull().sum())

else:
    st.info("Upload a dataset to get started.")
