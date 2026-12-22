# Python — pyproject.toml or requirements.txt

## Detect

`pyproject.toml` or `requirements.txt`, per top-level package directory.

Match: stack

## Item gate

`ruff` + `mypy` + `pytest`

## Site inspection

coverage, `vulture` dead-code sweep

## Notes

The commands need ruff, mypy, and pytest installed.

Django and FastAPI stacks under this one match those frameworks.

## Example

```text
$ ruff check .
All checks passed!
$ mypy src
Success: no issues found in 42 source files
$ pytest -q
128 passed in 6.41s
```
