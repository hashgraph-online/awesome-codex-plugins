"""The guard hook: rules that stop a dangerous command before an agent runs it.

Start with `guardrails`, which decides each call. `shell_reader` reads the command line and `guard_data` judges
commands that wipe data.
"""
