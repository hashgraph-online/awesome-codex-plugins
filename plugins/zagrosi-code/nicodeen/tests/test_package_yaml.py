"""The YAML that pnpm and yarn write is read as they mean it, what goes beyond it is refused with a reason, and no line takes long."""

import time

import pytest
from forge_test_helpers import SCRIPT
from runtime_support import load_runtime


@pytest.fixture(scope="module")
def yaml():
    return load_runtime(SCRIPT).package_yaml


@pytest.mark.parametrize("text,data", [
    ("a: b # note\n'x # y': \"z # w\" # n\nurl: http://a.b/#frag\n", {"a": "b", "x # y": "z # w", "url": "http://a.b/#frag"}),
    ("a@1:\n  deprecated: 'Don''t use this, see #123'\n  b: 1\n", {"a@1": {"deprecated": "Don't use this, see #123", "b": "1"}}),
    ("packages: [\n  'apps/*',  # the apps\n  packages/*,\n]\ncatalog:\n  react: ^19\n", {"packages": ["apps/*", "packages/*"], "catalog": {"react": "^19"}}),
    ("packages:\n  tool@git+https://git.acme.dev/tool.git#0123abc:\n    resolution: {commit: 0123}\n", {"packages": {"tool@git+https://git.acme.dev/tool.git#0123abc": {"resolution": {"commit": "0123"}}}}),
    # The form that yarn takes for a key of more than 1,024 characters.
    ('? "@babel/core@npm:^7.0.0, @babel/core@npm:^7.1.0"\n:\n  version: 7.1.0\nb:\n  version: 1\n', {"@babel/core@npm:^7.0.0, @babel/core@npm:^7.1.0": {"version": "7.1.0"}, "b": {"version": "1"}}),
    ("packages:\n  ? long key\n  : specifier: x\n    version: y\n  other:\n    version: z\n", {"packages": {"long key": {"specifier": "x", "version": "y"}, "other": {"version": "z"}}}),
    ("a:\n- b\n- c: 1\n  d: 2\ne: f\n", {"a": ["b", {"c": "1", "d": "2"}], "e": "f"})])
def test_what_the_tools_write_is_read_as_they_mean_it(yaml, text, data):
    assert yaml.load(text) == data


@pytest.mark.parametrize("text", ['a: ["x, y]\nb: 1\n', "a: &x 1\nb: *x\n", "a: [1\n", "a:\n\t- b\n"])
def test_what_nobody_can_read_is_refused(yaml, text):
    with pytest.raises(ValueError):
        yaml.load(text)


@pytest.mark.parametrize("line", ["a:\n  b" + " " * 200_000 + "c\n", "b" + " " * 200_000 + "c: d\n", "a: b # " + "' " * 100_000, "a: " + "'x' " * 60_000 + "#", 'a: "' + '\\"' * 100_000 + " #", "a" + ":a" * 100_000])
def test_a_long_line_that_somebody_made_up_takes_no_time(yaml, line):
    """A CI job that reads a stranger's branch may not wait for hours."""
    started = time.monotonic()
    try:
        yaml.load(line)
    except ValueError:
        pass
    assert time.monotonic() - started < 4


def test_json_with_comments_takes_no_time_either(yaml):
    started = time.monotonic()
    for text in ("{" + "/* " * 100_000, '{"' + '\\"' * 100_000):
        with pytest.raises(ValueError):
            yaml.load_json(text)
    assert time.monotonic() - started < 4 and yaml.load_json('{"a": "// no comment", /* one */ "b": 1,\n} // two') == {"a": "// no comment", "b": 1}
