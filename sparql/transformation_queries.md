# Transformation queries

Five composable `CONSTRUCT` queries that transform a BioSamples record into
Bioschemas/schema.org markup using the curated ENA-53 → BioSample SSSOM
mapping — no CSV parsing and no application code needed at query time.
All five were verified against the bundled sample record
[SAMEA116114076](../sample_data/biosamples-SAMEA116114076.ttl); each query
file also carries its own header comment.

## Composition

The full transformation composes three of the queries over the source graph:

```
result = prune-translated-wrappers ∪ fold-geography ∪ rewrite-mapping-inline
```

On the sample record this reproduces the bundled
[translated TTL](../sample_data/biosamples-SAMEA116114076-translated.ttl)
exactly (108 triples, graph-isomorphic). `rewrite-mapping-as-rdf` can replace
`rewrite-mapping-inline` when the mapping is loaded as RDF; `lexical-match`
is a discovery pass, not part of the verified pipeline.

```python
from rdflib import Graph

g = Graph()
g.parse("../sample_data/biosamples-SAMEA116114076.ttl", format="turtle")
out = Graph()
for rq in ("prune-translated-wrappers.rq", "fold-geography.rq", "rewrite-mapping-inline.rq"):
    for t in g.query(open(rq).read()):
        out.add(t)
out.serialize("out.ttl", format="turtle")
```

## Testing

[`test_queries.py`](test_queries.py) executes all five queries against the
sample record and asserts the verified numbers documented above. It runs
standalone (`python3 sparql/test_queries.py`, needs rdflib only) and is also
collected by pytest.

## The queries

### [prune-translated-wrappers.rq](prune-translated-wrappers.rq)

Emits every triple of the source graph **except** the `PropertyValue` wrapper
triples of translated fields — the declarative replacement for wrapper-dropping
bookkeeping; structure and unmapped fields are preserved automatically.
*Mapping knowledge:* a list of mapped field names (60 literals, both checklist
and record spellings, generated from the curated CSV).
*Verified:* keeps 84 of 164 source triples on the sample.
*Caveat:* the `?o = ?pv` correlation inside the `FILTER NOT EXISTS` is
essential — without it, preserved wrappers are pruned too.

### [fold-geography.rq](fold-geography.rq)

Folds latitude, longitude and locality out of their wrappers into a
`schema:Place` with nested `schema:GeoCoordinates`; the country stays a
separate `bioschemas:locationOfOrigin` text value. Nodes are minted only when
the corresponding values exist (`FILTER`-guarded `BNode()`).
*Mapping knowledge:* no field→property mapping — fields are selected by
name-pattern rules (regex), excluding `start`/`end`/`original` variants.
*Verified:* 8 triples, identical to the geographic folding in the bundled
translated TTL.
*Caveat:* coordinates keep their source string datatype; `xsd:decimal` typing
needs `CAST`, which rdflib does not implement.

### [rewrite-mapping-inline.rq](rewrite-mapping-inline.rq)

Rewrites mapped fields directly to their properties via an embedded `VALUES`
table — a single self-contained artifact, no CSV parsing and no application
code.
*Mapping knowledge:* the 29 non-geographic curated pairs embedded in the query
(52 `VALUES` entries covering both spellings); regenerate when
`../ena_53_to_biosample_sssom-CURATED.csv` changes.
*Verified:* 16 triples on the sample, set-identical to the mapping triples in
the bundled translated TTL.

### [rewrite-mapping-as-rdf.rq](rewrite-mapping-as-rdf.rq)

The same rewrite, but joining the record against the mapping **loaded as RDF**
(`owl:Axiom` reification with `sssom:subject_label` → `owl:annotatedTarget`) —
the mapping becomes Linked Data rather than a file parsed by application code.
Merge the record graph and the mapping graph before querying (see the file
header).
*Mapping knowledge:* the mapping as data — currently the LLM first pass
[ena53_to_biosample_sssom.ttl](../ena-bioschemas-crosswalk/ena53_to_biosample_sssom.ttl);
a curated TTL has not been generated yet, so pre-curation targets
(`studyTitle`, `contactPoint`, `isPartOf`) surface.
*Verified:* 15 fields matched on the sample. Geographic fields are excluded
so `fold-geography.rq` owns them.

### [lexical-match.rq](lexical-match.rq)

A mapping-free lexical matcher: normalises field names and BioSample property
names (lower-case, alphanumeric only) and matches them by equality or
containment, scoped to the profile's 60 properties. The only query here that
can *discover* correspondences no curated file contains.
*Mapping knowledge:* vocabulary labels only.
*Verified:* exact mode → 2 matches (`sex`; **`scientific_name` →
`scientificName` — a gap in the curated mapping**); containment mode → 12
(adds `project name → project` and `sample collection method →
collectionMethod`, correct, but also 8 false positives from generic suffixes
`name`/`url`/`id`/`affiliation`). Review output before use; drop the
`contains(…)` term for exact mode.
