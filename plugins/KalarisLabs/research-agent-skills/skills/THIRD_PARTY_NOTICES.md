# Third-Party Notices

Research Agent Skills is © Kalaris Labs and distributed under the MIT License (see `LICENSE`).

Some skills in `skills/` are adapted from third-party projects licensed under the MIT License. As that license requires, their copyright and permission notices are reproduced below and in `LICENSES/`. Per-skill provenance (source path and pinned revision) is recorded in `third_party/upstream-manifest.json`.

Individual skills may also describe or bundle material under its own license (for example LaTeX templates from publishers, or the `license:` field in a skill's frontmatter naming the license of the software it documents). Those terms apply to that material.

## K-Dense-AI/scientific-agent-skills

- Source: https://github.com/K-Dense-AI/scientific-agent-skills (revision `65d6e786832e`)
- Copyright (c) 2025 K-Dense Inc.
- Skills (140): `13c-metabolic-flux`, `adaptyv`, `aeon`, `alphagenome`, `analytical-method-validation`, `anndata`, `arbor`, `arboreto`, `astropy`, `autoskill`, `benchling-integration`, `bgpt-paper-search`, `bids`, `biopython`, `bioservices`, `bulk-rnaseq`, `cellxgene-census`, `cirq`, `citation-management`, `clinical-decision-support`, `clinical-reports`, `cobrapy`, `dask`, `database-lookup`, `datalad`, `datamol`, `deepchem`, `deeptools`, `depmap`, `diffdock`, `dnanexus-integration`, `document-to-text`, `esm`, `etetoolkit`, `experimental-design`, `exploratory-data-analysis`, `flowio`, `fluidsim`, `folklore-variant-evidence`, `generate-image`, `genomic-coordinates`, `genomic-intelligence`, `geomaster`, `get-available-resources`, `gget`, `ginkgo-cloud-lab`, `gtars`, `histolab`, `hugging-science`, `hypothesis-generation`, `imaging-data-commons`, `iso-standards-readiness`, `lab-hardware-cad`, `labarchive-integration`, `lamindb`, `latchbio-integration`, `latex-posters`, `markdown-mermaid-writing`, `matchms`, `matlab`, `matplotlib`, `medchem`, `modal`, `molecular-dynamics`, `molfeat`, `ncats-arax`, `networkx`, `neurokit2`, `neuropixels-analysis`, `nextflow`, `omero-integration`, `onekgpd`, `ontology-term-resolution`, `open-notebook`, `openpiv`, `opentrons-integration`, `optimize-for-gpu`, `pacsomatic`, `paper-lookup`, `paperclip`, `pathml`, `pathogen-variant-surveillance`, `pathway-enrichment`, `peer-review`, `pennylane`, `pkpd-modeling`, `polars`, `polars-bio`, `pptx-posters`, `protocolsio-integration`, `pufferlib`, `pydeseq2`, `pydicom`, `pyhealth`, `pylabrobot`, `pymatgen`, `pymc`, `pymoo`, `pyopenms`, `pysam`, `pytdc`, `pytorch-lightning`, `pyzotero`, `qiskit`, `qutip`, `rdkit`, `relsa-severity-assessment`, `research-ideation`, `research-lookup`, `rowan`, `scanpy`, `scientific-critical-thinking`, `scientific-schematics`, `scientific-slides`, `scientific-visualization`, `scikit-bio`, `scikit-learn`, `scikit-survival`, `scvelo`, `scvi-tools`, `seaborn`, `shap`, `simpy`, `stable-baselines3`, `statistical-analysis`, `statsmodels`, `sympy`, `tamarind`, `tiledbvcf`, `timesfm-forecasting`, `torch-geometric`, `torchdrug`, `transformers`, `umap-learn`, `uncertainty-and-units`, `usfiscaldata`, `venue-templates`, `waypoint-bio`, `web-research-apis`, `zarr-python`
- Folded into the skills above: `consciousness-council` -> `research-ideation`, `exa-search` -> `web-research-apis`, `fictiv` -> `lab-hardware-cad`, `geniml` -> `gtars`, `geopandas` -> `geomaster`, `hypogenic` -> `hypothesis-generation`, `infographics` -> `generate-image`, `liteparse` -> `document-to-text`, `markitdown` -> `document-to-text`, `parallel-web` -> `web-research-apis`, `scholar-evaluation` -> `peer-review`, `scientific-brainstorming` -> `research-ideation`, `treatment-plans` -> `clinical-reports`

```text
MIT License

Copyright (c) 2025 K-Dense Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## orchestra-research/AI-research-SKILLs

- Source: https://github.com/orchestra-research/AI-research-SKILLs (revision `773a52944ba4`)
- Copyright (c) 2025 Claude AI Research Skills Contributors
- Skills (55): `academic-plotting`, `ara-compiler`, `ara-research-manager`, `ara-rigor-reviewer`, `autoresearch`, `cloud-gpu-orchestration`, `constitutional-ai`, `deepspeed`, `dspy`, `efficient-sequence-architectures`, `evaluating-code-models`, `evaluating-llms-harness`, `evolving-ai-agents`, `experiment-tracking`, `fine-tuning-with-trl`, `generate-image`, `huggingface-accelerate`, `knowledge-distillation`, `llama-cpp`, `llm-app-frameworks`, `llm-compression`, `llm-finetuning-frontends`, `llm-guardrails`, `llm-observability`, `llm-pretraining-at-scale`, `llm-rl-frameworks`, `llm-serving`, `long-context`, `ml-training-recipes`, `modal`, `model-merging`, `moe-training`, `nanogpt`, `nemo-curator`, `nnsight-remote-interpretability`, `optimizing-attention-flash`, `peft-fine-tuning`, `pytorch-fsdp2`, `pytorch-lightning`, `pyvene-interventions`, `ray-data`, `ray-train`, `research-ideation`, `robot-vla-policies`, `scientific-slides`, `segment-anything-model`, `sentence-transformers`, `sparse-autoencoder-training`, `speculative-decoding`, `structured-llm-output`, `tokenizers`, `transformer-lens-interpretability`, `vector-search`, `vision-language-models`, `whisper`
- Folded into the skills above: `awq-quantization` -> `llm-compression`, `axolotl` -> `llm-finetuning-frontends`, `blip-2-vision-language` -> `vision-language-models`, `brainstorming-research-ideas` -> `research-ideation`, `chroma` -> `vector-search`, `clip` -> `vision-language-models`, `creative-thinking-for-research` -> `research-ideation`, `crewai-multi-agent` -> `llm-app-frameworks`, `distributed-llm-pretraining-torchtitan` -> `llm-pretraining-at-scale`, `evaluating-cosmos-policy` -> `robot-vla-policies`, `experiment-tracking-swanlab` -> `experiment-tracking`, `faiss` -> `vector-search`, `fine-tuning-openvla-oft` -> `robot-vla-policies`, `fine-tuning-serving-openpi` -> `robot-vla-policies`, `gguf-quantization` -> `llama-cpp`, `gptq` -> `llm-compression`, `grpo-rl-training` -> `fine-tuning-with-trl`, `guidance` -> `structured-llm-output`, `hqq-quantization` -> `llm-compression`, `huggingface-tokenizers` -> `tokenizers`, `implementing-llms-litgpt` -> `llm-finetuning-frontends`, `instructor` -> `structured-llm-output`, `lambda-labs-gpu-cloud` -> `cloud-gpu-orchestration`, `langchain` -> `llm-app-frameworks`, `langsmith-observability` -> `llm-observability`, `llama-factory` -> `llm-finetuning-frontends`, `llamaguard` -> `llm-guardrails`, `llamaindex` -> `llm-app-frameworks`, `llava` -> `vision-language-models`, `mamba-architecture` -> `efficient-sequence-architectures`, `miles-rl-training` -> `llm-rl-frameworks`, `mlflow` -> `experiment-tracking`, `modal-serverless-gpu` -> `modal`, `model-pruning` -> `llm-compression`, `nemo-evaluator-sdk` -> `evaluating-llms-harness`, `nemo-guardrails` -> `llm-guardrails`, `openrlhf-training` -> `llm-rl-frameworks`, `outlines` -> `structured-llm-output`, `phoenix-observability` -> `llm-observability`, `pinecone` -> `vector-search`, `presenting-conference-talks` -> `scientific-slides`, `prompt-guard` -> `llm-guardrails`, `pytorch-lightning-distributed` -> `pytorch-lightning`, `qdrant-vector-search` -> `vector-search`, `quantizing-models-bitsandbytes` -> `llm-compression`, `rwkv-architecture` -> `efficient-sequence-architectures`, `sentencepiece` -> `tokenizers`, `serving-llms-vllm` -> `llm-serving`, `sglang` -> `llm-serving`, `simpo-training` -> `fine-tuning-with-trl`, `skypilot-multi-cloud-orchestration` -> `cloud-gpu-orchestration`, `slime-rl-training` -> `llm-rl-frameworks`, `stable-diffusion-image-generation` -> `generate-image`, `tensorboard` -> `experiment-tracking`, `tensorrt-llm` -> `llm-serving`, `torchforge-rl-training` -> `llm-rl-frameworks`, `training-llms-megatron` -> `llm-pretraining-at-scale`, `unsloth` -> `llm-finetuning-frontends`, `verl-rl-training` -> `llm-rl-frameworks`, `weights-and-biases` -> `experiment-tracking`

```text
MIT License

Copyright (c) 2025 Claude AI Research Skills Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
