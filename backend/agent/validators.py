
import re
import math
from typing import Any


# ============================================================
# NUMERIC TOOL REQUIREMENTS
# ============================================================

NUMERIC_TOOLS = {
    "descriptive_statistics": ["column"],
    "detect_outliers": ["column"],
    "correlation_analysis": ["column_a", "column_b"],
    "top_records": ["column"],
    "bottom_records": ["column"]
}


# ============================================================
# COLUMN VALIDATION
# ============================================================

def validate_column(
    column: str,
    schema: list[dict],
    numeric: bool = False
) -> str:

    if not isinstance(column, str):
        raise ValueError("Column name must be a string")

    matches = [
        item for item in schema
        if item["name"] == column
    ]

    if not matches:
        matches = [
            item for item in schema
            if item["name"].casefold() == column.casefold()
        ]

    if not matches:
        raise ValueError(
            f"Column '{column}' does not exist"
        )

    if len(matches) > 1:
        raise ValueError(
            f"Column '{column}' is ambiguous"
        )

    selected = matches[0]

    if numeric:

        if selected.get("role") == "identifier":
            raise ValueError(
                f"Column '{column}' is an identifier, "
                "not a numeric measurement"
            )

        if selected["type"] != "number":
            raise ValueError(
                f"Column '{column}' is not numeric"
            )

    return selected["name"]


# ============================================================
# COMPARISON OPERATOR DETECTION
# ============================================================

OPERATOR_PATTERNS = [
    (r"\b(?:at least|greater than or equal to|"
     r"more than or equal to)\b|>=", ">="),

    (r"\b(?:at most|less than or equal to|"
     r"no more than)\b|<=", "<="),

    (r"\b(?:not equal to|different from)\b|!=", "!="),

    (r"\b(?:more than|greater than|above|"
     r"exceeding|over)\b|(?<![<>=!])>(?!=)", ">"),

    (r"\b(?:less than|below|under|"
     r"fewer than)\b|(?<![<>=!])<(?!=)", "<"),

    (r"\b(?:equal to|exactly)\b|(?<![<>=!])=(?!=)", "=")
]


def detect_comparison_operator(
    question: str
) -> str | None:

    remaining = question.casefold()

    detected = set()

    for pattern, operator in OPERATOR_PATTERNS:

        if re.search(pattern, remaining):

            detected.add(operator)

            remaining = re.sub(
                pattern,
                " ",
                remaining
            )

    if len(detected) == 1:
        return next(iter(detected))

    return None


# ============================================================
# FILTER ARGUMENT VALIDATION
# ============================================================

def validate_filter_arguments(
    arguments: dict,
    question: str
) -> dict:

    corrected = dict(arguments)

    allowed_operators = {
        "=", "!=", ">", "<", ">=", "<="
    }

    if not isinstance(corrected.get("operator"), str) or corrected["operator"] not in allowed_operators:
        raise ValueError("Invalid comparison operator")

    if "value" not in corrected:
        raise ValueError("Filter value is required")

    value = corrected["value"]
    if type(value) not in (str, int, float, bool):
        raise ValueError("Filter value must be a scalar")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Filter value must be finite")

    # Only correct simple, single-condition questions.
    complex_question = re.search(
        r"\b(?:and|or|between|not|except|unless)\b",
        question,
        flags=re.IGNORECASE
    )

    if not complex_question:

        detected = detect_comparison_operator(question)

        if detected is not None:
            corrected["operator"] = detected

    return corrected


# ============================================================
# CENTRAL ARGUMENT VALIDATOR
# ============================================================

# Required and optional arguments mirror the registered tool signatures.
TOOL_CONTRACTS = {
    "select_records": (set(), {"limit"}),
    "dataset_summary": (set(), set()),
    "missing_values": (set(), set()),
    "descriptive_statistics": ({"column"}, set()),
    "detect_outliers": ({"column"}, set()),
    "correlation_analysis": ({"column_a", "column_b"}, set()),
    "category_frequency": ({"column"}, {"limit"}),
    "grouped_aggregation": ({"group_column", "value_column"}, {"aggregation", "limit"}),
    "top_records": ({"column"}, {"limit"}),
    "bottom_records": ({"column"}, {"limit"}),
    "filter_records": ({"column", "operator", "value"}, {"limit"}),
    "distinct_values": ({"column"}, {"limit"}),
}


def validate_tool_arguments(
    tool_name: str,
    arguments: dict[str, Any],
    question: str,
    dataset_context: dict
) -> dict:

    if not isinstance(arguments, dict):
        raise ValueError(
            "Tool arguments must be a dictionary"
        )

    if not isinstance(tool_name, str) or tool_name not in TOOL_CONTRACTS:
        raise ValueError("Unknown analytical tool")
    required, optional = TOOL_CONTRACTS[tool_name]
    if required - arguments.keys():
        raise ValueError("Missing required tool arguments")
    if arguments.keys() - required - optional:
        raise ValueError("Unexpected tool arguments")

    validated = dict(arguments)
    if tool_name == "grouped_aggregation":
        aggregation = validated.get("aggregation", "avg")
        if not isinstance(aggregation, str) or aggregation not in {"sum", "avg", "min", "max", "count", "median"}:
            raise ValueError("Invalid aggregation method")

    schema = dataset_context.get("schema", [])

    numeric_fields = NUMERIC_TOOLS.get(
        tool_name,
        []
    )

    column_fields = [
        "column",
        "column_a",
        "column_b",
        "group_column",
        "value_column"
    ]

    for field in column_fields:

        if field not in validated:
            continue

        requires_numeric = field in numeric_fields

        if (
            tool_name == "grouped_aggregation"
            and field == "value_column"
            and validated.get("aggregation", "avg") != "count"
        ):
            requires_numeric = True

        validated[field] = validate_column(
            column=validated[field],
            schema=schema,
            numeric=requires_numeric
        )

    if tool_name == "filter_records":

        validated = validate_filter_arguments(
            arguments=validated,
            question=question
        )

    if "limit" in validated:

        limit = validated["limit"]

        maximum = 100 if tool_name == "category_frequency" else 1000
        if type(limit) is not int or not 1 <= limit <= maximum:
            raise ValueError(
                f"Limit must be an integer between 1 and {maximum}"
            )

    return validated