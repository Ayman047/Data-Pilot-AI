import pandas as pd
from io import BytesIO


def read_dataset(filename, content):

    extension = filename.rsplit(".", 1)[-1].lower()

    if extension == "csv":
        df = pd.read_csv(BytesIO(content))

    elif extension == "xlsx":
        df = pd.read_excel(BytesIO(content))

    else:
        raise ValueError("Unsupported file format")

    if df.empty:
        raise ValueError("Dataset is empty")

    df.columns = df.columns.astype(str).str.strip()

    if df.columns.duplicated().any():
        raise ValueError("Duplicate column names detected")

    return df