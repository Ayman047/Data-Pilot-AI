
import json
import math
import pandas as pd

from pathlib import Path

from analysis.pandas_tools import (
    dataset_summary,
    missing_values,
    descriptive_statistics,
    detect_outliers,
    correlation_analysis,
    category_frequency
)


# ============================================================================
# LOAD TEST DATASET
# ============================================================================

path = (
    Path(__file__).resolve().parent
    / "test datasets"
    / "dirty_test.csv"
)

df = pd.read_csv(path)

print("\n" + "=" * 60)
print("DATAPILOT AI - ANALYTICAL ENGINE TEST")
print("=" * 60)

print(f"\nDataset: {path.name}")
print(f"Rows: {len(df)}")
print(f"Columns: {len(df.columns)}")


def display(result):

    print(json.dumps(
        result,
        indent=4,
        allow_nan=False
    ))


# ============================================================================
# TEST 1 - DATASET SUMMARY
# ============================================================================

print("\nTEST 1 - DATASET SUMMARY")

result = dataset_summary(df)

assert result["rows"] == 10
assert result["columns"] == 6
assert result["duplicates"] == 1
assert result["missingTotal"] == 3

print("PASSED")


# ============================================================================
# TEST 2 - MISSING VALUES
# ============================================================================

print("\nTEST 2 - MISSING VALUES")

result = missing_values(df)

assert result["total_missing"] == 3
assert result["affected_columns"] == 2
assert result["missing_percentage"] == 5.0

display(result)

print("PASSED")


# ============================================================================
# TEST 3 - DESCRIPTIVE STATISTICS
# ============================================================================

print("\nTEST 3 - DESCRIPTIVE STATISTICS")

result = descriptive_statistics(df, "salary")

assert result["count"] == 10
assert result["min"] == 30000
assert result["max"] == 900000
assert result["mean"] == 121500
assert result["median"] == 35500
assert result["sum"] == 1215000

display(result)

print("PASSED")


# ============================================================================
# TEST 4 - OUTLIER DETECTION
# ============================================================================

print("\nTEST 4 - OUTLIER DETECTION")

age_result = detect_outliers(df, "age")
salary_result = detect_outliers(df, "salary")

assert age_result["outlier_count"] == 1
assert age_result["outlier_values"] == [150.0]

assert salary_result["outlier_count"] == 1
assert salary_result["outlier_values"] == [900000.0]

display(age_result)
display(salary_result)

print("PASSED")


# ============================================================================
# TEST 5 - CORRELATION
# ============================================================================

print("\nTEST 5 - CORRELATION")

result = correlation_analysis(
    df,
    "age",
    "salary"
)

expected = df["age"].corr(df["salary"])

assert result["observations"] == 9

assert math.isclose(
    result["correlation"],
    expected,
    abs_tol=0.0001
)

display(result)

print("PASSED")


# ============================================================================
# TEST 6 - CATEGORY FREQUENCY
# ============================================================================

print("\nTEST 6 - CATEGORY FREQUENCY")

result = category_frequency(df, "city")

assert result["unique_values"] == 6
assert result["missing"] == 2

counts = {
    item["value"]: item["count"]
    for item in result["results"]
}

assert counts["Mumbai"] == 2
assert counts["Chennai"] == 2
assert counts["Hyderabad"] == 1
assert counts["hyderabad"] == 1
assert counts["Delhi"] == 1
assert counts[" Delhi "] == 1

display(result)

print("PASSED")


# ============================================================================
# TEST 7 - INVALID COLUMN
# ============================================================================

print("\nTEST 7 - INVALID COLUMN")

try:

    descriptive_statistics(df, "invalid_column")

except ValueError as error:

    print(f"Correctly rejected: {error}")

else:

    raise AssertionError(
        "Invalid column was not rejected"
    )

print("PASSED")


# ============================================================================
# TEST 8 - NON-NUMERIC COLUMN
# ============================================================================

print("\nTEST 8 - NON-NUMERIC COLUMN")

try:

    descriptive_statistics(df, "city")

except ValueError as error:

    print(f"Correctly rejected: {error}")

else:

    raise AssertionError(
        "Non-numeric column was not rejected"
    )

print("PASSED")


# ============================================================================
# FINAL RESULT
# ============================================================================

print("\n" + "=" * 60)
print("ALL 8 ANALYTICAL TESTS PASSED")
print("=" * 60)
