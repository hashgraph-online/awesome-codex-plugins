---
name: vision-language-models
description: 'Use pretrained vision-language models in research: CLIP (zero-shot image classification, image-text matching, cross-modal retrieval), BLIP-2 (captioning, visual question answering, image-text matching) and LLaVA (visual instruction chat). Use when labelling images without training data, searching images by text, captioning figures or specimens, or asking questions about images, and when choosing between CLIP, BLIP-2 and LLaVA. Covers the former clip, blip-2-vision-language and llava skills. Not for training a task-specific classifier (use pytorch-lightning or transformers), segmentation (use segment-anything-model) or OCR of documents (use document-to-text).'
license: MIT
compatibility: Python 3.10+; PyTorch with a GPU recommended (CPU works for CLIP on small sets); downloads model weights (network, disk); pin per references/facts.yaml.
metadata:
  version: '1.0'
  category: multimodal-and-emerging
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: vision-language, CLIP, BLIP-2, LLaVA, zero-shot classification, image captioning, VQA
---

# Vision-Language Models

Zero-shot labels are hypotheses. Check them against a human-labelled sample before using them as data.

## When to use / when not
- Labelling, searching, captioning or questioning images with pretrained models and no (or little) task data.
- Not for supervised classifier training, segmentation (`segment-anything-model`) or document OCR (`document-to-text`).

## Which tool
| Situation | Model | Read |
|---|---|---|
| Zero-shot classification into your own label list, image-text similarity, image search | CLIP | `references/clip.md` (+ `clip/applications.md`) |
| Caption images, visual question answering, image-text matching, features | BLIP-2 | `references/blip-2-vision-language.md` (+ `blip-2-vision-language/advanced-usage.md`, `troubleshooting.md`) |
| Multi-turn image conversation, instruction following about images | LLaVA | `references/llava.md` (+ `llava/training.md`) |

Default for labelling: CLIP. Default for open-ended questions about an image: LLaVA.

## Intake

| Input | Why | If missing |
|---|---|---|
| Images: count, source, licence | Licence and privacy | Stop and ask if unclear |
| Task and label set or questions | Defines the gate metric | Ask |
| Hardware | Model size must fit | Ask; run `nvidia-smi` |
| Labelled sample | Accuracy needs ground truth | Ask; default to 20 hand-labelled images |

## Rules
- MUST evaluate on a human-labelled sample from the user's images (at least 50 items, or all if fewer) and report accuracy per class; never present zero-shot output as ground truth.
- MUST write the label list and prompt templates down before running; do not tune them on the evaluation sample.
- MUST NOT process patient, participant or restricted images with hosted services; run locally.
- Do not quote benchmark numbers or training-set sizes from the references as results. Check model ids and current packages in `references/facts.yaml` (open_clip verified 2026-12-22) and on the Hugging Face model page; if a lookup fails, write `[UNVERIFIED: reason]` and keep going.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Installed library version | the installed package | `python -c "import torch; print(torch.__version__)"` | - |
| open clip torch: latest | https://pypi.org/pypi/open-clip-torch/json | re-open the source and compare with the value in `references/facts.yaml` (verified 2026-12-22) | `vision_language_models.open_clip_torch.latest` |

## Procedure
1. Ask: images (n, source, licence), task, label set or questions, hardware, privacy.
2. Choose the model; read its reference.
3. Install pinned in a fresh venv; confirm `python -c "import torch; print(torch.__version__)"`.
4. Run on 10 images and read every output.
5. Run on the labelled sample; compute accuracy; run the gate.
6. Run the full set only after the gate passes.

## Verification gate
On the labelled sample, a script prints accuracy (and per-class recall for classification, or exact/lenient match rate for VQA/captions rated by a human on 20 items). Pass threshold is the user's; if none is given, report the numbers and mark the output `unverified`. Max 2 prompt/label-wording loops on a separate tuning split, then report. Print accuracy with `python -c "print(sum(p == y for p, y in zip(pred, gold)) / len(gold))"` on the labelled sample; the gate fails below the user's threshold, and you must report the number either way.

## Output contract
```
status per claim: verified | unverified | missing
model (id/version) | task | labels/prompts used | n evaluated | accuracy (per class) | failure examples (3) | hardware/time
Not checked: bias across groups, out-of-distribution images
```

## Stop and escalate
| Situation | Action |
|---|---|
| Medical, forensic or high-stakes images | Say these models are not validated for that; ask for expert review. |
| Images include identifiable people | Ask about consent/ethics approval before processing. |
| Accuracy on the sample is low | Report it; suggest supervised training with labelled data. |

## Worked example
Input: "Label 500 microscopy photos with CLIP, zero-shot."
1. Intake: 500 images, licence, label set, GPU, 20 hand-labelled images.
2. Run on 10 images and read every output.
3. Run on the labelled sample and compute accuracy; run the full set only after the gate passes.
Output: accuracy on the sample (n correct / n), per-class recall, model and library versions.
Unverified case: "Is it accurate on the unlabelled 500?" Answer: only the sample is measured; status `unverified`.

## Known traps
- CLIP is sensitive to label wording ("a photo of a {x}" vs plain label); fix the template before evaluating (observed 2026-12-22).
- Captions can describe things that are not in the image (hallucination) (observed 2026-12-22).

## Related skills
| Skill | Switch when |
|---|---|
| segment-anything-model | you need masks, not labels |
| document-to-text | the image is a scanned page |
| pytorch-lightning | training a supervised classifier |
