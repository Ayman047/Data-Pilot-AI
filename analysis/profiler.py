
import pandas as pd
import numpy as np
import re


def is_identifier_column(column):
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(column).strip()).lower()
    return (
        name in {"id", "uuid", "identifier"}
        or name.endswith("_id")
        or name.startswith("id_")
    )


def profile_dataset(df):

    details = []

    for column in df.columns:

        series = df[column]
        present = series.dropna()

        is_identifier = is_identifier_column(column)

        # 3. Detect numeric columns
        numeric = (
            not present.empty
            and not is_identifier
            and pd.api.types.is_numeric_dtype(series)
            and not pd.api.types.is_bool_dtype(series)
        )

        # 4. Detect date columns
        is_date = (
            not is_identifier
            and pd.api.types.is_datetime64_any_dtype(series)
        )

        if (
            not numeric
            and not is_date
            and not is_identifier
            and not present.empty
        ):

            text = present.astype(str).str.strip()

            date_hint = text.str.contains(
                r"\d{4}[-/]\d{1,2}"
                r"|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}"
                r"|[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4}",
                regex=True
            )

            if date_hint.mean() >= 0.9:

                parsed = pd.to_datetime(
                    text,
                    errors="coerce",
                    format="mixed"
                )

                is_date = bool(
                    parsed.notna().mean() >= 0.9
                )

        # 5. Determine column type
        if numeric:
            column_type = "number"

        elif is_date:
            column_type = "date"

        else:
            column_type = "text"

        # 6. Basic column statistics
        detail = {
            "name": str(column),
            "type": column_type,
            "missing": int(series.isna().sum()),
            "unique": int(series.nunique())
        }

        # 7. Numeric statistics
        if numeric:

            values = present.replace(
                [np.inf, -np.inf],
                np.nan
            ).dropna()

            if not values.empty:

                q1 = values.quantile(0.25)
                q3 = values.quantile(0.75)
                iqr = q3 - q1

                lower = q1 - 1.5 * iqr
                upper = q3 + 1.5 * iqr

                detail["stats"] = {
                    "min": float(values.min()),
                    "max": float(values.max()),
                    "mean": float(values.mean()),
                    "median": float(values.median()),
                    "std": float(values.std(ddof=0))
                }

                # Prevent invalid JSON numeric values
                detail["stats"] = {
                    key: value if np.isfinite(value) else None
                    for key, value in detail["stats"].items()
                }

                # IQR outlier detection
                detail["outliers"] = int(
                    (
                        (values < lower)
                        | (values > upper)
                    ).sum()
                )

            else:

                detail["stats"] = None
                detail["outliers"] = 0

        # 8. Text and date quality checks
        else:

            text = present.astype(str)

            normalized = text.str.strip().str.lower()

            detail["inconsistent"] = int(
                text.nunique() - normalized.nunique()
            )

            detail["padded"] = int(
                (text != text.str.strip()).sum()
            )

        # 9. Mark identifier columns
        if is_identifier:

            detail["role"] = "identifier"

        # 10. Store column profile
        details.append(detail)

    # 11. Return complete dataset profile
    return {
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "duplicates": int(df.duplicated().sum()),
        "missingTotal": int(df.isna().sum().sum()),
        "details": details
    }
