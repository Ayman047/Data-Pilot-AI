"""Intermediate analytical intentions; never execute these directly."""
from typing import Annotated, Literal, Self
from pydantic import Field, model_validator
from .schemas import StrictModel, Column, Limit, FrequencyLimit, Scalar, MAX_STEPS


class OverviewIntent(StrictModel):
    operation: Literal['overview', 'missing']


class ColumnIntent(StrictModel):
    operation: Literal['statistics', 'outliers']
    column: Column


class CorrelationIntent(StrictModel):
    operation: Literal['correlation']
    column_a: Column
    column_b: Column


class FrequencyIntent(StrictModel):
    operation: Literal['frequency']
    column: Column
    limit: FrequencyLimit = 10


class DistinctIntent(StrictModel):
    operation: Literal['distinct']
    column: Column
    limit: Limit = 100


class RankingIntent(StrictModel):
    operation: Literal['ranking']
    column: Column
    direction: Literal['highest', 'lowest']
    limit: Limit = 10


class GroupIntent(StrictModel):
    operation: Literal['grouping']
    group_column: Column
    value_column: Column
    aggregation: Literal['sum', 'avg', 'min', 'max', 'count', 'median']
    limit: Limit = 10


class FilterIntent(StrictModel):
    operation: Literal['filter']
    column: Column
    comparison: Literal['eq', 'ne', 'gt', 'lt', 'ge', 'le']
    value: Scalar
    limit: Limit = 100


Intent = Annotated[
    OverviewIntent | ColumnIntent | CorrelationIntent | FrequencyIntent |
    DistinctIntent | RankingIntent | GroupIntent | FilterIntent,
    Field(discriminator='operation'),
]


class IntentRequest(StrictModel):
    status: Literal['ready', 'clarification', 'unsupported']
    intents: list[Intent] = Field(max_length=MAX_STEPS)
    message: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def validate_status(self) -> Self:
        if self.status == 'ready':
            if not self.intents or self.message.strip():
                raise ValueError('Ready requests require intents and no message')
        elif self.intents or not self.message.strip():
            raise ValueError('Non-ready requests require a message and no intents')
        return self
