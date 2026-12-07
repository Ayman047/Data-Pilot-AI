"""Bounded, read-only Boolean filter contracts."""
from typing import Annotated, Literal, Union
from pydantic import Field, model_validator
from backend.agent.schemas import StrictModel, Column, Scalar

class Comparison(StrictModel):
    kind: Literal['comparison'] = 'comparison'
    column: Column
    operator: Literal['=', '!=', '>', '<', '>=', '<=']
    value: Scalar

class NullCondition(StrictModel):
    kind: Literal['null'] = 'null'
    column: Column
    is_null: bool = True

class BooleanCondition(StrictModel):
    kind: Literal['boolean'] = 'boolean'
    operator: Literal['and', 'or']
    children: Annotated[list['Condition'], Field(min_length=2, max_length=16)]

Condition = Annotated[Union[Comparison, NullCondition, BooleanCondition], Field(discriminator='kind')]
BooleanCondition.model_rebuild()

class FilterSpec(StrictModel):
    condition: Condition

    @model_validator(mode='after')
    def bounded(self):
        stack = [(self.condition, 1)]
        count = 0
        while stack:
            node, depth = stack.pop()
            count += 1
            if depth > 6 or count > 64:
                raise ValueError('Condition exceeds depth or node limit')
            if isinstance(node, BooleanCondition):
                stack.extend((child, depth + 1) for child in node.children)
        return self
