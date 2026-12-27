# DICOM pointer (out of scope for this skill's scripts)

DICOM files carry identifiers in header attributes, in private tags, and sometimes burned into pixel data
(text overlays on ultrasound, scanned documents). Structural MRI/CT can show the face.

- The normative attribute list is DICOM PS3.15 Annex E, "Attribute Confidentiality Profiles"
  (facts.yaml `dicom.ps3_15_annex_e`). Use the current edition at the URL in facts.yaml.
- pydicom (facts.yaml `pydicom.version`) reads and writes DICOM so you can remove or replace attributes and
  private tags; you implement the profile yourself or use a dedicated tool chosen by your imaging team.
- Pixel-level identifiers and faces need separate handling (OCR checks, defacing tools). Not covered here.
- Use the **pydicom** skill for reading/writing files.

Stop and route DICOM work to the imaging data steward; report status `not-applicable` for this skill.
