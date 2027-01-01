# Optional Feishu Sheets

Local ActivityWatch analysis has no telemetry. Host chat may transmit results. Optional Feishu preview reads workbook metadata. Each new sheet needs interactive approval of its exact contents and destination. Apps and project labels can be sensitive. Window titles and topic text stay out of sheets.

默认仅访问本机 ActivityWatch，无遥测。宿主对话可能上传内容。飞书需本人开启，预览读取目标元数据，写入前逐页核对目标和全部单元格并在终端确认。应用名和项目标签可能敏感，窗口标题和事项摘要不上表。

Use a trusted user-installed lark-cli with an existing verified user profile and minimum sheet permissions. The user verifies identity and workbook readers privately. Never read credentials, enter confirmation for the user, change accounts, run other sheet commands or grant access. Legacy opt-ins require re-enabling. Check the host, suffix and SHA256 of the canonical workbook URL (without query or trailing slash) against the private destination. Stop on mismatch.

Keep the private JSON config outside the repository (an existing monthly config
can be reused). Never commit configs, real workbook links or credentials. Replace
all example names and links:

```json
{"months":{"2026-01":{"lark_profile":"example","workbook_url":"https://example.feishu.cn/sheets/Example123","sheet_name_format":"auto"}}}
```

## The user enables or disables it

Run from the skill directory. Only the user may run `enable` in an interactive
terminal and type YES after reading the notice. The assistant must not type it
for the user, edit the switch file, or bypass the extension to write sheets.

```bash
python3 scripts/feishu.py status
python3 scripts/feishu.py enable --config "$HOME/.config/computer-usage-summary/months.json"
python3 scripts/feishu.py disable
```

## One snapshot, one tab

1. For a requested date or week (maximum seven days), keep a single review JSON snapshot in memory. Do not save it without permission. Use the start month for weekly tabs. Run python3 scripts/feishu.py draft with JSON on stdin for an offline projection.
2. After target approval run python3 scripts/feishu.py preview with that snapshot. This reads workbook metadata. Show the profile, target fingerprint, sheet name and every row. Workbook readers can see time spans, activity counts, apps, projects, totals and recommendations. Skip existing tabs.
3. Only after explicit review, the user runs python3 scripts/feishu.py upload --confirm VALUE with the identical snapshot on stdin. The token checks integrity only. The controlling terminal displays rows and destination again and requires the user to type WRITE followed by the token. No terminal means no write. Never automate approval. Any changed snapshot or target requires a new preview.
4. Compare every cell by readback. Stop on uncertainty, timeout, mismatch or partial success. Inspect manually before any new attempt. No batch approval, scheduled writes, deletion, overwrite or append.

仅本人可在终端启用。先私下核对登录账号、表格读者及目标指纹，确认目标后才读元数据。逐页展示完整内容，用户本人在终端确认同一份快照，变化须重新预览。写后逐格回读，异常立即停，不自动重试。禁批量授权、删除或覆盖。关闭只移除本机同意记录。
