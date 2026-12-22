"""Neutralize formulas at the display/export boundary, never in stored data."""
import pandas as pd


def literal(value):
    if isinstance(value, str) and value.lstrip(" \t\r\n\ufeff").startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def spreadsheet(frame: pd.DataFrame) -> pd.DataFrame:
    safe = frame.copy()
    for col in safe.select_dtypes(include=["object", "string"]):
        safe[col] = safe[col].map(literal)
    return safe.rename(columns=literal)
