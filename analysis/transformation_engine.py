import math
import numpy as np
from analysis.pandas_tools import detect_outliers
from backend.agent.transformation_schema import TransformationSpec, ExcludeOutliers, DropMissing

def apply_transformations(df, spec):
    spec = TransformationSpec.model_validate(spec.model_dump() if isinstance(spec, TransformationSpec) else spec)
    if not df.columns.is_unique:
        raise ValueError('Duplicate column names are ambiguous')
    current = df.copy(deep=True)
    history = []
    for step in spec.steps:
        before = len(current)
        columns = [step.column] if isinstance(step, ExcludeOutliers) else step.columns
        if columns is not None:
            if len(set(columns)) != len(columns) or any(c not in current.columns for c in columns):
                raise ValueError('Unknown or repeated transformation column')
        details = {}
        if isinstance(step, ExcludeOutliers):
            bounds = detect_outliers(current, step.column)
            lower, upper = bounds['lower_bound'], bounds['upper_bound']
            if not math.isfinite(lower) or not math.isfinite(upper):
                raise ValueError('Nonfinite IQR bounds')
            values = current[step.column].replace([np.inf, -np.inf], np.nan)
            remove = ((values < lower) | (values > upper)).fillna(False)
            current = current.loc[~remove].copy()
            details = {'lower_bound': lower, 'upper_bound': upper}
        elif isinstance(step, DropMissing):
            current = current.dropna(subset=columns)
        else:
            current = current.drop_duplicates(subset=columns, keep='first')
        history.append({'step': step.model_dump(mode='json'), 'before_rows': before,
                        'after_rows': len(current), 'removed_rows': before-len(current), **details})
    return current, history
