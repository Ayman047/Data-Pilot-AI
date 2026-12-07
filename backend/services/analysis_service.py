
import inspect
import json
import time
import duckdb

from analysis.condition_engine import apply_conditions
from analysis.transformation_engine import apply_transformations
from backend.agent.condition_schema import FilterSpec

from backend.services.dataset_service import read_dataset

from backend.services.storage_service import (
    get_dataset,
    get_dataset_file
)

from analysis.pandas_tools import (
    dataset_summary,
    missing_values,
    descriptive_statistics,
    detect_outliers,
    correlation_analysis,
    category_frequency
)

from analysis.sql_tools import (
    grouped_aggregation,
    top_records,
    bottom_records,
    filter_records,
    distinct_values,
    execute_readonly_sql
)


# ============================================================================
# TOOL REGISTRY
# ============================================================================

def select_records(df, limit=100):
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("Limit must be an integer between 1 and 1000")
    rows = json.loads(df.head(limit).to_json(orient="records", date_format="iso"))
    return {"columns": list(df.columns), "rows": rows, "row_count": len(rows)}


TOOLS = {
    "select_records": {"function": select_records, "engine": "pandas", "description": "Retrieve scoped records"},

    "dataset_summary": {
        "function": dataset_summary,
        "engine": "pandas",
        "description": "Generate a complete dataset summary"
    },

    "missing_values": {
        "function": missing_values,
        "engine": "pandas",
        "description": "Analyse missing values across columns"
    },

    "descriptive_statistics": {
        "function": descriptive_statistics,
        "engine": "pandas",
        "description": "Calculate statistics for a numeric column"
    },

    "detect_outliers": {
        "function": detect_outliers,
        "engine": "pandas",
        "description": "Detect outliers using the IQR method"
    },

    "correlation_analysis": {
        "function": correlation_analysis,
        "engine": "pandas",
        "description": "Calculate Pearson correlation between columns"
    },

    "category_frequency": {
        "function": category_frequency,
        "engine": "pandas",
        "description": "Calculate frequency of distinct values"
    },

    "grouped_aggregation": {
        "function": grouped_aggregation,
        "engine": "duckdb",
        "description": "Calculate grouped SQL aggregations"
    },

    "top_records": {
        "function": top_records,
        "engine": "duckdb",
        "description": "Retrieve the highest numeric records"
    },

    "bottom_records": {
        "function": bottom_records,
        "engine": "duckdb",
        "description": "Retrieve the lowest numeric records"
    },

    "filter_records": {
        "function": filter_records,
        "engine": "duckdb",
        "description": "Filter records using a condition"
    },

    "distinct_values": {
        "function": distinct_values,
        "engine": "duckdb",
        "description": "Retrieve unique column values"
    },

    "execute_readonly_sql": {
        "function": execute_readonly_sql,
        "engine": "duckdb",
        "description": "Execute a restricted SELECT query"
    }

}


# ============================================================================
# LOAD STORED DATASET
# ============================================================================

def load_dataset(dataset_id):

    metadata = get_dataset(dataset_id)

    file_path = get_dataset_file(dataset_id)

    content = file_path.read_bytes()

    df = read_dataset(
        metadata["name"],
        content
    )

    return df, metadata


# ============================================================================
# LIST AVAILABLE TOOLS
# ============================================================================

def list_analysis_tools(allow_sql=False):

    tools = []

    for name, config in TOOLS.items():

        if name == "execute_readonly_sql" and not allow_sql:
            continue

        function = config["function"]

        signature = inspect.signature(function)

        parameters = []

        for param_name, param in signature.parameters.items():

            if param_name == "df":
                continue

            required = (
                param.default is inspect.Parameter.empty
            )

            parameter = {
                "name": param_name,
                "required": required
            }

            if not required:

                parameter["default"] = param.default

            parameters.append(parameter)

        tools.append({
            "name": name,
            "engine": config["engine"],
            "description": config["description"],
            "parameters": parameters
        })

    return {
        "count": len(tools),
        "tools": tools
    }


# ============================================================================
# VALIDATE TOOL PARAMETERS
# ============================================================================

def validate_parameters(function, parameters):

    if parameters is None:

        parameters = {}

    if not isinstance(parameters, dict):

        raise ValueError(
            "Tool parameters must be a dictionary"
        )

    if "df" in parameters:

        raise ValueError(
            "The dataset parameter cannot be overridden"
        )

    signature = inspect.signature(function)

    try:

        signature.bind(None, **parameters)

    except TypeError as error:

        raise ValueError(
            f"Invalid tool parameters: {error}"
        ) from error

    return parameters


# ============================================================================
# EXECUTE ANALYTICAL TOOL
# ============================================================================

def run_analysis(
    dataset_id,
    tool_name,
    parameters=None,
    *,
    allow_sql=False,
    conditions=None,
    transformations=None,
    compare_before=False,
    snapshot=None
):

    start_time = time.perf_counter()

    if not isinstance(tool_name, str):

        raise ValueError(
            "Tool name must be a string"
        )

    if tool_name not in TOOLS:

        raise ValueError(
            f"Unknown analytical tool: {tool_name}"
        )

    if (
        tool_name == "execute_readonly_sql"
        and not allow_sql
    ):

        raise ValueError(
            "Direct SQL execution is currently disabled"
        )

    tool = TOOLS[tool_name]

    function = tool["function"]

    parameters = validate_parameters(
        function,
        parameters
    )

    if conditions is not None and tool_name == "execute_readonly_sql":
        raise ValueError("Compound conditions cannot be combined with direct SQL")

    if type(compare_before) is not bool:
        raise ValueError("compare_before must be a boolean")
    if compare_before and transformations is None:
        raise ValueError("Comparison requires transformations")
    if transformations is not None and tool_name == "execute_readonly_sql":
        raise ValueError("Transformations cannot be combined with direct SQL")

    spec = None
    if conditions is not None:
        spec = FilterSpec.model_validate(
            conditions.model_dump() if isinstance(conditions, FilterSpec) else conditions
        )

    df, metadata = load_dataset(dataset_id) if snapshot is None else snapshot
    if metadata["id"] != dataset_id:
        raise ValueError("Snapshot dataset mismatch")
    df = df.copy(deep=True)
    original_rows = len(df)
    if spec is not None:
        df = apply_conditions(df, spec)
    baseline = df
    history = []
    if transformations is not None:
        df, history = apply_transformations(df, transformations)
    analyzed_rows = len(df)

    try:

        before_result = function(baseline, **parameters) if compare_before else None
        result = function(
            df,
            **parameters
        )

    except (TypeError, duckdb.Error) as error:

        raise ValueError(
            f"Analysis failed: {error}"
        ) from error

    elapsed_ms = round(
        (time.perf_counter() - start_time) * 1000,
        2
    )

    return {
        "status": "success",
        "dataset_id": metadata["id"],
        "dataset_name": metadata["name"],
        "tool": tool_name,
        "engine": tool["engine"],
        "parameters": parameters,
        "execution_time_ms": elapsed_ms,
        "result": result,
        **({"scope": {
            "original_rows": original_rows,
            "analyzed_rows": analyzed_rows,
            "excluded_rows": original_rows - analyzed_rows,
            "conditions": spec.model_dump(mode="json") if spec is not None else None,
            **({"transformations": history, "baseline_rows": len(baseline)} if transformations is not None else {})
        }} if spec is not None or transformations is not None else {}),
        **({"before_result": before_result} if compare_before else {})
    }
