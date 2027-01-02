# Package layout (read before step 1)

```
pkg/
  README.md            sections as in assets/README_skeleton.md
  LICENSE              code license; a separate data license goes in the README or data/LICENSE
  code/
    main.<ext>         one master script: prepare data, then run analysis, then write outputs
    01_prepare.<ext>   numbered steps called by main
  data/
    raw/               only data you may redistribute
    analysis/          derived files the code writes (or ships, if they are cheap)
  output/              tables and figures the paper uses
  env/
    environment.md     from environment-capture
    renv.lock | uv.lock | requirements.txt | Dockerfile
  ref/                 (kept outside the shipped package if large) reference outputs for the rerun check
```

Rules
- Relative paths only; the master script resolves the package root itself.
- One seed, set once, written in the README.
- Every paper table/figure maps to one program and one output file, listed in "List of tables and programs".
- Restricted data: ship an empty `data/restricted/README` saying where to place the files and how to apply.
- Do not commit `.git` or large caches; `rerun_check.py` ignores `.git`, `__pycache__`, `.venv`.
