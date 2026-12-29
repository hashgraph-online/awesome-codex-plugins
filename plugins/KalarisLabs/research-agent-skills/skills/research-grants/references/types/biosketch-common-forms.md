# Biographical Sketch and Current and Pending (Other) Support (Common Forms)

Facts: `nih.common_forms.enforcement` (NIH enforcement from 2026-05-08), `nih.biosketch.common_form_length`. NSF also
uses the Common Forms through SciENcv; read the current PAPPG (`nsf.pappg.current`).

```yaml
section: biosketch
limit: {ref: requirements.sections.biosketch}   # no hard page limit; SciENcv controls length (nih.biosketch.common_form_length)
purpose: "Accurate SciENcv-generated record of training, positions, products and support"
required_moves: [identifying_info_with_orcid, positions_and_education, products, certifications_if_required]
required_inputs: [cv, orcid, products_list, current_and_pending_awards]
forbidden: [publications or awards not in the CV, a hand-formatted document instead of SciENcv output, omitted support]
checks: [every_product_verified, no_placeholder]
```

You cannot create the SciENcv record; the user does. You prepare a data-entry sheet and verify each product with
`citation-verification`. Current and Pending (Other) Support disclosures are certifications by the individual: list
items only from the user's information and mark gaps `[INPUT NEEDED]`. Do not "complete" missing awards.
