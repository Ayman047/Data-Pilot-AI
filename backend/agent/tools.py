
from typing import Literal

from langchain_core.tools import tool

from backend.services.analysis_service import run_analysis


def create_analysis_tools(dataset_id: str):

    def execute(tool_name, parameters=None):

        return run_analysis(
            dataset_id=dataset_id,
            tool_name=tool_name,
            parameters=parameters or {},
            allow_sql=False
        )

    # ========================================================
    # PANDAS TOOLS
    # ========================================================

    @tool
    def dataset_summary() -> dict:
        """Summarize dataset dimensions, missing values,
        duplicates, column types, statistics and data quality.
        Use for overall dataset quality or overview questions.
        Categorical inconsistencies are not numeric outliers."""

        return execute("dataset_summary")

    @tool
    def missing_values() -> dict:
        """Find missing values, affected columns and percentages.
        Use for null, empty, missing or incomplete data questions."""

        return execute("missing_values")

    @tool
    def descriptive_statistics(column: str) -> dict:
        """Calculate mean, median, min, max, standard deviation,
        quartiles, count and sum for a numeric column.
        Use for average, total and distribution questions.
        Do not use on text or identifier columns."""

        return execute(
            "descriptive_statistics",
            {"column": column}
        )

    @tool
    def detect_outliers(column: str) -> dict:
        """Identify numeric outliers using the IQR method.
        Returns bounds, count, percentage and outlier values.
        To quantify their impact on the mean, also call
        descriptive_statistics for the same column.
        An outlier is not automatically a data entry error."""

        return execute(
            "detect_outliers",
            {"column": column}
        )

    @tool
    def correlation_analysis(
        column_a: str,
        column_b: str
    ) -> dict:
        """Calculate Pearson correlation between numeric columns.
        Returns correlation coefficient and observation count.
        Correlation does not establish causation."""

        return execute(
            "correlation_analysis",
            {
                "column_a": column_a,
                "column_b": column_b
            }
        )

    @tool
    def category_frequency(
        column: str,
        limit: int = 10
    ) -> dict:
        """Count occurrences and percentages of distinct values.
        Use for category distributions, frequency and popularity.
        Do not use for numeric averages grouped by category."""

        return execute(
            "category_frequency",
            {
                "column": column,
                "limit": limit
            }
        )

    # ========================================================
    # DUCKDB TOOLS
    # ========================================================

    @tool
    def grouped_aggregation(
        group_column: str,
        value_column: str,
        aggregation: Literal[
            "sum",
            "avg",
            "min",
            "max",
            "count",
            "median"
        ] = "avg",
        limit: int = 10
    ) -> dict:
        """Calculate an aggregation for each category or group.
        Use for average salary by city, sales by region,
        or highest average among departments.
        Results are sorted by aggregated value descending.
        Preserve exact category labels and numerical results."""

        return execute(
            "grouped_aggregation",
            {
                "group_column": group_column,
                "value_column": value_column,
                "aggregation": aggregation,
                "limit": limit
            }
        )

    @tool
    def top_records(
        column: str,
        limit: int = 10
    ) -> dict:
        """Retrieve the N highest records in a numeric column.
        Use for top 5, highest, largest or maximum records.
        Do not use for above, greater than, or threshold queries.
        Use filter_records for threshold comparisons."""

        return execute(
            "top_records",
            {
                "column": column,
                "limit": limit
            }
        )

    @tool
    def bottom_records(
        column: str,
        limit: int = 10
    ) -> dict:
        """Retrieve the N lowest records in a numeric column.
        Use for bottom 5, lowest, smallest or minimum records.
        Do not use for below, less than, or threshold queries.
        Use filter_records for threshold comparisons."""

        return execute(
            "bottom_records",
            {
                "column": column,
                "limit": limit
            }
        )

    @tool
    def filter_records(
        column: str,
        operator: Literal[
            "=",
            "!=",
            ">",
            "<",
            ">=",
            "<="
        ],
        value: str | int | float | bool,
        limit: int = 100
    ) -> dict:
        """Retrieve records satisfying a comparison condition.
        Use for above, below, more than, less than, at least,
        at most, equal to or not equal to a specified value.

        Example: salary more than 40000 means
        column=salary, operator=>, value=40000.

        This is filtering, not ranking.
        Returns matching records up to the specified limit."""

        return execute(
            "filter_records",
            {
                "column": column,
                "operator": operator,
                "value": value,
                "limit": limit
            }
        )

    @tool
    def distinct_values(
        column: str,
        limit: int = 100
    ) -> dict:
        """Retrieve unique non-null values and unique count.
        Use for listing categories or distinct values.
        Do not use as a substitute for invalid numeric operations."""

        return execute(
            "distinct_values",
            {
                "column": column,
                "limit": limit
            }
        )

    # ========================================================
    # REGISTER TOOLS
    # ========================================================

    return [
        dataset_summary,
        missing_values,
        descriptive_statistics,
        detect_outliers,
        correlation_analysis,
        category_frequency,
        grouped_aggregation,
        filter_records,
        top_records,
        bottom_records,
        distinct_values
    ]
