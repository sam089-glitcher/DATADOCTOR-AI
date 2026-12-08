import sys

try:
    import sqlalchemy  # noqa: F401
except ModuleNotFoundError as exc:
    raise RuntimeError(
        f"Missing dependency '{exc.name}' in Python interpreter ({sys.executable}). "
        "Run the backend using the project virtual environment: "
        r".\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"
    ) from exc
