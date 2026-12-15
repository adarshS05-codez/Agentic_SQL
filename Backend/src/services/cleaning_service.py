import re
import numpy as np
import pandas as pd


def clean_dataframe(
    df: pd.DataFrame,
    drop_duplicates: bool = True,
    fill_missing: bool = True,
    strip_strings: bool = True,
) -> tuple[pd.DataFrame, dict]:
    df = df.copy()
    initial_rows = len(df)
    initial_cols = len(df.columns)

    # 1. Normalize column names (strip whitespace, lowercase, replace spaces/dots with underscores)
    cleaned_cols = [
        re.sub(r"[^\w\s]", "", str(c)).strip().lower().replace(" ", "_")
        for c in df.columns
    ]
    df.columns = cleaned_cols

    # 2. Strip whitespace from string columns
    if strip_strings:
        for col in df.select_dtypes(include=["object"]).columns:
            df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)

    # 3. Drop completely empty rows
    before_drop_all = len(df)
    df = df.dropna(how="all")
    empty_rows_dropped = before_drop_all - len(df)

    # 4. Remove duplicate rows
    dups_removed = 0
    if drop_duplicates:
        before_dup = len(df)
        df = df.drop_duplicates()
        dups_removed = before_dup - len(df)

    # 5. Handle missing values
    imputed_cols = []
    if fill_missing:
        for col in df.columns:
            null_count = int(df[col].isna().sum())
            if null_count > 0:
                if pd.api.types.is_numeric_dtype(df[col]):
                    median_val = df[col].median()
                    df[col] = df[col].fillna(median_val)
                    imputed_cols.append({"column": col, "strategy": "median", "filled_count": null_count})
                elif pd.api.types.is_datetime64_any_dtype(df[col]):
                    # Do not guess dates; leave or forward fill if consecutive
                    pass
                else:
                    df[col] = df[col].fillna("Unknown")
                    imputed_cols.append({"column": col, "strategy": "constant ('Unknown')", "filled_count": null_count})

    summary = {
        "initial_rows": initial_rows,
        "final_rows": len(df),
        "columns_count": initial_cols,
        "empty_rows_dropped": empty_rows_dropped,
        "duplicates_removed": dups_removed,
        "imputations": imputed_cols,
    }

    return df, summary

