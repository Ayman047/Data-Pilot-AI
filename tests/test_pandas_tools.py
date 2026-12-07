
import math

import numpy as np
import pandas as pd
import pytest

from analysis.profiler import profile_dataset

from analysis.pandas_tools import (
    dataset_summary,
    missing_values,
    descriptive_statistics,
    detect_outliers,
    correlation_analysis,
    category_frequency,
    validate_column,
    validate_numeric_column,
    numeric_values
)


# ============================================================
# DATASET PROFILING
# ============================================================

@pytest.mark.parametrize("rows, columns", [
    (0, 0),
    (0, 3),
    (1, 1),
    (10, 5),
    (100, 10),
    (5, 100)
])
def test_dataset_dimensions(rows, columns):

    df = pd.DataFrame(
        np.zeros((rows, columns)),
        columns=[f"column_{i}" for i in range(columns)]
    )

    result = dataset_summary(df)

    assert result["rows"] == rows
    assert result["columns"] == columns


@pytest.mark.parametrize("values, expected", [
    ([1, 2, 3], 0),
    ([1, 1, 2], 1),
    ([1, 1, 1], 2),
    (["A", "A", "B", "B"], 2),
    ([None, None, 1], 1)
])
def test_duplicate_detection(values, expected):

    df = pd.DataFrame({"value": values})

    assert profile_dataset(df)["duplicates"] == expected


@pytest.mark.parametrize("column", [
    "id",
    "uuid",
    "identifier",
    "product_id",
    "customer_id",
    "PassengerId",
    "id_number"
])
def test_identifier_detection(column):

    df = pd.DataFrame({column: [1, 2, 3]})

    detail = profile_dataset(df)["details"][0]

    assert detail["role"] == "identifier"
    assert detail["type"] == "text"


@pytest.mark.parametrize("values, expected", [
    ([1, 2, 3], "number"),
    ([1.5, 2.5, 3.5], "number"),
    (["red", "blue", "green"], "text"),
    ([True, False, True], "text"),
    (["2025-01-01", "2025-02-01"], "date"),
    (["2025/01/01", "2025/02/01"], "date"),
    (["January 1, 2025", "February 2, 2025"], "date"),
    (["hello", "2025-01-01"], "text"),
    ([None, None], "text")
])
def test_column_type_detection(values, expected):

    df = pd.DataFrame({"feature": values})

    detail = profile_dataset(df)["details"][0]

    assert detail["type"] == expected


@pytest.mark.parametrize("values, inconsistent, padded", [
    (["A", "a"], 1, 0),
    (["A", " A "], 1, 1),
    (["A", "B"], 0, 0),
    (["A ", " A", "a"], 2, 2),
    (["A", "A", None], 0, 0)
])
def test_category_quality(values, inconsistent, padded):

    df = pd.DataFrame({"category": values})

    detail = profile_dataset(df)["details"][0]

    assert detail["inconsistent"] == inconsistent
    assert detail["padded"] == padded


# ============================================================
# MISSING VALUE ANALYSIS
# ============================================================

@pytest.mark.parametrize("values, expected", [
    ([1, 2, 3], 0),
    ([1, None, 3], 1),
    ([None, None, None], 3),
    ([np.nan, 1, np.nan], 2),
    (["A", None, "B"], 1),
    (["", " ", "A"], 0),
    ([], 0)
])
def test_missing_counts(values, expected):

    df = pd.DataFrame({"value": values})

    result = missing_values(df)

    assert result["total_missing"] == expected


def test_missing_multiple_columns():

    df = pd.DataFrame({
        "a": [1, None, None, 4],
        "b": [None, 2, 3, 4],
        "c": [1, 2, 3, 4]
    })

    result = missing_values(df)

    assert result["total_missing"] == 3
    assert result["affected_columns"] == 2
    assert result["missing_percentage"] == 25.0

    assert result["columns"][0]["column"] == "a"
    assert result["columns"][0]["missing"] == 2
    assert result["columns"][0]["percentage"] == 50.0

    assert result["columns"][1]["column"] == "b"
    assert result["columns"][1]["missing"] == 1
    assert result["columns"][1]["percentage"] == 25.0


def test_empty_dataframe_missing_values():

    result = missing_values(pd.DataFrame())

    assert result["total_missing"] == 0
    assert result["affected_columns"] == 0
    assert result["missing_percentage"] == 0
    assert result["columns"] == []


# ============================================================
# COLUMN VALIDATION
# ============================================================

def test_existing_column():

    df = pd.DataFrame({"value": [1, 2]})

    validate_column(df, "value")


@pytest.mark.parametrize("column", [
    "unknown",
    "",
    "VALUE",
    None
])
def test_nonexistent_columns(column):

    df = pd.DataFrame({"value": [1, 2]})

    with pytest.raises(ValueError):
        validate_column(df, column)


@pytest.mark.parametrize("values", [
    ["A", "B"],
    [True, False],
    ["1", "2"],
    ["2025-01-01", "2025-02-01"],
    [1, "A"]
])
def test_reject_nonnumeric_columns(values):

    df = pd.DataFrame({"value": values})

    with pytest.raises(ValueError):
        validate_numeric_column(df, "value")


# ============================================================
# DESCRIPTIVE STATISTICS
# ============================================================

@pytest.mark.parametrize("values, mean, median, total", [
    ([1, 2, 3, 4, 5], 3, 3, 15),
    ([-5, -3, -1], -3, -3, -9),
    ([0, 0, 0], 0, 0, 0),
    ([1.5, 2.5, 3.5], 2.5, 2.5, 7.5),
    ([100], 100, 100, 100),
    ([7, 7, 7], 7, 7, 21),
    ([-10, 0, 10], 0, 0, 0),
    ([1, 2, 100], 103 / 3, 2, 103),
    ([1, None, 3], 2, 2, 4),
    ([1, np.inf, -np.inf, 3], 2, 2, 4),
    ([1000000, 2000000], 1500000, 1500000, 3000000)
])
def test_descriptive_statistics(values, mean, median, total):

    df = pd.DataFrame({"measurement": values})

    result = descriptive_statistics(df, "measurement")

    assert result["mean"] == pytest.approx(mean)
    assert result["median"] == pytest.approx(median)
    assert result["sum"] == pytest.approx(total)


def test_complete_statistics():

    df = pd.DataFrame({"value": [1, 2, 3, 4, 5]})

    result = descriptive_statistics(df, "value")

    assert result["count"] == 5
    assert result["missing"] == 0
    assert result["min"] == 1
    assert result["max"] == 5
    assert result["mean"] == 3
    assert result["median"] == 3
    assert result["std"] == pytest.approx(math.sqrt(2))
    assert result["q1"] == 2
    assert result["q3"] == 4
    assert result["sum"] == 15


@pytest.mark.parametrize("values", [
    [],
    [np.nan, np.nan],
    [np.inf, -np.inf],
    [np.nan, np.inf]
])
def test_no_finite_numeric_values(values):

    df = pd.DataFrame({
        "value": pd.Series(values, dtype="float64")
    })

    with pytest.raises(ValueError):
        descriptive_statistics(df, "value")


def test_numeric_values_exclude_infinity():

    df = pd.DataFrame({
        "value": [1, np.inf, -np.inf, np.nan, 5]
    })

    result = numeric_values(df, "value")

    assert result.tolist() == [1, 5]


def test_missing_and_finite_counts():

    df = pd.DataFrame({
        "value": [1, 2, np.nan, np.inf]
    })

    result = descriptive_statistics(df, "value")

    assert result["count"] == 2
    assert result["missing"] == 1


# ============================================================
# OUTLIER DETECTION
# ============================================================

@pytest.mark.parametrize("values, expected", [
    ([1, 2, 3, 4, 5], 0),
    ([5, 5, 5, 5], 0),
    ([10], 0),
    ([1, 1, 1, 1, 100], 1),
    ([-100, 1, 1, 1, 1], 1),
    ([-100, 1, 1, 1, 1, 1, 100], 2),
    ([1, 1, 1, 1, 100, None], 1),
    ([1, 1, 1, 1, np.inf], 0)
])
def test_outlier_counts(values, expected):

    df = pd.DataFrame({"value": values})

    result = detect_outliers(df, "value")

    assert result["outlier_count"] == expected


def test_outlier_bounds():

    df = pd.DataFrame({"value": [1, 2, 3, 4, 5]})

    result = detect_outliers(df, "value")

    assert result["method"] == "IQR"
    assert result["lower_bound"] == -1
    assert result["upper_bound"] == 7


def test_outlier_percentage():

    df = pd.DataFrame({"value": [1, 1, 1, 1, 100]})

    result = detect_outliers(df, "value")

    assert result["outlier_percentage"] == 20.0
    assert result["outlier_values"] == [100.0]
    assert result["truncated"] is False


def test_outlier_truncation():

    df = pd.DataFrame({
        "value": [0] * 1000 + [100] * 150
    })

    result = detect_outliers(df, "value")

    assert result["outlier_count"] == 150
    assert len(result["outlier_values"]) == 100
    assert result["truncated"] is True


@pytest.mark.parametrize("values", [
    [],
    [np.nan],
    [np.inf, -np.inf]
])
def test_outliers_without_finite_values(values):

    df = pd.DataFrame({
        "value": pd.Series(values, dtype="float64")
    })

    with pytest.raises(ValueError):
        detect_outliers(df, "value")


# ============================================================
# CORRELATION ANALYSIS
# ============================================================

@pytest.mark.parametrize("a, b, expected", [
    ([1, 2, 3], [2, 4, 6], 1.0),
    ([1, 2, 3], [6, 4, 2], -1.0),
    ([-1, 0, 1], [1, 0, 1], 0.0),
    ([1, 2], [10, 20], 1.0),
    ([1, 2, 3], [1, 2, 3], 1.0)
])
def test_correlation_values(a, b, expected):

    df = pd.DataFrame({"a": a, "b": b})

    result = correlation_analysis(df, "a", "b")

    assert result["correlation"] == pytest.approx(expected)
    assert result["observations"] == len(a)


def test_pairwise_missing_values():

    df = pd.DataFrame({
        "a": [1, 2, np.nan, 4, 5],
        "b": [2, 4, 6, np.nan, 10]
    })

    result = correlation_analysis(df, "a", "b")

    assert result["observations"] == 3
    assert result["correlation"] == pytest.approx(1.0)


def test_correlation_with_infinity():

    df = pd.DataFrame({
        "a": [1, 2, np.inf, 4],
        "b": [2, 4, 6, 8]
    })

    result = correlation_analysis(df, "a", "b")

    assert result["observations"] == 3
    assert result["correlation"] == pytest.approx(1.0)


def test_constant_correlation():

    df = pd.DataFrame({
        "a": [1, 1, 1],
        "b": [1, 2, 3]
    })

    result = correlation_analysis(df, "a", "b")

    assert result["correlation"] is None
    assert result["interpretation"] == "Undefined correlation"


@pytest.mark.parametrize("a, b", [
    ([1], [2]),
    ([np.nan, 1], [2, np.nan]),
    ([1, np.inf], [2, 3])
])
def test_insufficient_correlation_data(a, b):

    df = pd.DataFrame({"a": a, "b": b})

    with pytest.raises(ValueError):
        correlation_analysis(df, "a", "b")


# ============================================================
# CATEGORY FREQUENCY
# ============================================================

def test_category_counts():

    df = pd.DataFrame({
        "category": ["A", "A", "A", "B", "B", None]
    })

    result = category_frequency(df, "category")

    assert result["unique_values"] == 2
    assert result["missing"] == 1

    assert result["results"][0] == {
        "value": "A",
        "count": 3,
        "percentage": 60.0
    }

    assert result["results"][1] == {
        "value": "B",
        "count": 2,
        "percentage": 40.0
    }


@pytest.mark.parametrize("values", [
    ["A", "a", " A "],
    ["東京", "Hyderabad", "München"],
    ["", " ", "  "],
    ["😀", "🚀", "🌍"]
])
def test_preserve_category_labels(values):

    df = pd.DataFrame({"category": values})

    result = category_frequency(df, "category")

    returned = {
        item["value"]
        for item in result["results"]
    }

    assert returned == set(values)


def test_numeric_categories():

    df = pd.DataFrame({"category": [1, 1, 2]})

    result = category_frequency(df, "category")

    assert result["results"][0]["value"] == "1"
    assert result["results"][0]["count"] == 2


def test_empty_categories():

    df = pd.DataFrame({"category": [None, None]})

    result = category_frequency(df, "category")

    assert result["unique_values"] == 0
    assert result["missing"] == 2
    assert result["results"] == []


@pytest.mark.parametrize("limit", [1, 5, 10, 100])
def test_category_limit(limit):

    df = pd.DataFrame({
        "category": [f"category_{i}" for i in range(150)]
    })

    result = category_frequency(df, "category", limit)

    assert len(result["results"]) == limit
    assert result["unique_values"] == 150


@pytest.mark.parametrize("limit", [
    -1, 0, 101, 1000, 1.5, "10", None
])
def test_invalid_category_limit(limit):

    df = pd.DataFrame({"category": ["A", "B"]})

    with pytest.raises(ValueError):
        category_frequency(df, "category", limit)


# ============================================================
# DATA INTEGRITY
# ============================================================

def test_analytical_tools_do_not_modify_dataset():

    df = pd.DataFrame({
        "a": [1, 2, 3, 4, 100],
        "b": [2, 4, 6, 8, 10],
        "category": ["A", "B", "A", None, "C"]
    })

    original = df.copy(deep=True)

    dataset_summary(df)
    missing_values(df)
    descriptive_statistics(df, "a")
    detect_outliers(df, "a")
    correlation_analysis(df, "a", "b")
    category_frequency(df, "category")

    pd.testing.assert_frame_equal(df, original)


# ============================================================
# KNOWN WEAKNESSES - HARDENING TESTS
# ============================================================

def test_boolean_limit_should_be_rejected():

    df = pd.DataFrame({"category": ["A", "B"]})

    with pytest.raises(ValueError):
        category_frequency(df, "category", True)


def test_numeric_identifier_should_be_rejected():

    df = pd.DataFrame({"product_id": [1, 2, 3]})

    with pytest.raises(ValueError):
        descriptive_statistics(df, "product_id")


def test_duplicate_column_names_should_be_rejected():

    df = pd.DataFrame(
        [[1, 2], [3, 4]],
        columns=["value", "value"]
    )

    with pytest.raises(ValueError):
        descriptive_statistics(df, "value")
