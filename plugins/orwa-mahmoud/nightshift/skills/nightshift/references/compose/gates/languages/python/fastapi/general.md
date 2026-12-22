# FastAPI — fastapi in the project dependencies

## Detect

`fastapi` required by `pyproject.toml` or `requirements.txt`, and no manage.py file in that directory, per top-level package directory. A directory with manage.py belongs to Django.

Match: stack

## Item gate

`pytest`. Add `ruff check` when the project depends on ruff or has a ruff config (`ruff.toml` or `[tool.ruff]`).

## Site inspection

`pytest --cov` when the project depends on pytest-cov.

## Notes

The commands need the project's Python, with dependencies installed. FastAPI projects run their suite with pytest.
