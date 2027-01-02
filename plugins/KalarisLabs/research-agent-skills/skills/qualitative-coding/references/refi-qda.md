# REFI-QDA notes

Read at step 7 (export). Facts and caveats: `facts.yaml` keys `refi-qda.scope`, `refi-qda.codebook.caveat`.

- REFI-QDA lets you move a codebook or a whole project between QDA programs (NVivo, MAXQDA, ATLAS.ti, Dedoose, Quirkos, and others).
  Use it for archiving and for handing the analysis to a colleague on different software.
- This skill's scripts work on CSV, not on REFI-QDA XML. Export CSV from your tool or keep `codings.csv` yourself, and export the
  REFI-QDA Codebook/Project from the software for the archive.
- After an import into a different program, open the codebook and compare code count and hierarchy with the original: the standard
  says import can modify code organisation. Record the comparison in the report.
- Check the Implementation Files page of https://www.qdasoftware.org for which programs and versions support Project vs Codebook export;
  do not assume support. File extension and schema version: [UNVERIFIED] until read there.
- Before archiving, de-identify (use `deidentification-anonymization`): an exported project contains the transcripts.
