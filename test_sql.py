
import json
import pandas as pd

from pathlib import Path

from analysis.sql_tools import (
    grouped_aggregation,
    top_records,
    bottom_records,
    filter_records,
    distinct_values,
    execute_readonly_sql
)


# ============================================================================
# LOAD DATASET
# ============================================================================

path = (
    Path(__file__).resolve().parent
    / "test datasets"
    / "dirty_test.csv"
)

df = pd.read_csv(path)

print("\n" + "=" * 60)
print("DATAPILOT AI - DUCKDB ENGINE TEST")
print("=" * 60)

print(f"Dataset: {path.name}")
print(f"Rows: {len(df)}")
print(f"Columns: {len(df.columns)}")


def display(result):

    print(json.dumps(
        result,
        indent=4,
        allow_nan=False
    ))


def expect_rejection(function, *args, **kwargs):

    try:

        function(*args, **kwargs)

    except ValueError as error:

        print(f"Correctly rejected: {error}")

    else:

        raise AssertionError(
            "Invalid operation was not rejected"
        )


# ============================================================================
# TEST 1 - GROUPED AGGREGATION
# ============================================================================

print("\nTEST 1 - GROUPED AGGREGATION")

result = grouped_aggregation(
    df,
    "city",
    "salary",
    "avg"
)

assert result["row_count"] == 6

assert result["rows"][0]["group_value"] == "Chennai"
assert result["rows"][0]["result"] == 468000

display(result)

print("PASSED")


# ============================================================================
# TEST 2 - TOP RECORDS
# ============================================================================

print("\nTEST 2 - TOP RECORDS")

result = top_records(df, "salary", 3)

assert result["row_count"] == 3

assert [
    row["salary"] for row in result["rows"]
] == [900000, 42000, 40000]

assert result["rows"][0]["name"] == "Henry"

display(result)

print("PASSED")


# ============================================================================
# TEST 3 - BOTTOM RECORDS
# ============================================================================

print("\nTEST 3 - BOTTOM RECORDS")

result = bottom_records(df, "salary", 3)

assert result["row_count"] == 3

assert [
    row["salary"] for row in result["rows"]
] == [30000, 31000, 31000]

display(result)

print("PASSED")


# ============================================================================
# TEST 4 - NUMERIC FILTER
# ============================================================================

print("\nTEST 4 - NUMERIC FILTER")

result = filter_records(
    df,
    "salary",
    ">",
    40000
)

assert result["row_count"] == 2

assert {
    row["name"] for row in result["rows"]
} == {"Frank", "Henry"}

display(result)

print("PASSED")


# ============================================================================
# TEST 5 - TEXT FILTER
# ============================================================================

print("\nTEST 5 - TEXT FILTER")

result = filter_records(
    df,
    "city",
    "=",
    "Mumbai"
)

assert result["row_count"] == 2

assert {
    row["name"] for row in result["rows"]
} == {"Alice", "Emma"}

display(result)

print("PASSED")


# ============================================================================
# TEST 6 - DISTINCT VALUES
# ============================================================================

print("\nTEST 6 - DISTINCT VALUES")

result = distinct_values(df, "city")

assert result["unique_count"] == 6
assert result["row_count"] == 6

display(result)

print("PASSED")


# ============================================================================
# TEST 7 - READ-ONLY SQL
# ============================================================================

print("\nTEST 7 - READ-ONLY SQL")

result = execute_readonly_sql(
    df,
    """
    SELECT
        COUNT(*) AS total,
        AVG(salary) AS average_salary
    FROM dataset
    """
)

assert result["rows"][0]["total"] == 10

assert (
    result["rows"][0]["average_salary"]
    == 121500
)

display(result)

print("PASSED")


# ============================================================================
# TEST 8 - COMMON TABLE EXPRESSION
# ============================================================================

print("\nTEST 8 - COMMON TABLE EXPRESSION")

result = execute_readonly_sql(
    df,
    """
    WITH high_salary AS (
        SELECT *
        FROM dataset
        WHERE salary > 40000
    )
    SELECT COUNT(*) AS total
    FROM high_salary
    """
)

assert result["rows"][0]["total"] == 2

display(result)

print("PASSED")


# ============================================================================
# TEST 9 - RESULT LIMIT
# ============================================================================

print("\nTEST 9 - RESULT LIMIT")

result = execute_readonly_sql(
    df,
    "SELECT * FROM dataset",
    limit=3
)

assert result["row_count"] == 3
assert result["truncated"] is True

print("PASSED")


# ============================================================================
# TEST 10 - REJECT DESTRUCTIVE SQL
# ============================================================================

print("\nTEST 10 - DESTRUCTIVE SQL")

for query in [
    "DROP TABLE dataset",
    "DELETE FROM dataset",
    "UPDATE dataset SET salary = 0",
    "CREATE TABLE unwanted (id INTEGER)"
]:

    expect_rejection(
        execute_readonly_sql,
        df,
        query
    )

print("PASSED")


# ============================================================================
# TEST 11 - REJECT MULTIPLE STATEMENTS
# ============================================================================

print("\nTEST 11 - MULTIPLE STATEMENTS")

expect_rejection(
    execute_readonly_sql,
    df,
    "SELECT * FROM dataset; SELECT 1;"
)

print("PASSED")


# ============================================================================
# TEST 12 - REJECT EXTERNAL FILE ACCESS
# ============================================================================

print("\nTEST 12 - EXTERNAL FILE ACCESS")

external_path = path.resolve().as_posix()
external_path = external_path.replace("'", "''")

expect_rejection(
    execute_readonly_sql,
    df,
    f"SELECT * FROM read_csv_auto('{external_path}')"
)

print("PASSED")


# ============================================================================
# TEST 13 - INVALID COLUMN
# ============================================================================

print("\nTEST 13 - INVALID COLUMN")

expect_rejection(
    top_records,
    df,
    "invalid_column"
)

print("PASSED")


# ============================================================================
# TEST 14 - INVALID OPERATOR
# ============================================================================

print("\nTEST 14 - INVALID OPERATOR")

expect_rejection(
    filter_records,
    df,
    "salary",
    "INVALID",
    40000
)

print("PASSED")


# ============================================================================
# TEST 15 - INVALID LIMIT
# ============================================================================

print("\nTEST 15 - INVALID LIMIT")

expect_rejection(
    top_records,
    df,
    "salary",
    1001
)

print("PASSED")


# ============================================================================
# TEST 16 - PARAMETERIZED FILTER
# ============================================================================

print("\nTEST 16 - PARAMETERIZED FILTER")

result = filter_records(
    df,
    "city",
    "=",
    "Mumbai' OR 1=1 --"
)

assert result["row_count"] == 0

print("PASSED")


# ============================================================================
# FINAL RESULT
# ============================================================================

print("\n" + "=" * 60)
print("ALL 16 DUCKDB TESTS PASSED")
print("=" * 60)
