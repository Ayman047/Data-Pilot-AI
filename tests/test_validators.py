
import pytest

from backend.agent.validators import (
    validate_column,
    detect_comparison_operator,
    validate_filter_arguments,
    validate_tool_arguments
)


# ============================================================
# SYNTHETIC DATASET SCHEMA
# ============================================================

@pytest.fixture
def schema():

    return [
        {"name": "price", "type": "number", "role": "feature"},
        {"name": "quantity", "type": "number", "role": "feature"},
        {"name": "temperature", "type": "number", "role": "feature"},
        {"name": "category", "type": "text", "role": "feature"},
        {"name": "region", "type": "text", "role": "feature"},
        {"name": "product_id", "type": "text", "role": "identifier"},
        {"name": "serial_number", "type": "number", "role": "identifier"},
        {"name": "created_at", "type": "date", "role": "feature"}
    ]


@pytest.fixture
def context(schema):

    return {"schema": schema}


# ============================================================
# COLUMN VALIDATION
# ============================================================

@pytest.mark.parametrize("column", [
    "price",
    "quantity",
    "temperature",
    "category",
    "region",
    "product_id",
    "serial_number",
    "created_at"
])
def test_existing_columns(schema, column):

    assert validate_column(column, schema) == column


@pytest.mark.parametrize("column, expected", [
    ("PRICE", "price"),
    ("Price", "price"),
    ("CATEGORY", "category"),
    ("Created_At", "created_at")
])
def test_case_insensitive_columns(schema, column, expected):

    assert validate_column(column, schema) == expected


@pytest.mark.parametrize("column", [
    "revenue",
    "unknown",
    "",
    " ",
    "nonexistent"
])
def test_missing_columns(schema, column):

    with pytest.raises(ValueError):
        validate_column(column, schema)


@pytest.mark.parametrize("column", [
    None,
    123,
    True,
    [],
    {}
])
def test_invalid_column_types(schema, column):

    with pytest.raises(ValueError):
        validate_column(column, schema)


def test_ambiguous_column():

    schema = [
        {"name": "Price", "type": "number"},
        {"name": "PRICE", "type": "number"}
    ]

    with pytest.raises(ValueError):
        validate_column("price", schema)


def test_empty_schema():

    with pytest.raises(ValueError):
        validate_column("price", [])


# ============================================================
# NUMERIC VALIDATION
# ============================================================

@pytest.mark.parametrize("column", [
    "price",
    "quantity",
    "temperature"
])
def test_numeric_columns(schema, column):

    assert validate_column(
        column, schema, numeric=True
    ) == column


@pytest.mark.parametrize("column", [
    "category",
    "region",
    "created_at",
    "product_id",
    "serial_number"
])
def test_invalid_numeric_columns(schema, column):

    with pytest.raises(ValueError):
        validate_column(
            column, schema, numeric=True
        )


# ============================================================
# COMPARISON OPERATORS
# ============================================================

@pytest.mark.parametrize("question, expected", [
    ("Price greater than 100", ">"),
    ("Quantity more than 20", ">"),
    ("Temperature above 30", ">"),
    ("Price exceeding 100", ">"),
    ("Quantity over 50", ">"),
    ("Price > 100", ">"),

    ("Price less than 100", "<"),
    ("Temperature below zero", "<"),
    ("Quantity under 20", "<"),
    ("Quantity fewer than 10", "<"),
    ("Price < 100", "<"),

    ("Price at least 100", ">="),
    ("Price greater than or equal to 100", ">="),
    ("Price more than or equal to 100", ">="),
    ("Price >= 100", ">="),

    ("Price at most 100", "<="),
    ("Price less than or equal to 100", "<="),
    ("Price no more than 100", "<="),
    ("Price <= 100", "<="),

    ("Quantity equal to 10", "="),
    ("Quantity exactly 10", "="),
    ("Quantity = 10", "="),

    ("Category not equal to food", "!="),
    ("Category different from food", "!="),
    ("Category != food", "!="),

    ("PRICE GREATER THAN 100", ">"),
    ("Temperature below -10.5", "<"),
    ("Price greater than 0.01", ">"),
    ("Quantity at least 0", ">=")
])
def test_comparison_operators(question, expected):

    assert detect_comparison_operator(
        question
    ) == expected


@pytest.mark.parametrize("question", [
    "Summarize the dataset",
    "Calculate the average",
    "Find missing values",
    "Show all records",
    "",
    "Price above 10 and below 100"
])
def test_no_unique_operator(question):

    assert detect_comparison_operator(
        question
    ) is None


# ============================================================
# FILTER CORRECTION
# ============================================================

@pytest.mark.parametrize("question, original, expected", [
    ("Price greater than 100", ">=", ">"),
    ("Price below 100", ">=", "<"),
    ("Price at least 100", ">", ">="),
    ("Price at most 100", "<", "<="),
    ("Price exactly 100", ">", "="),
    ("Price different from 100", "=", "!=")
])
def test_filter_correction(question, original, expected):

    arguments = {
        "column": "price",
        "operator": original,
        "value": 100
    }

    result = validate_filter_arguments(
        arguments, question
    )

    assert result["operator"] == expected
    assert result["value"] == 100
    assert result["column"] == "price"

    # Original arguments must remain unchanged.
    assert arguments["operator"] == original


@pytest.mark.parametrize("operator", [
    "==",
    "<>",
    "LIKE",
    "BETWEEN",
    "IN",
    "",
    None
])
def test_invalid_operators(operator):

    with pytest.raises(ValueError):

        validate_filter_arguments(
            {
                "column": "price",
                "operator": operator,
                "value": 100
            },
            "Filter price"
        )


def test_missing_filter_value():

    with pytest.raises(ValueError):

        validate_filter_arguments(
            {
                "column": "price",
                "operator": ">"
            },
            "Price above 100"
        )


# ============================================================
# CENTRAL TOOL VALIDATION
# ============================================================

@pytest.mark.parametrize("tool", [
    "descriptive_statistics",
    "detect_outliers",
    "top_records",
    "bottom_records"
])
def test_numeric_tools(context, tool):

    result = validate_tool_arguments(
        tool,
        {"column": "price"},
        "Analyze price",
        context
    )

    assert result["column"] == "price"


@pytest.mark.parametrize("tool", [
    "descriptive_statistics",
    "detect_outliers",
    "top_records",
    "bottom_records"
])
@pytest.mark.parametrize("column", [
    "category",
    "product_id",
    "serial_number",
    "created_at",
    "unknown"
])
def test_numeric_tool_rejections(context, tool, column):

    with pytest.raises(ValueError):

        validate_tool_arguments(
            tool,
            {"column": column},
            "Analyze column",
            context
        )


def test_valid_correlation(context):

    result = validate_tool_arguments(
        "correlation_analysis",
        {
            "column_a": "price",
            "column_b": "quantity"
        },
        "Calculate correlation",
        context
    )

    assert result["column_a"] == "price"
    assert result["column_b"] == "quantity"


def test_invalid_correlation(context):

    with pytest.raises(ValueError):

        validate_tool_arguments(
            "correlation_analysis",
            {
                "column_a": "price",
                "column_b": "category"
            },
            "Calculate correlation",
            context
        )


@pytest.mark.parametrize("aggregation", [
    "sum",
    "avg",
    "min",
    "max",
    "median",
    "count"
])
def test_grouped_aggregations(context, aggregation):

    result = validate_tool_arguments(
        "grouped_aggregation",
        {
            "group_column": "region",
            "value_column": "price",
            "aggregation": aggregation
        },
        "Aggregate price by region",
        context
    )

    assert result["aggregation"] == aggregation


def test_count_text_column(context):

    result = validate_tool_arguments(
        "grouped_aggregation",
        {
            "group_column": "region",
            "value_column": "category",
            "aggregation": "count"
        },
        "Count categories by region",
        context
    )

    assert result["aggregation"] == "count"


def test_average_text_column(context):

    with pytest.raises(ValueError):

        validate_tool_arguments(
            "grouped_aggregation",
            {
                "group_column": "region",
                "value_column": "category",
                "aggregation": "avg"
            },
            "Average category by region",
            context
        )


# ============================================================
# LIMIT BOUNDARIES
# ============================================================

@pytest.mark.parametrize("limit", [
    1,
    10,
    100,
    999,
    1000
])
def test_valid_limits(context, limit):

    result = validate_tool_arguments(
        "top_records",
        {
            "column": "price",
            "limit": limit
        },
        "Retrieve records",
        context
    )

    assert result["limit"] == limit


@pytest.mark.parametrize("limit", [
    -100,
    -1,
    0,
    1001,
    1000000,
    1.5,
    "10",
    True,
    False,
    None
])
def test_invalid_limits(context, limit):

    with pytest.raises(ValueError):

        validate_tool_arguments(
            "top_records",
            {
                "column": "price",
                "limit": limit
            },
            "Retrieve records",
            context
        )


@pytest.mark.parametrize("arguments", [
    None,
    [],
    "invalid",
    123,
    True
])
def test_invalid_argument_types(context, arguments):

    with pytest.raises(ValueError):

        validate_tool_arguments(
            "descriptive_statistics",
            arguments,
            "Analyze dataset",
            context
        )


@pytest.mark.parametrize("tool", ["unknown", "execute_readonly_sql", None, []])
def test_unknown_tool(context, tool):
    with pytest.raises(ValueError):
        validate_tool_arguments(tool, {}, "Analyze", context)


@pytest.mark.parametrize("tool,args", [
    ("dataset_summary", {}), ("missing_values", {}),
    ("descriptive_statistics", {"column": "price"}),
    ("detect_outliers", {"column": "price"}),
    ("correlation_analysis", {"column_a": "price", "column_b": "quantity"}),
    ("category_frequency", {"column": "category"}),
    ("grouped_aggregation", {"group_column": "region", "value_column": "price"}),
    ("top_records", {"column": "price"}),
    ("bottom_records", {"column": "price"}),
    ("filter_records", {"column": "price", "operator": ">", "value": 10}),
    ("distinct_values", {"column": "category"}),
])
def test_tool_contract(context, tool, args):
    assert validate_tool_arguments(tool, args, "Analyze", context) == args
    for field in args:
        with pytest.raises(ValueError):
            validate_tool_arguments(tool, {k:v for k,v in args.items() if k != field}, "Analyze", context)
    for extra in ("df", "dataset_id", "unexpected"):
        with pytest.raises(ValueError):
            validate_tool_arguments(tool, {**args, extra: 1}, "Analyze", context)


@pytest.mark.parametrize("aggregation", [None, True, 1, [], {}, "variance", "AVG", ""])
def test_invalid_aggregation_contract(context, aggregation):
    with pytest.raises(ValueError):
        validate_tool_arguments("grouped_aggregation", {"group_column":"region", "value_column":"price", "aggregation":aggregation}, "Analyze", context)


@pytest.mark.parametrize("limit", [101, 1000, True, 0])
def test_frequency_limit_contract(context, limit):
    with pytest.raises(ValueError):
        validate_tool_arguments("category_frequency", {"column":"category", "limit":limit}, "Analyze", context)


@pytest.mark.parametrize("value", [None, [], {}, float("inf"), float("-inf"), float("nan")])
def test_invalid_filter_scalar(context, value):
    with pytest.raises(ValueError):
        validate_tool_arguments("filter_records", {"column":"price", "operator":">", "value":value}, "Analyze", context)


@pytest.mark.parametrize("symbol", [[], {}, True, 1])
def test_malformed_operator(context, symbol):
    with pytest.raises(ValueError):
        validate_tool_arguments("filter_records", {"column":"price", "operator":symbol, "value":10}, "Analyze", context)
