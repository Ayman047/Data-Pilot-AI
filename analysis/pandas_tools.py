
import pandas as pd
import numpy as np

from analysis.profiler import profile_dataset, is_identifier_column


# ============================================================================
# COLUMN VALIDATION
# ============================================================================

def validate_column(df, column):

    if not isinstance(column, str):
        raise ValueError("Column name must be a string")

    if column not in df.columns:
        raise ValueError(f"Column '{column}' does not exist")


def validate_numeric_column(df, column):

    validate_column(df, column)

    if is_identifier_column(column):
        raise ValueError(f"Column '{column}' is an identifier, not a numeric measurement")

    if (
        not pd.api.types.is_numeric_dtype(df[column])
        or pd.api.types.is_bool_dtype(df[column])
    ):
        raise ValueError(f"Column '{column}' is not numeric")


def numeric_values(df, column):

    validate_numeric_column(df, column)

    return df[column].replace(
        [np.inf, -np.inf], np.nan
    ).dropna()


# ============================================================================
# TOOL 1 - DATASET SUMMARY
# ============================================================================

def dataset_summary(df):

    return profile_dataset(df)


# ============================================================================
# TOOL 2 - MISSING VALUE ANALYSIS
# ============================================================================

def missing_values(df):

    columns = []

    for column in df.columns:

        count = int(df[column].isna().sum())

        if count > 0:

            columns.append({
                "column": str(column),
                "missing": count,
                "percentage": round(
                    count / len(df) * 100, 2
                )
            })

    columns.sort(
        key=lambda item: item["missing"],
        reverse=True
    )

    total_cells = df.shape[0] * df.shape[1]
    total_missing = int(df.isna().sum().sum())

    return {
        "total_missing": total_missing,
        "affected_columns": len(columns),
        "missing_percentage": round(
            total_missing / total_cells * 100, 2
        ) if total_cells else 0,
        "columns": columns
    }


# ============================================================================
# TOOL 3 - DESCRIPTIVE STATISTICS
# ============================================================================

def descriptive_statistics(df, column):

    values = numeric_values(df, column)

    if values.empty:
        raise ValueError(
            f"Column '{column}' has no finite numeric values"
        )

    result = {
        "column": column,
        "count": int(values.count()),
        "missing": int(df[column].isna().sum()),
        "min": float(values.min()),
        "max": float(values.max()),
        "mean": float(values.mean()),
        "median": float(values.median()),
        "std": float(values.std(ddof=0)),
        "q1": float(values.quantile(0.25)),
        "q3": float(values.quantile(0.75)),
        "sum": float(values.sum())
    }

    return {
        key: None
        if isinstance(value, float) and not np.isfinite(value)
        else value
        for key, value in result.items()
    }


# ============================================================================
# TOOL 4 - OUTLIER DETECTION (IQR METHOD)
# ============================================================================

def detect_outliers(df, column):

    values = numeric_values(df, column)

    if values.empty:
        raise ValueError(
            f"Column '{column}' has no finite numeric values"
        )

    q1 = float(values.quantile(0.25))
    q3 = float(values.quantile(0.75))

    iqr = q3 - q1

    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr

    outliers = values[
        (values < lower) | (values > upper)
    ]

    return {
        "column": column,
        "method": "IQR",
        "lower_bound": lower,
        "upper_bound": upper,
        "outlier_count": int(len(outliers)),
        "outlier_percentage": round(
            len(outliers) / len(values) * 100, 2
        ),
        "outlier_values": [
            float(value)
            for value in outliers.head(100)
        ],
        "truncated": len(outliers) > 100
    }


# ============================================================================
# TOOL 5 - CORRELATION ANALYSIS
# ============================================================================

def correlation_analysis(df, column_a, column_b):

    validate_numeric_column(df, column_a)
    validate_numeric_column(df, column_b)

    paired = pd.DataFrame({
        "a": df[column_a],
        "b": df[column_b]
    })

    paired = paired.replace(
        [np.inf, -np.inf], np.nan
    ).dropna()

    if len(paired) < 2:
        raise ValueError(
            "Not enough valid observations for correlation"
        )

    correlation = paired["a"].corr(paired["b"])

    if pd.isna(correlation):
        return {
            "column_a": column_a,
            "column_b": column_b,
            "correlation": None,
            "observations": len(paired),
            "interpretation": "Undefined correlation"
        }

    strength = abs(correlation)

    if strength >= 0.8:
        label = "Very strong"
    elif strength >= 0.6:
        label = "Strong"
    elif strength >= 0.4:
        label = "Moderate"
    elif strength >= 0.2:
        label = "Weak"
    else:
        label = "Very weak"

    direction = (
        "positive" if correlation > 0
        else "negative" if correlation < 0
        else "zero"
    )

    return {
        "column_a": column_a,
        "column_b": column_b,
        "method": "Pearson",
        "correlation": round(float(correlation), 4),
        "observations": int(len(paired)),
        "interpretation": f"{label} {direction} correlation"
    }


# ============================================================================
# TOOL 6 - CATEGORY FREQUENCY
# ============================================================================

def category_frequency(df, column, limit=10):

    validate_column(df, column)

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    values = df[column].dropna()

    counts = values.value_counts().head(limit)

    return {
        "column": column,
        "unique_values": int(values.nunique()),
        "missing": int(df[column].isna().sum()),
        "results": [
            {
                "value": str(value),
                "count": int(count),
                "percentage": round(
                    count / len(values) * 100, 2
                )
            }
            for value, count in counts.items()
        ]
    }
