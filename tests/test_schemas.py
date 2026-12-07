import json

import pytest
from pydantic import ValidationError

from backend.agent.schemas import QueryPlan, MAX_STEPS
from backend.agent.validators import (
    TOOL_CONTRACTS,
    validate_tool_arguments,
)


VALID = {
    "dataset_summary": {},
    "missing_values": {},
    "descriptive_statistics": {"column": "price"},
    "detect_outliers": {"column": "price"},
    "correlation_analysis": {
        "column_a": "price",
        "column_b": "quantity",
    },
    "category_frequency": {"column": "region"},
    "grouped_aggregation": {
        "group_column": "region",
        "value_column": "price",
    },
    "top_records": {"column": "price"},
    "bottom_records": {"column": "price"},
    "filter_records": {
        "column": "price",
        "operator": ">",
        "value": 10,
    },
    "distinct_values": {"column": "region"},
    "select_records": {},
}


CONTEXT = {
    "schema": [
        {"name": name, "type": column_type}
        for name, column_type in [
            ("price", "number"),
            ("quantity", "number"),
            ("region", "text"),
        ]
    ]
}


def plan(tool, args):
    return {
        "status": "ready",
        "steps": [
            {
                "tool": tool,
                "arguments": args,
            }
        ],
    }


# ============================================================
# TOOL REGISTRATION AND VALIDATION
# ============================================================


@pytest.mark.parametrize("tool", VALID)
def test_valid_tools(tool):
    parsed = QueryPlan.model_validate_json(
        json.dumps(plan(tool, VALID[tool]))
    )

    step = parsed.steps[0]
    args = step.arguments.model_dump()

    assert step.tool == tool

    assert validate_tool_arguments(
        tool,
        args,
        "Analyze dataset",
        CONTEXT,
    ) == args


def test_registry_coverage():
    assert set(VALID) == set(TOOL_CONTRACTS)

    QueryPlan.model_json_schema()


@pytest.mark.parametrize("tool", VALID)
def test_unexpected_arguments(tool):
    with pytest.raises(ValidationError):
        QueryPlan.model_validate(
            plan(
                tool,
                {**VALID[tool], "extra": 1},
            )
        )


@pytest.mark.parametrize(
    "tool,key",
    [
        (tool, key)
        for tool, args in VALID.items()
        for key in args
    ],
)
def test_missing_required(tool, key):
    with pytest.raises(ValidationError):
        QueryPlan.model_validate(
            plan(
                tool,
                {
                    k: v
                    for k, v in VALID[tool].items()
                    if k != key
                },
            )
        )


@pytest.mark.parametrize(
    "tool",
    [
        "execute_readonly_sql",
        "delete_dataset",
        "unknown",
        None,
        1,
    ],
)
def test_unknown_tool(tool):
    with pytest.raises(ValidationError):
        QueryPlan.model_validate(plan(tool, {}))


# ============================================================
# SCALAR VALIDATION
# ============================================================


@pytest.mark.parametrize(
    "value",
    [
        None,
        [],
        {},
        float("inf"),
        float("-inf"),
        float("nan"),
    ],
)
def test_bad_scalar(value):
    with pytest.raises(ValidationError):
        QueryPlan.model_validate(
            plan(
                "filter_records",
                {
                    **VALID["filter_records"],
                    "value": value,
                },
            )
        )


@pytest.mark.parametrize(
    "value",
    [0, -10, 1.5, True, False, "10", "", "東京"],
)
def test_scalar_preservation(value):
    step = QueryPlan.model_validate(
        plan(
            "filter_records",
            {
                **VALID["filter_records"],
                "value": value,
            },
        )
    ).steps[0]

    assert type(step.arguments.value) is type(value)
    assert step.arguments.value == value


# ============================================================
# LIMIT VALIDATION
# ============================================================


@pytest.mark.parametrize(
    "tool",
    [
        "category_frequency",
        "top_records",
        "bottom_records",
        "distinct_values",
        "grouped_aggregation",
        "filter_records",
        "select_records",
    ],
)
@pytest.mark.parametrize(
    "limit",
    [0, -1, True, "10", 1.5, None, 1001],
)
def test_bad_limits(tool, limit):
    with pytest.raises(ValidationError):
        QueryPlan.model_validate(
            plan(
                tool,
                {
                    **VALID[tool],
                    "limit": limit,
                },
            )
        )


@pytest.mark.parametrize("limit", [1, 100])
def test_frequency_boundary(limit):
    QueryPlan.model_validate(
        plan(
            "category_frequency",
            {
                "column": "region",
                "limit": limit,
            },
        )
    )


def test_frequency_upper_bound():
    with pytest.raises(ValidationError):
        QueryPlan.model_validate(
            plan(
                "category_frequency",
                {
                    "column": "region",
                    "limit": 101,
                },
            )
        )


# ============================================================
# AGGREGATION VALIDATION
# ============================================================


@pytest.mark.parametrize(
    "aggregation",
    ["sum", "avg", "min", "max", "count", "median"],
)
def test_aggregations(aggregation):
    QueryPlan.model_validate(
        plan(
            "grouped_aggregation",
            {
                **VALID["grouped_aggregation"],
                "aggregation": aggregation,
            },
        )
    )


@pytest.mark.parametrize(
    "aggregation",
    ["AVG", "mean", None, [], True],
)
def test_bad_aggregations(aggregation):
    with pytest.raises(ValidationError):
        QueryPlan.model_validate(
            plan(
                "grouped_aggregation",
                {
                    **VALID["grouped_aggregation"],
                    "aggregation": aggregation,
                },
            )
        )


# ============================================================
# COMPARISON OPERATOR VALIDATION
# ============================================================


@pytest.mark.parametrize(
    "operator",
    ["=", "!=", ">", "<", ">=", "<="],
)
def test_operators(operator):
    QueryPlan.model_validate(
        plan(
            "filter_records",
            {
                **VALID["filter_records"],
                "operator": operator,
            },
        )
    )


@pytest.mark.parametrize(
    "operator",
    ["==", "LIKE", None, [], {}],
)
def test_bad_operators(operator):
    with pytest.raises(ValidationError):
        QueryPlan.model_validate(
            plan(
                "filter_records",
                {
                    **VALID["filter_records"],
                    "operator": operator,
                },
            )
        )


# ============================================================
# QUERY PLAN STATUS VALIDATION
# ============================================================


@pytest.mark.parametrize(
    "status",
    ["clarification", "unsupported"],
)
def test_non_ready(status):
    QueryPlan.model_validate(
        {
            "status": status,
            "steps": [],
            "message": "More information needed.",
        }
    )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {
            "status": "ready",
            "steps": [],
        },
        {
            "status": "clarification",
            "steps": [],
            "message": " ",
        },
        {
            "status": "unsupported",
            "steps": [],
        },
        {
            "status": "unsupported",
            "steps": [
                {
                    "tool": "dataset_summary",
                    "arguments": {},
                }
            ],
            "message": "No",
        },
        {
            "status": "ready",
            "steps": None,
        },
        {
            "status": "invalid",
            "steps": [],
        },
        {
            "status": "ready",
            "steps": [
                {
                    "tool": "dataset_summary",
                    "arguments": {},
                }
            ],
            "message": "No",
        },
        {
            "status": "ready",
            "steps": [
                {
                    "tool": "dataset_summary",
                    "arguments": {},
                }
            ],
            "extra": 1,
        },
    ],
)
def test_invalid_plans(payload):
    with pytest.raises(ValidationError):
        QueryPlan.model_validate(payload)


# ============================================================
# STEP BUDGET AND SERIALIZATION
# ============================================================


def test_step_budget():
    step = {
        "tool": "dataset_summary",
        "arguments": {},
    }

    QueryPlan.model_validate(
        {
            "status": "ready",
            "steps": [step] * MAX_STEPS,
        }
    )

    with pytest.raises(ValidationError):
        QueryPlan.model_validate(
            {
                "status": "ready",
                "steps": [step] * (MAX_STEPS + 1),
            }
        )


def test_multiple_steps_roundtrip():
    payload = {
        "status": "ready",
        "steps": [
            {
                "tool": tool,
                "arguments": VALID[tool],
            }
            for tool in [
                "descriptive_statistics",
                "detect_outliers",
            ]
        ],
    }

    parsed = QueryPlan.model_validate(payload)

    assert QueryPlan.model_validate_json(
        parsed.model_dump_json()
    ) == parsed