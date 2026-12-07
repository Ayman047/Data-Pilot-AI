"""Evaluate validated conditions without SQL, eval, or dataset mutation."""
import operator
import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype, is_datetime64_any_dtype
from backend.agent.condition_schema import FilterSpec, BooleanCondition, NullCondition

OPS = {'=': operator.eq, '!=': operator.ne, '>': operator.gt,
       '<': operator.lt, '>=': operator.ge, '<=': operator.le}

def apply_conditions(df: pd.DataFrame, spec: FilterSpec | dict) -> pd.DataFrame:
    spec = FilterSpec.model_validate(spec.model_dump() if isinstance(spec, FilterSpec) else spec)
    if not df.columns.is_unique:
        raise ValueError('Duplicate column names are ambiguous')

    def evaluate(node):
        if isinstance(node, BooleanCondition):
            masks = [evaluate(child) for child in node.children]
            result = masks[0]
            for mask in masks[1:]:
                result = result & mask if node.operator == 'and' else result | mask
            return result
        if node.column not in df.columns:
            raise ValueError(f'Unknown column: {node.column}')
        series = df[node.column]
        if isinstance(node, NullCondition):
            return series.isna() if node.is_null else series.notna()
        value = node.value
        if is_bool_dtype(series.dtype):
            compatible = type(value) is bool and node.operator in ('=', '!=')
        elif is_numeric_dtype(series.dtype):
            compatible = type(value) in (int, float)
        elif is_datetime64_any_dtype(series.dtype):
            compatible = False
        else:
            compatible = (type(value) is str and node.operator in ('=', '!=')
                          and all(isinstance(v, str) for v in series.dropna()))
        if not compatible:
            raise ValueError(f'Incompatible comparison for column: {node.column}')
        return OPS[node.operator](series, value).fillna(False) & series.notna()

    return df.loc[evaluate(spec.condition)].copy(deep=True)
