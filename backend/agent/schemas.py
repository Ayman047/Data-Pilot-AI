"""Strict, dataset-independent contracts for analytical plans."""
from typing import Annotated, Literal, Self
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Column = Annotated[str, StringConstraints(min_length=1, max_length=1024)]
Limit = Annotated[int, Field(ge=1, le=1000)]
FrequencyLimit = Annotated[int, Field(ge=1, le=100)]
Scalar = str | int | float | bool
MAX_STEPS = 8


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)


class EmptyArgs(StrictModel):
    pass


class ColumnArgs(StrictModel):
    column: Column


class CorrelationArgs(StrictModel):
    column_a: Column
    column_b: Column


class FrequencyArgs(ColumnArgs):
    limit: FrequencyLimit = 10


class RankingArgs(ColumnArgs):
    limit: Limit = 10


class DistinctArgs(ColumnArgs):
    limit: Limit = 100


class GroupArgs(StrictModel):
    group_column: Column
    value_column: Column
    aggregation: Literal["sum", "avg", "min", "max", "count", "median"] = "avg"
    limit: Limit = 10


class FilterArgs(ColumnArgs):
    operator: Literal["=", "!=", ">", "<", ">=", "<="]
    value: Scalar
    limit: Limit = 100


class SelectArgs(StrictModel):
    limit: Limit = 100


class SelectStep(StrictModel):
    tool: Literal["select_records"]
    arguments: SelectArgs


class OverviewStep(StrictModel):
    tool: Literal["dataset_summary", "missing_values"]
    arguments: EmptyArgs


class StatisticsStep(StrictModel):
    tool: Literal["descriptive_statistics", "detect_outliers"]
    arguments: ColumnArgs


class CorrelationStep(StrictModel):
    tool: Literal["correlation_analysis"]
    arguments: CorrelationArgs


class FrequencyStep(StrictModel):
    tool: Literal["category_frequency"]
    arguments: FrequencyArgs


class RankingStep(StrictModel):
    tool: Literal["top_records", "bottom_records"]
    arguments: RankingArgs


class DistinctStep(StrictModel):
    tool: Literal["distinct_values"]
    arguments: DistinctArgs


class GroupStep(StrictModel):
    tool: Literal["grouped_aggregation"]
    arguments: GroupArgs


class FilterStep(StrictModel):
    tool: Literal["filter_records"]
    arguments: FilterArgs


PlanStep = Annotated[
    OverviewStep | StatisticsStep | CorrelationStep | FrequencyStep |
    RankingStep | DistinctStep | GroupStep | FilterStep | SelectStep,
    Field(discriminator="tool"),
]


class QueryPlan(StrictModel):
    status: Literal["ready", "clarification", "unsupported"]
    steps: list[PlanStep] = Field(max_length=MAX_STEPS)
    message: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def check_status(self) -> Self:
        if self.status == "ready":
            if not self.steps:
                raise ValueError("Ready plans require at least one step")
            if self.message.strip():
                raise ValueError("Ready plans must not contain a status message")
        elif self.steps or not self.message.strip():
            raise ValueError("Non-ready plans require a message and no steps")
        return self
