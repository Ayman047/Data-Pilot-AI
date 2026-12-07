
import operator

import numpy as np
import pandas as pd
import pytest

from analysis.sql_tools import (
    grouped_aggregation,
    top_records,
    bottom_records,
    filter_records,
    distinct_values,
    execute_readonly_sql,
    validate_limit,
    quote_identifier
)


# ============================================================
# SYNTHETIC DATASET
# ============================================================

@pytest.fixture
def df():

    return pd.DataFrame({
        "product_id": [1, 2, 3, 4, 5, 6, 7, 8],
        "category": ["A", "A", "B", "B", "C", "C", None, "A"],
        "price": [10, 20, 30, 40, -5, 0, 100, None],
        "quantity": [1, 2, 3, 4, 5, 6, 7, 8],
        "region": ["East", "West", "East", "West",
                   "East", "West", "East", "West"]
    })


# ============================================================
# LIMIT VALIDATION
# ============================================================

@pytest.mark.parametrize("limit", [
    1, 10, 100, 999, 1000
])
def test_valid_limits(limit):

    validate_limit(limit)


@pytest.mark.parametrize("limit", [
    -100, -1, 0, 1001, 1000000,
    1.5, "10", True, False, None, [], {}
])
def test_invalid_limits(limit):

    with pytest.raises(ValueError):
        validate_limit(limit)


# ============================================================
# GROUPED AGGREGATION
# ============================================================

@pytest.mark.parametrize("aggregation, expected", [
    ("sum", {"A": 30, "B": 70, "C": -5}),
    ("avg", {"A": 15, "B": 35, "C": -2.5}),
    ("min", {"A": 10, "B": 30, "C": -5}),
    ("max", {"A": 20, "B": 40, "C": 0}),
    ("count", {"A": 2, "B": 2, "C": 2}),
    ("median", {"A": 15, "B": 35, "C": -2.5})
])
def test_grouped_aggregations(df, aggregation, expected):

    result = grouped_aggregation(
        df, "category", "price", aggregation
    )

    actual = {
        row["group_value"]: row["result"]
        for row in result["rows"]
    }

    assert actual == expected


def test_grouped_order(df):

    result = grouped_aggregation(
        df, "category", "price", "avg"
    )

    assert [
        row["group_value"]
        for row in result["rows"]
    ] == ["B", "A", "C"]


def test_grouped_limit(df):

    result = grouped_aggregation(
        df, "category", "price", "avg", limit=1
    )

    assert result["row_count"] == 1
    assert result["rows"][0]["group_value"] == "B"


def test_grouped_count_text(df):

    result = grouped_aggregation(
        df, "category", "region", "count"
    )

    actual = {
        row["group_value"]: row["result"]
        for row in result["rows"]
    }

    assert actual == {"A": 3, "B": 2, "C": 2}


@pytest.mark.parametrize("aggregation", [
    "AVG", "SUM", "Median"
])
def test_case_insensitive_aggregation(df, aggregation):

    result = grouped_aggregation(
        df, "category", "price", aggregation
    )

    assert result["aggregation"] == aggregation.lower()


@pytest.mark.parametrize("aggregation", [
    "invalid", "variance", "DROP TABLE", ""
])
def test_unsupported_aggregation(df, aggregation):

    with pytest.raises(ValueError):

        grouped_aggregation(
            df, "category", "price", aggregation
        )


@pytest.mark.parametrize("aggregation", [
    None, 123, True, [], {}
])
def test_invalid_aggregation_type(df, aggregation):

    with pytest.raises(ValueError):

        grouped_aggregation(
            df, "category", "price", aggregation
        )


@pytest.mark.parametrize("column", [
    "category", "region", "product_id", "unknown"
])
def test_invalid_numeric_aggregation(df, column):

    with pytest.raises(ValueError):

        grouped_aggregation(
            df, "category", column, "avg"
        )


def test_grouped_missing_values():

    data = pd.DataFrame({
        "group": ["A", "A", "B", "B"],
        "value": [None, None, 10, 20]
    })

    result = grouped_aggregation(
        data, "group", "value", "avg"
    )

    actual = {
        row["group_value"]: row["result"]
        for row in result["rows"]
    }

    assert actual == {"A": None, "B": 15}


def test_grouped_preserves_categories():

    data = pd.DataFrame({
        "group": ["A", "a", " A ", "東京", "München"],
        "value": [1, 2, 3, 4, 5]
    })

    result = grouped_aggregation(
        data, "group", "value", "sum"
    )

    actual = {
        row["group_value"]: row["result"]
        for row in result["rows"]
    }

    assert actual == {
        "A": 1,
        "a": 2,
        " A ": 3,
        "東京": 4,
        "München": 5
    }


def test_grouped_ties():

    data = pd.DataFrame({
        "group": ["B", "A", "C"],
        "value": [10, 10, 10]
    })

    result = grouped_aggregation(
        data, "group", "value", "sum"
    )

    assert [
        row["group_value"]
        for row in result["rows"]
    ] == ["A", "B", "C"]


# ============================================================
# TOP AND BOTTOM RECORDS
# ============================================================

@pytest.mark.parametrize("function, expected", [
    (top_records, [100, 40, 30]),
    (bottom_records, [-5, 0, 10])
])
def test_ranked_records(df, function, expected):

    result = function(df, "price", limit=3)

    assert [
        row["price"]
        for row in result["rows"]
    ] == expected


@pytest.mark.parametrize("function", [
    top_records, bottom_records
])
@pytest.mark.parametrize("limit", [
    1, 3, 7, 1000
])
def test_ranking_limits(df, function, limit):

    result = function(df, "price", limit=limit)

    assert result["row_count"] == min(limit, 7)

    assert all(
        row["price"] is not None
        for row in result["rows"]
    )


@pytest.mark.parametrize("function", [
    top_records, bottom_records
])
@pytest.mark.parametrize("column", [
    "category", "product_id", "unknown"
])
def test_invalid_ranking_columns(df, function, column):

    with pytest.raises(ValueError):

        function(df, column)


@pytest.mark.parametrize("function", [
    top_records, bottom_records
])
def test_ranking_duplicate_values(function):

    data = pd.DataFrame({
        "value": [5, 5, 5, 5]
    })

    result = function(data, "value", limit=3)

    assert result["row_count"] == 3

    assert [
        row["value"]
        for row in result["rows"]
    ] == [5, 5, 5]


@pytest.mark.parametrize("function", [
    top_records, bottom_records
])
def test_ranking_all_missing(function):

    data = pd.DataFrame({
        "value": pd.Series(
            [np.nan, np.nan],
            dtype="float64"
        )
    })

    result = function(data, "value")

    assert result["row_count"] == 0
    assert result["rows"] == []


# ============================================================
# FILTERING - ALL SIX OPERATORS
# ============================================================

COMPARISONS = {
    "=": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    "<": operator.lt,
    ">=": operator.ge,
    "<=": operator.le
}


@pytest.mark.parametrize("symbol", [
    "=", "!=", ">", "<", ">=", "<="
])
@pytest.mark.parametrize("threshold", [
    -10, -5, 0, 10, 20.5, 100, 1000
])
def test_numeric_filtering(df, symbol, threshold):

    comparison = COMPARISONS[symbol]

    expected = sorted(
        value
        for value in df["price"].dropna().tolist()
        if comparison(value, threshold)
    )

    result = filter_records(
        df, "price", symbol, threshold
    )

    actual = sorted(
        row["price"]
        for row in result["rows"]
    )

    assert actual == expected
    assert result["row_count"] == len(expected)
    assert result["operator"] == symbol


@pytest.mark.parametrize("value, expected", [
    ("A", 3),
    ("B", 2),
    ("C", 2),
    ("a", 0),
    ("unknown", 0)
])
def test_text_filtering(df, value, expected):

    result = filter_records(
        df, "category", "=", value
    )

    assert result["row_count"] == expected


def test_filter_identifier(df):

    result = filter_records(
        df, "product_id", "=", 3
    )

    assert result["row_count"] == 1
    assert result["rows"][0]["product_id"] == 3


def test_boolean_filter():

    data = pd.DataFrame({
        "active": [True, False, True, None]
    })

    result = filter_records(
        data, "active", "=", True
    )

    assert result["row_count"] == 2


def test_date_filter():

    data = pd.DataFrame({
        "date": pd.to_datetime([
            "2025-01-01",
            "2025-02-01",
            "2025-03-01"
        ])
    })

    result = filter_records(
        data, "date", ">=", "2025-02-01"
    )

    assert result["row_count"] == 2


def test_filter_limit(df):

    result = filter_records(
        df, "quantity", ">", 0, limit=2
    )

    assert result["row_count"] == 2


def test_filter_preserves_duplicates():

    data = pd.DataFrame({
        "value": [1, 1, 2, 2, 3]
    })

    result = filter_records(
        data, "value", "=", 2
    )

    assert result["row_count"] == 2


@pytest.mark.parametrize("symbol", [
    "==", "<>", "LIKE", "IN", "BETWEEN", "", None
])
def test_invalid_filter_operators(df, symbol):

    with pytest.raises(ValueError):

        filter_records(
            df, "price", symbol, 10
        )


def test_filter_null_value(df):

    with pytest.raises(ValueError):

        filter_records(
            df, "price", "=", None
        )


def test_filter_missing_column(df):

    with pytest.raises(ValueError):

        filter_records(
            df, "unknown", "=", 10
        )


# ============================================================
# DISTINCT VALUES
# ============================================================

def test_distinct_categories(df):

    result = distinct_values(df, "category")

    assert result["unique_count"] == 3

    assert [
        row["value"]
        for row in result["rows"]
    ] == ["A", "B", "C"]


def test_distinct_numeric_values(df):

    result = distinct_values(df, "price")

    assert [
        row["value"]
        for row in result["rows"]
    ] == [-5, 0, 10, 20, 30, 40, 100]


@pytest.mark.parametrize("limit", [1, 2, 3, 100])
def test_distinct_limit(df, limit):

    result = distinct_values(
        df, "category", limit
    )

    assert result["unique_count"] == 3
    assert result["row_count"] == min(limit, 3)


def test_distinct_all_missing():

    data = pd.DataFrame({
        "value": [None, None]
    })

    result = distinct_values(data, "value")

    assert result["unique_count"] == 0
    assert result["rows"] == []


def test_distinct_preserves_whitespace():

    data = pd.DataFrame({
        "value": ["A", "a", " A ", "A"]
    })

    result = distinct_values(data, "value")

    assert result["unique_count"] == 3

    assert {
        row["value"]
        for row in result["rows"]
    } == {"A", "a", " A "}


# ============================================================
# SQL IDENTIFIER SAFETY
# ============================================================

@pytest.mark.parametrize("column, expected", [
    ("price", '"price"'),
    ("total price", '"total price"'),
    ('a"b', '"a""b"'),
    ("SELECT", '"SELECT"'),
    ("東京", '"東京"')
])
def test_identifier_quoting(column, expected):

    assert quote_identifier(column) == expected


@pytest.mark.parametrize("column", [
    "total price",
    'a"b',
    "SELECT",
    "東京",
    "value; DROP TABLE dataset"
])
def test_unusual_column_names(column):

    data = pd.DataFrame({
        column: [10, 20, 30]
    })

    result = filter_records(
        data, column, ">", 10
    )

    assert result["row_count"] == 2


def test_filter_sql_injection(df):

    result = filter_records(
        df,
        "category",
        "=",
        "' OR 1=1 --"
    )

    assert result["row_count"] == 0


def test_injection_column_rejected(df):

    with pytest.raises(ValueError):

        filter_records(
            df,
            "price; DROP TABLE dataset",
            ">",
            10
        )


# ============================================================
# READ-ONLY SQL
# ============================================================

@pytest.mark.parametrize("query, expected", [
    ("SELECT COUNT(*) AS total FROM dataset", 8),
    ("SELECT SUM(quantity) AS total FROM dataset", 36),
    ("SELECT MAX(price) AS total FROM dataset", 100),
    ("SELECT MIN(price) AS total FROM dataset", -5),
    ("SELECT AVG(price) AS total FROM dataset", 195 / 7)
])
def test_readonly_sql_aggregations(df, query, expected):

    result = execute_readonly_sql(df, query)

    assert result["row_count"] == 1

    assert result["rows"][0]["total"] == pytest.approx(
        expected
    )


def test_readonly_sql_cte(df):

    query = """
        WITH filtered AS (
            SELECT * FROM dataset
            WHERE quantity > 4
        )
        SELECT COUNT(*) AS total FROM filtered
    """

    result = execute_readonly_sql(df, query)

    assert result["rows"][0]["total"] == 4


def test_readonly_sql_truncation(df):

    result = execute_readonly_sql(
        df,
        "SELECT * FROM dataset",
        limit=3
    )

    assert result["row_count"] == 3
    assert result["truncated"] is True


def test_readonly_sql_not_truncated(df):

    result = execute_readonly_sql(
        df,
        "SELECT * FROM dataset",
        limit=8
    )

    assert result["row_count"] == 8
    assert result["truncated"] is False


@pytest.mark.parametrize("query", [
    "DROP TABLE dataset",
    "DELETE FROM dataset",
    "UPDATE dataset SET price = 0",
    "INSERT INTO dataset VALUES (1)",
    "CREATE TABLE test (x INTEGER)",
    "ALTER TABLE dataset ADD COLUMN x INTEGER",
    "SELECT 1; SELECT 2",
    "SELECT * FROM dataset; DROP TABLE dataset",
    "ATTACH 'test.db' AS external_db",
    "COPY dataset TO 'output.csv'",
    "",
    " ",
    None,
    123,
    "INVALID SQL"
])
def test_reject_unsafe_or_invalid_sql(df, query):

    with pytest.raises(ValueError):

        execute_readonly_sql(df, query)


def test_query_length_limit(df):

    query = "SELECT 1 " + " " * 10001 + "AS value"

    with pytest.raises(ValueError):

        execute_readonly_sql(df, query)


def test_external_file_access_blocked(df, tmp_path):

    path = tmp_path / "private.csv"

    path.write_text(
        "secret\n123\n",
        encoding="utf-8"
    )

    query = (
        "SELECT * FROM read_csv_auto("
        f"'{path.as_posix()}')"
    )

    with pytest.raises(ValueError):

        execute_readonly_sql(df, query)


# ============================================================
# DATA INTEGRITY
# ============================================================

def test_sql_tools_do_not_modify_dataset(df):

    original = df.copy(deep=True)

    grouped_aggregation(df, "category", "price")
    top_records(df, "price")
    bottom_records(df, "price")
    filter_records(df, "price", ">", 10)
    distinct_values(df, "category")
    execute_readonly_sql(df, "SELECT * FROM dataset")

    pd.testing.assert_frame_equal(df, original)


# ============================================================
# HARDENING TESTS
# ============================================================

@pytest.mark.parametrize("function", [
    top_records, bottom_records
])
def test_ranking_excludes_infinity(function):

    data = pd.DataFrame({
        "value": [1, 2, np.inf, -np.inf]
    })

    result = function(data, "value")

    assert result["row_count"] == 2

    assert {
        row["value"]
        for row in result["rows"]
    } == {1, 2}


def test_grouped_excludes_infinity():

    data = pd.DataFrame({
        "group": ["A", "A", "A"],
        "value": [10, 20, np.inf]
    })

    result = grouped_aggregation(
        data, "group", "value", "avg"
    )

    assert result["rows"][0]["result"] == 15
