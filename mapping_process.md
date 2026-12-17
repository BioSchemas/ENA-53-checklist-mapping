# Mapping process — ENA checklist ERC000053 → Bioschemas BioSample

LLM-assisted workflow that produces the initial SSSOM mapping between ENA
sample-metadata fields (checklist ERC000053) and Bioschemas BioSample /
schema.org properties. This is a first pass; the manual review that makes it
authoritative is described in [`curation_process.md`](curation_process.md).

## Inputs

| Source | Link |
|---|---|
| Bioschemas BioSample type, 0.2-DRAFT | https://bioschemas.org/types/BioSample/0.2-DRAFT |
| ENA checklist ERC000053 field list | https://www.ebi.ac.uk/ena/browser/view/ERC000053 |
| SSSOM specification | https://mapping-commons.github.io/sssom/dev/ |

## Steps

1. **Extract the BioSample profile** — pull BioSample properties and their expected types into JSON. → `biosample_0.2-DRAFT_properties.json`
2. **Load the ENA checklist** — store the 42 fields (10 mandatory, 3 recommended, 29 optional) as JSON. → `ena_checklist_53_metadata.json`
3. **Generate the SSSOM mapping** — align each ENA field to a BioSample property with a confidence score; never invent a mapping. → `ena53_to_biosample_sssom.csv`
4. **Record provenance** — set `mapping_justification`, `author_id`, and a `mapping_tool` column.
5. **Keep the unmapped fields** — retain ENA fields with no BioSample match as rows with empty `object_id`.
6. **Group by requirement level** — order the rows mandatory / recommended / optional.
7. **Propose gap candidates** — for the unmapped fields, suggest schema.org candidates in a separate file. → `ena53_to_schemaorg_candidates_sssom.csv`

## Results

| Level | Fields | Mapped | Unmapped |
|---|---|---|---|
| Mandatory | 10 | 10 | 0 |
| Recommended | 3 | 3 | 0 |
| Optional | 29 | 17 | 12 |

The 12 unmapped fields mark gaps in the BioSample profile (spatial extents,
symbiosis, agent roles, proxy provenance); they were carried into curation.

## Caveats

- **Checklist name** — the metadata calls ERC000053 "ENA binned metagenome", but the fields point to a Tree-of-Life checklist; verify against ENA.
- **`ENA_53:` prefix** — a local namespace; the field IRIs it builds do not resolve.
- **`mapping_date` / `mapping_tool`** — confirm they match the actual session.

## Appendix — verbatim prompts (for reproducibility)

The exact prompts used to generate the mapping automatically, by step.

### Step 1 — Extract the Bioschemas profile

> From this web page https://bioschemas.org/types/BioSample/0.2-DRAFT, can you extract the semantic properties and their related classes into a JSON data structure? Can you store this file in the project?

### Step 2 — Load the ENA checklist

> Here is a list of ENA metadata for the checklist numbered 53: `mandatory_elements = [...]`, `recommended_elements = [...]`, `optional_elements = [...]`. Can you store them in a JSON data structure?

### Step 3 — Generate the SSSOM mapping

> This page https://mapping-commons.github.io/sssom/dev/ describes SSSOM [...]. Here are the column titles: `["subject_id", "subject_label", "predicate_id", "object_id", "object_label", "mapping_justification", "author_id", "confidence", "comment"]`. Can you generate an SSSOM mapping based on all ENA_53_checklist.json as subject_id and the Bioschemas Biosample properties you just extracted? Please report your confidence score for each mapping. [...] Store the SSSOM mapping in a CSV file. Do not invent mapping when they do not exist.

Choices made:
- Predicates: `skos:exactMatch`, `skos:closeMatch`, `skos:broadMatch`
- Prefixes: `ENA_53:` for subjects, `bioschemas:` or `schema:` for objects
- The mapping set metadata (`curie_map`, license, sources) is in a `#`-commented YAML header

### Step 4 — Record LLM provenance

> Can you replace the mapping_justification by "LanguageBasedSimilarityMeasure" to reflect that it was computed by an LLM? Is there any other term for that?

Result: the semapv vocabulary has no `LanguageBasedSimilarityMeasure` term, so `semapv:ManualMappingCuration` was kept; a `mapping_tool` column records the model.

### Step 5 — Keep the unmapped fields

> Can you add to the table with an empty "object_id" the [...] ENA metadata fields that were deliberately left unmapped?

### Step 6 — Group the rows by ENA requirement level

> Can you group the rows in three categories (separate the rows with an empty one) so that it reflects the initial mandatory, recommended, optional elements from ENA?

### Step 7 — Propose schema.org candidates for the gaps

> For each of the 12 unmapped properties, can you propose schema.org candidate properties?

> I would like to have them in a separate CSV file.