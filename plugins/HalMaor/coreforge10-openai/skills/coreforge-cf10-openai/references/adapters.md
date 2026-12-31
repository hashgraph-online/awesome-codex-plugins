# CF10 >=3.1.0 adapters and boundaries

The external host tools/list is schema authority. Captured native Mac v3.1.0 references: [compact schema](mcp-tools.agent.v310.json), [full schema](mcp-tools.full.v310.json), [OpenAI describe](describe.v310.json). These are metadata captures, not reader/runtime or performance proof. Compact cf10-agent has status/batch; full cf10-mcp adds five benchmark tools. Use one connection. adapter:"describe" returns engine-owned recipes when needed. mcp-tools.v221.json is HISTORICAL v2.2.1 evidence, not a current capability limit.

## Reader routes

document_chunk_extract handles native/scanned/mixed PDFs (OCR where available), DOCX, XLSX and saved HTML. shared_config.text_output_path requests page-marked full text. max_tokens_per_part bounds parts; follow actual part metadata and check all needed pages/files. Previews/chunks alone are not full text. Missing OCR/backend or corrupt pages remain explicit.

structured_doc_extract handles known-label tables/forms to SQLite/CSV/JSONL via output_sink_path. Sample 2-3 documents from the existing text handoff first. Pass fields with exact labels and type; missing labels return null. Example:
    {"name":"statement_date","labels":["Statement Date"],"type":"date"}
Inspect sheet/table coverage and warnings; do not assume formula evaluation or arbitrary reasoning.

Saved HTML records can use doc_id plus html/text. Contact extraction filters reserved/example/disposable/noreply-style addresses and some reserved phones; it is not lossless syntax cleanup. Use native parsing for exact preservation. sink_scope:"logical_all" retains logical rows; unique_all permits deduplication. Neither restores filtered contacts.

## Streaming reduction

large_file_reduce: input_path, dotted nested fields, filter, group_by, sum_field, strict_parse:true. Filter forms include lists, {"min":500,"max":599}, {"between":[500,599]}, ">=500", {"regex":"^5"}. For raw logs use named-capture line_pattern or filter_regex. emit:"lines" plus emit_where selects raw lines into a raw-log sink.

Compact GRP returns top groups inline. It does not guarantee all distinct groups. Top-level wire_format:"json" requests the full bounded list (up to 50); inspect overflow/truncation and reconcile before claiming exhaustive grouping. Do not reopen input merely to recompute successful returned aggregates. Missing fields, malformed input, strict parse failures and partial status need escalation. Do not enable overwrite_on_partial by default.

## Other adapters

- gpu_vision_ocr: >=4 images; combined text_output_path; optional pool:"gpu". Preserve backend, adapter_status, ocr_error, per-image/page failures.
- codebase_file_scan: root/glob plus named regex_rules; inspect relevant matches and truncation. Hidden/build directories need explicit scope, e.g. include_ignored_dirs:true.
- gpu_semantic_index: queries, terms, top_k. Discovery is not proof of behavior; use native for known symbols.
- d1_sql_pack: large CSV/JSONL to SQLite/D1 preparation. Generic data: normalize_contacts:false, strict_parse:true. Check affinities, NULLs and SQL byte admission limits; no remote execution authority.
- partner_compute: record checks with required_fields, regex_rules and strict greater-than numeric_thresholds. Not arbitrary Python/arithmetic; present/nonempty is not type/schema validation.
- gpu_spatial_matrix: approximate only, check radius boundaries and nearest ties independently. Use input id/lat/lon plus inline anchors or v3 anchors_path, radius_miles. Require finite present coordinates (zero valid); check anchor IDs, per-anchor totals and pair caps.
- property_contact_etl: explicit lead policy only; preserve filtered/missing-contact states.

Check input_resolution.input_sliced_by_cap, omitted/admitted/discovered counts, truncated_file_count, file/page/sheet truncation and manifest parts. Success may cover only admitted items. Split disjoint inputs and reconcile IDs when capped; missing metadata proves no completeness. Streaming reduction and ordinary batch admission differ: read actual metadata instead of carrying forward v2 limits.

## CLI fallback and benchmarks

    /abs/bin/cf10 run-batch --adapter document_chunk_extract --shared-config '{"input_path":"/abs/source.pdf","text_output_path":"/abs/all.txt"}' --output-sink /abs/chunks.jsonl --enforce-routing-skip --agent-client gpt-codex

CLI routing enforcement is opt-in; include --enforce-routing-skip. A skip still needs native fallback. No Python/Node MCP proxy.

Benchmark tools: cf10_db_write_benchmark, cf10_gpu_benchmark, cf10_pool_contention_benchmark, cf10_grade_run, cf10_benchmark_report. Explicit install.py --include-benchmarks selects full external server/seven tools, preserving ordinary approval for the five non-routine tools. Otherwise use external CLI only when requested. No routine benchmark/catalog/activation.
