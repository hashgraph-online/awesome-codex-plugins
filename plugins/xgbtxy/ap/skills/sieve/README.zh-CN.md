# `sieve` (`crates/ap-sieve`) — 无损输出压缩器、表格提取与内置 SQLite FTS5 黑匣子

[English](./README.md) | [简体中文](./README.zh-CN.md)

**独立纯 Rust Crate（`crates/ap-sieve`）与技能目录（`skills/sieve/`）** · 内置静态 SQLite FTS5 · 待机仅 `59 tokens`。

## 解决什么真实痛点？

本机审计发现 **30,274 次** 工具输出超过 `8 KB`。`ap sieve` 将 `>1.2 KB` 的 CI 日志（**-98.8%**）、JSON 接口（**-99.6%**）、**JSONL / NDJSON 事件流（-97.0%，自动提取异常行）**、**复杂 HTML 网页（含 `<table>` 管道表，-98.4%）** 与 **CSV/TSV 数据表** 压缩为高信噪比摘要，同时将原文索引至内置静态 SQLite `FTS5`，支持 `<6 ms` 全文检索 `search` 与按需无损切片 `peek`（`<1.2 KB` 短输出诚实原样直通）。英文 VSTest 日志的摘要还会列出通过、失败和跳过的总数，以及失败用例名、断言和堆栈片段。

## 常用命令

```bash
ap sieve run -- cargo test
ap sieve run -- dotnet test --logger "console;verbosity=detailed"
git log --stat -n 50 | ap sieve pipe --label git-history
ap sieve search "upstream_gateway_timeout"
ap sieve peek <id> --lines 120:160
ap sieve peek <id> --grep "AssertionError|panicked at" -C 5
ap sieve peek <id> --json-path "42.error"
ap sieve peek <id> --grep "Failed .* \[|Error Message:" -C 5
```

## 最后一组全绿，前面那条失败还在吗？

[复现实验](../../scripts/demo_dotnet_sieve.py)生成两组英文 VSTest 控制台输出。第一组有一条断言失败，第二组的 300 个用例全过。脚本检查合并计数、失败用例名、期望值、实际值和源码位置，再从本地归档读回第 118、119 行，逐行核对。无需 .NET SDK。

在仓库根目录执行以下命令。Windows 下把可执行文件名换成 `target/debug/ap.exe`。

```sh
cargo build --locked --bin ap
python scripts/demo_dotnet_sieve.py target/debug/ap
```

同一份 512 行合成日志共 19,578 字节。基线 `74abf18` 的摘要为 1,812 字节，保留了断言，缺少合计。本次摘要为 744 字节，包含 500 条通过、1 条失败和 1 条跳过。这里量的是摘要字节数，实际模型用量取决于分词器和上下文。

每条完整汇总计为一轮，重跑也算。失败名称列表去重，详情只展示片段。当前只覆盖英文 VSTest 格式。计数不一致时回退到普通日志处理。

这个例子受 [RTK #4018](https://github.com/rtk-ai/rtk/issues/4018) 启发。欢迎提交其他语言的[控制台输出](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-test-vstest)用例。一个小 PR 只需要一段合成日志、预期计数和一个容易误认的反例，请勿附带私有构建日志。
