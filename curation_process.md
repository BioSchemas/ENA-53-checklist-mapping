# Curation process

The LLM-generated mapping is a first pass. This document describes the manual
curation that produces the authoritative `ena_53_to_biosample_sssom-CURATED.csv`.
See [`mapping_process.md`](mapping_process.md) for how the initial mapping was generated.

## When curation is needed

- **Low-confidence mappings** — confidence below 0.70 (17 of the 30 generated rows).
- **Unmapped fields** — ENA fields with no BioSample match (12 rows, empty `object_id`).

## Steps

1. **Review low-confidence rows.** Compare the ENA field definition with the Bioschemas property description and expected type, then **confirm**, **downgrade**, **remap**, or **unmap**.
2. **Resolve unmapped fields.** Verify the gap (including parent-class properties), assess the schema.org candidates, then **adopt** a candidate, **leave unmapped**, or **propose a new BioSample property**.
3. **Record the reviewer.** ORCID in `author_id` / `reviewer_id`; date in `review_date`.

## What the curated mapping changed

- **Added 4** previously-unmapped fields: `Latitude_End`, `Longitude_End`, `sample_symbiont_of`, `bio_material`.
- **Removed `depth`** (0.40 confidence).
- **Re-scored** 27 of the 29 carried-over confidence values (17 raised, 10 lowered).
- **Changed 3 targets:** `project_name` `studyTitle`→`project`; `sample_coordinator` `contactPoint`→`submitter`; `sample_derived_from` `isPartOf`→`isRelatedTo`.
- **Fixed the first export** — namespace `schema:`→`bioschemas:`, predicate direction `narrowMatch`→`broadMatch`, and provenance (`semapv:ManualMappingCuration` + ORCID).

The curated file passes `sssom validate`; see the README for the diff summary.