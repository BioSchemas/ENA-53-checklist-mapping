# ENA-53-checklist-mapping

**Contact:** Alban Gaignard (CNRS, ORCID [0000-0002-3597-8557](https://orcid.org/0000-0002-3597-8557)) · Nick Juty (University of Manchester, ORCID [0000-0002-2036-8350](https://orcid.org/0000-0002-2036-8350)) · Last updated 2026-12-18

This repository provides a curated crosswalk between the ENA
sample-metadata checklist [**ERC000053**](https://www.ebi.ac.uk/ena/browser/view/ERC000053)
and the [Bioschemas](https://bioschemas.org/) [**BioSample**](https://bioschemas.org/types/BioSample/0.2-DRAFT)
profile ([schema.org](https://schema.org/)), and five composable SPARQL
`CONSTRUCT` queries that apply it to real sample records.
This work was conducted in the
[BioDiv-FAIR-Checker](https://elixir-europe.org/how-we-work/scientific-programme/science/bfsp/biodiv)
project, funded by the [ELIXIR](https://elixir-europe.org/) research
infrastructure's Biodiversity, Food Security and Pathogens
([BFSP](https://elixir-europe.org/internal-projects/commissioned-services/science/biodiversity-security-pathogens))
community.

## Motivation

ENA describes every sample with checklist-specific field names — `organism
part`, `collected_by`, `geographic location (latitude)`, … — while
[Bioschemas](https://bioschemas.org/), the [schema.org](https://schema.org/)
profile for biological samples, is the web standard for
publishing samples as Linked Data. A crosswalk between the two lets an ENA
checklist's metadata be indexed, linked, and reused as [schema.org](https://schema.org/) markup
without hand-translating each field.

## Mapping

The crosswalk aligns each of the 42 ENA ERC000053 fields with a
[Bioschemas](https://bioschemas.org/) BioSample /
[schema.org](https://schema.org/) property, recorded in
[SSSOM](https://mapping-commons.github.io/sssom/) (Simple Standard for Sharing
Ontological Mappings) — a community-driven standard for exchanging semantic
mappings together with their provenance: confidence, justification and
authorship. The authoritative mapping is
[`ena_53_to_biosample_sssom-CURATED.csv`](ena_53_to_biosample_sssom-CURATED.csv);
it was produced in two stages. Each row maps one ENA field to one property;
the columns follow the SSSOM tabular format:

| Column | Content |
|---|---|
| `subject_id` | ENA checklist field, as a CURIE in the local `ENA_53:` namespace |
| `subject_label` | Field name as written in the ENA checklist |
| `predicate_id` | Mapping relation: `skos:exactMatch`, `skos:closeMatch`, `skos:broadMatch` or `skos:relatedMatch` |
| `object_id` | Mapped [Bioschemas](https://bioschemas.org/) / [schema.org](https://schema.org/) property, as a CURIE |
| `object_label` | Name of the mapped property |
| `mapping_justification` | How the mapping was established — a `semapv` term; here `semapv:ManualMappingCuration` |
| `author_id` | ORCID of the curator asserting the row |
| `confidence` | 0–1 estimate of how correct the mapping is |
| `comment` | Free-text notes — here also per-row provenance (the LLM score behind re-scored rows, curator-added rows) |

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

Translate a BioSamples record's
[`schema:PropertyValue`](https://schema.org/PropertyValue) fields into
[schema.org](https://schema.org/) / [Bioschemas](https://bioschemas.org/)
markup by running the five composable SPARQL `CONSTRUCT` queries in
[`sparql/`](sparql/), described with composition notes in
[`sparql/transformation_queries.md`](sparql/transformation_queries.md):

| Query | Role | Mapping knowledge |
|---|---|---|
| [`prune-translated-wrappers.rq`](sparql/prune-translated-wrappers.rq) | drop the `PropertyValue` wrappers of translated fields, keep everything else | field-name list |
| [`fold-geography.rq`](sparql/fold-geography.rq) | fold latitude, longitude and locality into a [`schema:Place`](https://schema.org/Place) > [`schema:GeoCoordinates`](https://schema.org/GeoCoordinates) | name patterns instead of a mapping table |
| [`rewrite-mapping-inline.rq`](sparql/rewrite-mapping-inline.rq) | rewrite mapped fields to their properties via an embedded `VALUES` table | the 29 non-geographic pairs |
| [`rewrite-mapping-as-rdf.rq`](sparql/rewrite-mapping-as-rdf.rq) | same rewrite, joining a mapping loaded as RDF (`owl:Axiom` + `sssom:subject_label`) | the mapping *as data* |
| [`lexical-match.rq`](sparql/lexical-match.rq) | match field names to property names lexically — discovers e.g. `scientific_name` → `scientificName` | vocabulary labels only |

Composing the first three over the source graph reproduces the bundled
translated record exactly (108 triples, graph-isomorphic — verified on the
bundled example, sample **SAMEA116114076**, a cave sample from Croatia;
[`sparql/test_queries.py`](sparql/test_queries.py) runs all five queries and
asserts these numbers, standalone or under pytest). With rdflib:

```python
from rdflib import Graph

g = Graph()
g.parse("sample_data/biosamples-SAMEA116114076.ttl", format="turtle")
out = Graph()
for rq in ("prune-translated-wrappers.rq", "fold-geography.rq",
           "rewrite-mapping-inline.rq"):
    for t in g.query(open(f"sparql/{rq}").read()):
        out.add(t)
out.serialize("out.ttl", format="turtle")
```

Of the record's 37 fields, 20 are translated to mapped properties — latitude,
longitude and locality fold into a [`schema:Place`](https://schema.org/Place) —
while the 17 fields the mapping does not cover are preserved as
[`schema:PropertyValue`](https://schema.org/PropertyValue):

```turtle
bioschemas:locationOfOrigin [ a sc:Place ;
        sc:geo [ a sc:GeoCoordinates ;
                sc:latitude 44.87632 ; sc:longitude 15.57215 ] ;
        sc:name "PLITVICKA JEZERA | MEDEDA SPILJA CAVE" ],
    "Croatia" ;
bioschemas:project "ERGA" ;
bioschemas:sex "NOT COLLECTED" ; …
```

### How the queries work

The mapping rewrite pairs each matched ENA field with its mapped property in
a `VALUES` clause, turning the generic
[`PropertyValue`](https://schema.org/PropertyValue) triples into direct
`(sample, property, value)` triples. In
[`rewrite-mapping-inline.rq`](sparql/rewrite-mapping-inline.rq) the pairs are
a static table — the 29 non-geographic curated mappings, each field in both
its checklist and record spelling — generated from the curated CSV;
regenerate it when the mapping changes:

```sparql
CONSTRUCT { ?s ?p ?o } WHERE {
  ?s a sc:Sample ; sc:additionalProperty ?pv .
  ?pv sc:name ?n ; sc:value ?o .
  VALUES (?n ?p) { ("organism part" <…/anatomicalStructure>) … }
}
```

The geographic folding
([`fold-geography.rq`](sparql/fold-geography.rq)) pulls the location fields
out of their `PropertyValue` wrappers into a
[`schema:Place`](https://schema.org/Place) with nested
[`schema:GeoCoordinates`](https://schema.org/GeoCoordinates). Field
selection is by name pattern — latitude, longitude, locality, country, with
`start`/`end`/`original` variants excluded by rule — and the four canonical
names are exactly those the mapping rewrite excludes, so no field is emitted
twice. The `FILTER`-guarded `BNode()` bindings mint the Place and the
coordinates only when values exist, and the country stays a separate text
value:

```sparql
CONSTRUCT {
  ?sample bioschemas:locationOfOrigin ?place .
  ?place  a sc:Place ;
          sc:geo ?geo ;
          sc:name ?locality .
  ?geo    a sc:GeoCoordinates ;
          sc:latitude ?lat ;
          sc:longitude ?long .
  ?sample bioschemas:locationOfOrigin ?country .
}
WHERE {
  ?sample a sc:Sample .
  OPTIONAL {
    ?sample sc:additionalProperty ?latPV .
    ?latPV sc:name ?f1 ; sc:value ?lat .
    FILTER(regex(?f1, "latitude", "i") && !regex(?f1, "start|end|original", "i"))
  }
  OPTIONAL {
    ?sample sc:additionalProperty ?longPV .
    ?longPV sc:name ?f2 ; sc:value ?long .
    FILTER(regex(?f2, "longitude", "i") && !regex(?f2, "start|end|original", "i"))
  }
  OPTIONAL {
    ?sample sc:additionalProperty ?locPV .
    ?locPV sc:name ?f3 ; sc:value ?locality .
    FILTER(regex(?f3, "locality", "i") && !regex(?f3, "original", "i"))
  }
  OPTIONAL {
    ?sample sc:additionalProperty ?ctryPV .
    ?ctryPV sc:name ?f4 ; sc:value ?country .
    FILTER(regex(?f4, "country", "i") && !regex(?f4, "original", "i"))
  }
  OPTIONAL {
    BIND(BNode() AS ?place)
    FILTER(bound(?lat) || bound(?long) || bound(?locality))
  }
  OPTIONAL {
    BIND(BNode() AS ?geo)
    FILTER(bound(?lat) && bound(?long))
  }
}
```

Fields absent from the mapping are left untouched: the prune query drops
only the wrappers of translated fields, so the record structure and the
preserved `PropertyValue`s pass through as is.

## Files

| Path | Role |
|---|---|
| [`ena_53_to_biosample_sssom-CURATED.csv`](ena_53_to_biosample_sssom-CURATED.csv) | Curated mapping (authoritative) |
| [`ena-bioschemas-crosswalk/ena53_to_biosample_sssom.csv`](ena-bioschemas-crosswalk/ena53_to_biosample_sssom.csv) | LLM-generated mapping |
| [`ena-bioschemas-crosswalk/ena53_to_biosample_sssom.ttl`](ena-bioschemas-crosswalk/ena53_to_biosample_sssom.ttl) | LLM-generated mapping as RDF |
| [`ena-bioschemas-crosswalk/ena53_to_schemaorg_candidates_sssom.csv`](ena-bioschemas-crosswalk/ena53_to_schemaorg_candidates_sssom.csv) | [schema.org](https://schema.org/) candidates for the gaps |
| [`ena-bioschemas-crosswalk/ena53_unmapped_fields.csv`](ena-bioschemas-crosswalk/ena53_unmapped_fields.csv) | Unmapped ENA fields |
| [`sparql/`](sparql/) | Transformation queries: five composable CONSTRUCT queries, docs and tests |
| [`sample_data/biosamples-SAMEA116114076.ttl`](sample_data/biosamples-SAMEA116114076.ttl) | Example input record (BioSamples) |
| [`sample_data/biosamples-SAMEA116114076-translated.ttl`](sample_data/biosamples-SAMEA116114076-translated.ttl) | Translated output |
| [`mapping_process.md`](mapping_process.md), [`curation_process.md`](curation_process.md) | Process documentation |

## Acknowledgments

We thank [CURATOR NAME] (ORCID [ORCID]) for the manual curation of the SSSOM
mappings ([CURATION DATE]), reviewing the low-confidence matches and resolving
the unmapped fields following the process described in
[`curation_process.md`](curation_process.md).