# ENA-53-checklist-mapping

**Contact:** Alban Gaignard (CNRS, ORCID [0000-0002-3597-8557](https://orcid.org/0000-0002-3597-8557)) · Nick Juty (University of Manchester, ORCID [0000-0002-2036-8350](https://orcid.org/0000-0002-2036-8350)) · Last updated 2026-12-17

A crosswalk between ENA sample-metadata checklist
[**ERC000053**](https://www.ebi.ac.uk/ena/browser/view/ERC000053) and the
Bioschemas [**BioSample**](https://bioschemas.org/types/BioSample/0.2-DRAFT)
profile (schema.org), plus a tool that applies it to real sample records.

## Motivation

ENA describes every sample with checklist-specific field names — `organism
part`, `collected_by`, `geographic location (latitude)`, … — while Bioschemas,
the schema.org profile for biological samples, is the web standard for
publishing samples as Linked Data. A crosswalk between the two lets an ENA
checklist's metadata be indexed, linked, and reused as schema.org markup
without hand-translating each field. This repository provides the ERC000053 ↔
BioSample crosswalk and a small tool that applies it to a sample record.

## Mapping

The crosswalk aligns each of the 42 ENA ERC000053 fields with a Bioschemas
BioSample / schema.org property, recorded in SSSOM. It was produced in two
stages.

### LLM-based generation

An LLM aligned the ENA fields to the BioSample profile, assigning a confidence
score to each mapping and leaving fields with no good match unmapped.
Predicates are `skos:exactMatch`, `skos:closeMatch`, and `skos:broadMatch`. The
workflow and the verbatim prompts are in [`mapping_process.md`](mapping_process.md).

| Level | Fields | Mapped | Unmapped |
|---|---|---|---|
| Mandatory | 10 | 10 | 0 |
| Recommended | 3 | 3 | 0 |
| Optional | 29 | 17 | 12 |

### Curation

A human curator then reviewed the low-confidence rows (confidence < 0.70) and
the unmapped fields, producing
[`ena_53_to_biosample_sssom-CURATED.csv`](ena_53_to_biosample_sssom-CURATED.csv) — 33
mappings. Curation added 4 fields, removed 1 (`depth`), re-scored 27 of the
29 carried-over confidence values (17 raised, 10 lowered), and corrected
namespace, predicate-direction, and provenance defects. Details in
[`curation_process.md`](curation_process.md).

## Usage

Translate a BioSamples record's `schema:PropertyValue` fields into schema.org /
Bioschemas markup:

```bash
python3 translate_biosamples.py [SAMPLE.ttl] [MAPPING.csv] [OUT.ttl]
```

With no arguments it processes the bundled example — sample **SAMEA116114076**,
a cave sample from Croatia:

```bash
python3 translate_biosamples.py
# reads   sample_data/biosamples-SAMEA116114076.ttl
# uses    ena_53_to_biosample_sssom-CURATED.csv
# writes  sample_data/biosamples-SAMEA116114076-translated.ttl
```

Of the record's 37 fields, 20 are translated to mapped properties — latitude,
longitude and locality fold into a `schema:Place` — while the 17 fields the
mapping does not cover are preserved as `schema:PropertyValue`:

```turtle
bioschemas:locationOfOrigin [ a sc:Place ;
        sc:geo [ a sc:GeoCoordinates ;
                sc:latitude 44.87632 ; sc:longitude 15.57215 ] ;
        sc:name "PLITVICKA JEZERA | MEDEDA SPILJA CAVE" ],
    "Croatia" ;
bioschemas:project "ERGA" ;
bioschemas:sex "NOT COLLECTED" ; …
```

### How the transformation is implemented

The mapping-driven part is a single SPARQL `CONSTRUCT` query. Each matched ENA
field is paired with its mapped property in a `VALUES` clause, rewriting the
generic `PropertyValue` triples into direct `(sample, property, value)`
triples:

```sparql
CONSTRUCT { ?s ?p ?o } WHERE {
  ?s a sc:Sample ; sc:additionalProperty ?pv .
  ?pv sc:name ?n ; sc:value ?o .
  VALUES (?n ?p) { ("organism part" <…/anatomicalStructure>) … }
}
```

Latitude/longitude are folded into `schema:Place > schema:GeoCoordinates`, and
fields absent from the mapping are left untouched. Implementation in
[`translate_biosamples.py`](translate_biosamples.py).

## Files

| Path | Role |
|---|---|
| [`ena_53_to_biosample_sssom-CURATED.csv`](ena_53_to_biosample_sssom-CURATED.csv) | Curated mapping (authoritative) |
| [`ena-bioschemas-crosswalk/ena53_to_biosample_sssom.csv`](ena-bioschemas-crosswalk/ena53_to_biosample_sssom.csv) | LLM-generated mapping |
| [`ena-bioschemas-crosswalk/ena53_to_biosample_sssom.ttl`](ena-bioschemas-crosswalk/ena53_to_biosample_sssom.ttl) | LLM-generated mapping as RDF |
| [`ena-bioschemas-crosswalk/ena53_to_schemaorg_candidates_sssom.csv`](ena-bioschemas-crosswalk/ena53_to_schemaorg_candidates_sssom.csv) | schema.org candidates for the gaps |
| [`ena-bioschemas-crosswalk/ena53_unmapped_fields.csv`](ena-bioschemas-crosswalk/ena53_unmapped_fields.csv) | Unmapped ENA fields |
| [`translate_biosamples.py`](translate_biosamples.py) | Applies the mapping to a sample record |
| [`sample_data/biosamples-SAMEA116114076.ttl`](sample_data/biosamples-SAMEA116114076.ttl) | Example input record (BioSamples) |
| [`sample_data/biosamples-SAMEA116114076-translated.ttl`](sample_data/biosamples-SAMEA116114076-translated.ttl) | Translated output |
| [`mapping_process.md`](mapping_process.md), [`curation_process.md`](curation_process.md) | Process documentation |

## Acknowledgments

We thank [CURATOR NAME] (ORCID [ORCID]) for the manual curation of the SSSOM
mappings ([CURATION DATE]), reviewing the low-confidence matches and resolving
the unmapped fields following the process described in
[`curation_process.md`](curation_process.md).