# Django — manage.py

## Detect

A manage.py file in the package directory, per top-level package directory.

Match: stack

## Item gate

`python ./manage.py check` and `python ./manage.py test`, run from the directory that contains manage.py. When the project uses pytest (a pytest.ini file, a conftest.py file, or pytest named in its project config), run `pytest` instead.

## Site inspection

`coverage run ./manage.py test`, or `pytest --cov` when the project depends on pytest-cov.

## Notes

The commands need the project's Python and Django installed.
