
import json

from urllib.request import Request, urlopen
from urllib.error import HTTPError


BASE_URL = "http://localhost:8000"

DATASET_ID = "2c33ac1a-fe86-4d61-b1f4-58f0e33973aa"

ANALYSIS_URL = f"/api/datasets/{DATASET_ID}/analysis"


def request(path, body=None):

    data = None

    if body is not None:
        data = json.dumps(body).encode("utf-8")

    req = Request(
        BASE_URL + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST" if body is not None else "GET"
    )

    try:

        with urlopen(req, timeout=60) as response:

            return (
                response.status,
                json.loads(response.read())
            )

    except HTTPError as error:

        return (
            error.code,
            json.loads(error.read())
        )


def analyse(tool, parameters=None, expected_status=200):

    status, response = request(
        ANALYSIS_URL,
        {
            "tool": tool,
            "parameters": parameters or {}
        }
    )

    assert status == expected_status, (
        f"{tool}: Expected {expected_status}, "
        f"received {status}: {response}"
    )

    if expected_status == 200:

        assert response["status"] == "success"
        assert response["tool"] == tool
        assert response["dataset_id"] == DATASET_ID

    return response


print("\n" + "=" * 60)
print("DATAPILOT AI - API INTEGRATION TEST")
print("=" * 60)


# TEST 1 - HEALTH CHECK

status, response = request("/api/health")

assert status == 200
assert response["status"] == "running"

print("TEST 1 - Health check: PASSED")


# TEST 2 - TOOL REGISTRY

status, response = request("/api/analysis/tools")

assert status == 200
assert response["count"] == 11

assert "execute_readonly_sql" not in [
    tool["name"] for tool in response["tools"]
]

print("TEST 2 - Tool registry: PASSED")


# TEST 3 - DATASET RETRIEVAL

status, response = request(
    f"/api/datasets/{DATASET_ID}"
)

assert status == 200
assert response["name"] == "dirty_test.csv"

print("TEST 3 - Dataset retrieval: PASSED")


# TEST 4 - DATASET SUMMARY

result = analyse("dataset_summary")["result"]

assert result["rows"] == 10
assert result["columns"] == 6
assert result["duplicates"] == 1

print("TEST 4 - Dataset summary: PASSED")


# TEST 5 - MISSING VALUES

result = analyse("missing_values")["result"]

assert result["total_missing"] == 3
assert result["missing_percentage"] == 5

print("TEST 5 - Missing values: PASSED")


# TEST 6 - DESCRIPTIVE STATISTICS

result = analyse(
    "descriptive_statistics",
    {"column": "salary"}
)["result"]

assert result["mean"] == 121500
assert result["median"] == 35500

print("TEST 6 - Descriptive statistics: PASSED")


# TEST 7 - OUTLIER DETECTION

result = analyse(
    "detect_outliers",
    {"column": "age"}
)["result"]

assert result["outlier_count"] == 1
assert result["outlier_values"] == [150.0]

print("TEST 7 - Outlier detection: PASSED")


# TEST 8 - CORRELATION

result = analyse(
    "correlation_analysis",
    {
        "column_a": "age",
        "column_b": "salary"
    }
)["result"]

assert result["correlation"] == 0.9993
assert result["observations"] == 9

print("TEST 8 - Correlation: PASSED")


# TEST 9 - CATEGORY FREQUENCY

result = analyse(
    "category_frequency",
    {"column": "city"}
)["result"]

assert result["unique_values"] == 6
assert result["missing"] == 2

print("TEST 9 - Category frequency: PASSED")


# TEST 10 - GROUPED AGGREGATION

result = analyse(
    "grouped_aggregation",
    {
        "group_column": "city",
        "value_column": "salary",
        "aggregation": "avg"
    }
)["result"]

assert result["rows"][0]["group_value"] == "Chennai"
assert result["rows"][0]["result"] == 468000

print("TEST 10 - Grouped aggregation: PASSED")


# TEST 11 - TOP RECORDS

result = analyse(
    "top_records",
    {
        "column": "salary",
        "limit": 3
    }
)["result"]

assert [
    row["salary"] for row in result["rows"]
] == [900000, 42000, 40000]

print("TEST 11 - Top records: PASSED")


# TEST 12 - BOTTOM RECORDS

result = analyse(
    "bottom_records",
    {
        "column": "salary",
        "limit": 3
    }
)["result"]

assert [
    row["salary"] for row in result["rows"]
] == [30000, 31000, 31000]

print("TEST 12 - Bottom records: PASSED")


# TEST 13 - CONDITIONAL FILTERING

result = analyse(
    "filter_records",
    {
        "column": "salary",
        "operator": ">",
        "value": 40000
    }
)["result"]

assert result["row_count"] == 2

print("TEST 13 - Conditional filtering: PASSED")


# TEST 14 - DISTINCT VALUES

result = analyse(
    "distinct_values",
    {"column": "city"}
)["result"]

assert result["unique_count"] == 6

print("TEST 14 - Distinct values: PASSED")


# TEST 15 - UNKNOWN TOOL

analyse(
    "fake_tool",
    expected_status=400
)

print("TEST 15 - Unknown tool rejected: PASSED")


# TEST 16 - INVALID COLUMN

analyse(
    "descriptive_statistics",
    {"column": "invalid_column"},
    expected_status=400
)

print("TEST 16 - Invalid column rejected: PASSED")


# TEST 17 - MISSING PARAMETER

analyse(
    "descriptive_statistics",
    expected_status=400
)

print("TEST 17 - Missing parameter rejected: PASSED")


# TEST 18 - RESTRICTED SQL

analyse(
    "execute_readonly_sql",
    {"query": "SELECT * FROM dataset"},
    expected_status=400
)

print("TEST 18 - Direct SQL rejected: PASSED")


# TEST 19 - INVALID REQUEST BODY

status, response = request(
    ANALYSIS_URL,
    {"parameters": {}}
)

assert status == 422

print("TEST 19 - Invalid request body: PASSED")


# TEST 20 - INVALID DATASET ID

status, response = request(
    "/api/datasets/invalid-id/analysis",
    {"tool": "missing_values"}
)

assert status == 400

print("TEST 20 - Invalid dataset ID: PASSED")


# TEST 21 - NONEXISTENT DATASET

status, response = request(
    "/api/datasets/"
    "00000000-0000-0000-0000-000000000000/analysis",
    {"tool": "missing_values"}
)

assert status == 404

print("TEST 21 - Nonexistent dataset: PASSED")


print("\n" + "=" * 60)
print("ALL 21 API INTEGRATION TESTS PASSED")
print("=" * 60)
