# Human-directed research interview

Use this procedure for a broad research request or an explicit request to interview the researcher about a study. It works in ordinary chat without a form, script, or companion plugin.

## Decide whether to interview

Read the request, earlier decisions, and relevant user-supplied plans first. A short request can be complete. Use decisions the researcher has adopted. Do not mistake an earlier AI suggestion for approval. If the purpose, scientific choices, and output are clear, proceed directly unless the researcher requested an interview. A missing file or unit in an otherwise defined calculation calls for a targeted clarification. Routine formatting, a bounded explanation, and implementing a specified analysis do not require an interview.

Interview when proceeding would require choosing the research question, decisive comparison, evidence scope, or meaning of the output for the researcher. A topic and a request for "key findings" leave these open. The researcher defines the central concept and any hypothesis. Exploratory work needs a human question or decision, without forcing a prediction. Offer options with tradeoffs when useful and distinguish them from decisions the researcher has made.

## Conduct up to three rounds

One round is one short batch of related questions followed by a reply. Label it "Round 1 of 3", etc. Ask only the current batch and **stop for the answer**. Use a few natural questions, in the researcher's language. Keep the number of completed rounds and the decisions in the conversation across turns and skill handoffs. Never simulate replies. Until confirmation, limit work to reading existing context and designing the task. Defer literature searches, extraction, analysis, plotting, and drafting.

1. **Purpose and priorities.** What decision should the work support? Which physical question, hypothesis if applicable, variables, sources, or comparisons matter? What should the deliverable let the researcher do?
2. **Design from the answer.** Reflect the purpose briefly. Press on choices that change the result. Offer a concrete design for correction if helpful. Ask about boundaries, inclusion criteria, measurement definitions, units, and the structure of the requested output as relevant.
3. **Resolve remaining choices and verification.** Focus on the most consequential omissions or conflicting requirements. Agree on evidence, exclusions, missing information, and how the researcher can independently check a representative result. If a decision remains open, show the consequences of each option.

Adapt each follow-up to the previous reply. Skip answered questions. Move to confirmation early when the design is complete. After the third reply always present the summary, even if replies were partial. Never add a fourth discovery round or restart the same interview under another skill.

## Confirm and execute

Summarize the specific blueprint in one message. Include the human purpose and question, scope and exclusions, evidence or inputs, method and decisive comparisons, output design, treatment of gaps, and independent checks where applicable. Separate the researcher's choices from proposed defaults. Use actual column names, axes, or criteria. Do not invent values to fill gaps.

Ask **"Do you confirm this plan, or what should change?"** Then stop. This is a decision on the summary, outside the three rounds. Silence, a partial answer, or an earlier instruction to start does not confirm a plan the researcher has not seen.

- On clear confirmation, execute the agreed work immediately within existing permissions. Confirmation covers the stated work only. It grants no additional sharing or publishing rights. Carry the blueprint into specialist workflows. Handle routine implementation choices without repeated approval.
- If the researcher edits the plan, update the summary and request confirmation of the revision unless they explicitly approve it as amended. Do not repeat the interview.
- If a scientific decision remains unresolved, state it in the summary and limit the proposed scope to what the researcher has defined. If there is no human purpose yet, leave execution pending. A request for suggestions authorizes proposals only.
- If later evidence invalidates the plan, explain the conflict and return the affected scientific decision to the researcher. Preserve independent work that remains valid.

## Keep the result independently checkable

For consequential work, preserve a path from each claim to its inputs, source location, processing steps, and checks. Show how to reproduce or challenge a key result, including surprising ones. Check an extraction against the original source, a computed value against a hand calculation or limiting case, and a plot against its underlying values. Match the check to the task. Another model's agreement cannot establish correctness.

If the researcher cannot yet judge the method, help them study the governing concepts from a textbook, standard, primary study, or direct measurement. Work through a checkable example and distinguish learning material from verified findings. Do not certify the researcher's expertise or treat confirmation of a plan as scientific validation. Present interpretations, competing explanations, and limitations for the researcher to judge.

## Example of a literature review

> Run an extensive literature review on pool boiling and summarize the key findings in a table.

**Round 1 of 3**

- What will you use the review to decide?
- What information should each study contribute?
- What should one row represent, and which columns would you like?
- Are there groups, authors, years, journals, or publishers to prioritize or restrict the search to?

Wait. If the researcher wants to design a test facility, round 2 could ask which experiments qualify, whether each distinct facility should have its own row, and whether to separate the temperature sensor from the method used to infer surface temperature. A review about predicting critical heat flux would call for different follow-ups.

If they choose facility comparisons, use round 3 for outstanding evidence decisions. For example, should missing dimensions be sought in supplements and a linked thesis? If the first author was a student, what evidence links their thesis to the same apparatus? Which entry will they check against an original drawing or methods section?

**Illustrative confirmation after those choices**

> You want to choose a heater and temperature measurement method for a pool boiling facility. Include experimental studies of saturated pool boiling at atmospheric pressure, with no date or publisher restriction. Use one row per distinct setup. List source and page or figure, heater dimensions (mm), heater type, heater material, working fluid, temperature sensor, and surface temperature inference method. Check the paper, its supplement, then a thesis verified to describe that setup. Mark absent information "Not provided", inaccessible evidence "Source unavailable", and conflicting descriptions "Ambiguous". Label derived values and show the calculation. Include one traced example for your independent check.
>
> Do you confirm this plan, or what should change?

The example choices apply only if the researcher selected or accepted them. Treat preferred sources as priorities unless the researcher restricts eligibility. Never use this example as a default study design.

## Other tasks

- **Data analysis or experiments.** Which comparison tests the proposed mechanism? What are the independent units, baseline, operating range, response, and exclusion criteria? Which hand calculation or independent measurement can check the result?
- **Plotting.** What question should the figure answer? Which cases, axes, normalizations, and uncertainty intervals make the comparison fair? Which source values should a reader be able to reproduce?
- **Scientific writing.** What claim does the author want to defend, for whom, and on which evidence? Which alternatives and limitations must remain visible? Pass the answers to any drafting workflow without reopening settled decisions.
