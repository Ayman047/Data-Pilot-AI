
import json
import duckdb
import pandas as pd

from analysis.pandas_tools import (
    validate_column,
    validate_numeric_column
)


MAX_RESULT_ROWS = 1000

ALLOWED_AGGREGATIONS = {
    "sum": "SUM",
    "avg": "AVG",
    "min": "MIN",
    "max": "MAX",
    "count": "COUNT",
    "median": "MEDIAN"
}

ALLOWED_OPERATORS = {
    "=",
    "!=",
    ">",
    "<",
    ">=",
    "<="
}


# ============================================================================
# VALIDATION AND HELPERS
# ============================================================================

def validate_limit(limit):

    if (
        type(limit) is not int
        or not 1 <= limit <= MAX_RESULT_ROWS
    ):
        raise ValueError(
            f"Limit must be between 1 and {MAX_RESULT_ROWS}"
        )


def quote_identifier(column):

    return '"' + str(column).replace('"', '""') + '"'


def create_connection(df):

    connection = duckdb.connect(
        database=":memory:",
        config={
            "enable_external_access": "false",
            "threads": "2",
            "memory_limit": "512MB"
        }
    )

    try:

        connection.register("dataset", df)

    except Exception:

        connection.close()
        raise

    return connection


def _execute_query(df, query, parameters=None):

    connection = create_connection(df)

    try:

        result = connection.execute(
            query,
            parameters if parameters is not None else []
        ).fetchdf()

        rows = json.loads(
            result.to_json(
                orient="records",
                date_format="iso"
            )
        )

        return {
            "columns": result.columns.tolist(),
            "rows": rows,
            "row_count": len(rows)
        }

    finally:

        connection.close()


# ============================================================================
# TOOL 1 - GROUPED AGGREGATION
# ============================================================================

def grouped_aggregation(
    df,
    group_column,
    value_column,
    aggregation="avg",
    limit=10
):

    validate_column(df, group_column)
    validate_column(df, value_column)
    validate_limit(limit)

    if not isinstance(aggregation, str):
        raise ValueError("Aggregation must be a string")

    aggregation = aggregation.lower()

    if aggregation not in ALLOWED_AGGREGATIONS:

        raise ValueError(
            f"Unsupported aggregation: {aggregation}"
        )

    if aggregation != "count":

        validate_numeric_column(df, value_column)

    group = quote_identifier(group_column)
    value = quote_identifier(value_column)

    function = ALLOWED_AGGREGATIONS[aggregation]

    # Preserve groups even when every measurement is non-finite.
    # COUNT retains its existing non-null counting semantics.
    aggregate_value = value
    if aggregation != "count":
        aggregate_value = f"CASE WHEN isfinite({value}) THEN {value} ELSE NULL END"

    query = f"""
        SELECT
            {group} AS group_value,
            {function}({aggregate_value}) AS result
        FROM dataset
        WHERE {group} IS NOT NULL
        GROUP BY {group}
        ORDER BY
            result DESC NULLS LAST,
            group_value ASC
        LIMIT ?
    """

    result = _execute_query(
        df,
        query,
        [limit]
    )

    return {
        "group_column": group_column,
        "value_column": value_column,
        "aggregation": aggregation,
        **result
    }


# ============================================================================
# TOOL 2 - TOP N RECORDS
# ============================================================================

def top_records(df, column, limit=10):

    validate_numeric_column(df, column)
    validate_limit(limit)

    field = quote_identifier(column)

    query = f"""
        SELECT *
        FROM dataset
        WHERE {field} IS NOT NULL AND isfinite({field})
        ORDER BY {field} DESC
        LIMIT ?
    """

    return {
        "sort_column": column,
        "order": "descending",
        **_execute_query(df, query, [limit])
    }


# ============================================================================
# TOOL 3 - BOTTOM N RECORDS
# ============================================================================

def bottom_records(df, column, limit=10):

    validate_numeric_column(df, column)
    validate_limit(limit)

    field = quote_identifier(column)

    query = f"""
        SELECT *
        FROM dataset
        WHERE {field} IS NOT NULL AND isfinite({field})
        ORDER BY {field} ASC
        LIMIT ?
    """

    return {
        "sort_column": column,
        "order": "ascending",
        **_execute_query(df, query, [limit])
    }


# ============================================================================
# TOOL 4 - CONDITIONAL FILTERING
# ============================================================================

def filter_records(
    df,
    column,
    operator,
    value,
    limit=100
):

    validate_column(df, column)
    validate_limit(limit)

    if not isinstance(operator, str) or operator not in ALLOWED_OPERATORS:

        raise ValueError(
            f"Unsupported operator: {operator}"
        )

    if value is None:

        raise ValueError(
            "Use missing-value analysis for null values"
        )

    field = quote_identifier(column)

    query = f"""
        SELECT *
        FROM dataset
        WHERE {field} {operator} ?
        LIMIT ?
    """

    return {
        "filter_column": column,
        "operator": operator,
        "filter_value": value,
        **_execute_query(
            df,
            query,
            [value, limit]
        )
    }


# ============================================================================
# TOOL 5 - DISTINCT VALUES
# ============================================================================

def distinct_values(df, column, limit=100):

    validate_column(df, column)
    validate_limit(limit)

    field = quote_identifier(column)

    query = f"""
        SELECT DISTINCT
            {field} AS value
        FROM dataset
        WHERE {field} IS NOT NULL
        ORDER BY value ASC
        LIMIT ?
    """

    return {
        "column": column,
        "unique_count": int(df[column].nunique()),
        **_execute_query(df, query, [limit])
    }

# ============================================================================
# TOOL 6 - READ-ONLY SQL QUERY
# ============================================================================

MAX_QUERY_LENGTH = 10000


def validate_sql_query(connection, query):

    if not isinstance(query, str):
        raise ValueError("SQL query must be a string")

    query = query.strip()

    if not query:
        raise ValueError("SQL query cannot be empty")

    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError("SQL query is too long")

    try:

        statements = connection.extract_statements(query)

    except duckdb.Error as error:

        raise ValueError(
            f"Invalid SQL query: {error}"
        ) from error

    if len(statements) != 1:

        raise ValueError(
            "Only one SQL statement is allowed"
        )

    statement = statements[0]

    if statement.type != duckdb.StatementType.SELECT:

        raise ValueError(
            "Only read-only SELECT queries are allowed"
        )

    return query


def execute_readonly_sql(df, query, limit=100):

    validate_limit(limit)

    connection = create_connection(df)

    try:

        query = validate_sql_query(
            connection,
            query
        )

        query = query.rstrip().rstrip(";").rstrip()

        bounded_query = f"""
            SELECT *
            FROM (
                {query}
            ) AS analysis_result
            LIMIT ?
        """

        result = connection.execute(
            bounded_query,
            [limit + 1]
        ).fetchdf()

        truncated = len(result) > limit

        result = result.head(limit)

        rows = json.loads(
            result.to_json(
                orient="records",
                date_format="iso"
            )
        )

        return {
            "query": query,
            "columns": result.columns.tolist(),
            "rows": rows,
            "row_count": len(rows),
            "limit": limit,
            "truncated": truncated
        }

    except duckdb.Error as error:

        raise ValueError(
            f"SQL execution failed: {error}"
        ) from error

    finally:

        connection.close()
