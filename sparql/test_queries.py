#!/usr/bin/env python3
"""test_queries.py — check that the transformation queries actually run.

Executes each query in sparql/ against the bundled sample record
(sample_data/biosamples-SAMEA116114076.ttl) and asserts the verified results
documented in transformation_queries.md:

    fold-geography.rq            8 triples (Place > GeoCoordinates + country)
    lexical-match.rq             12 containment pairs; 2 in exact mode
    rewrite-mapping-inline.rq    16 triples, set-equal to the mapping triples
                                 in the bundled translated TTL
    rewrite-mapping-as-rdf.rq    15 fields (mapping graph merged in)
    prune-translated-wrappers.rq keeps 84 of 164 source triples
    composition                  108 triples, isomorphic to the bundled translated TTL

Usage:
    python3 sparql/test_queries.py    # standalone runner (needs rdflib only)
    pytest sparql/test_queries.py     # also collects under pytest
"""
import os

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF

# rdflib 7.6 calls re.sub with positional arguments, which Python 3.14
# deprecates; the lexical queries trigger it once per row (~20k warnings
# under pytest). The defect is in rdflib, not here — keep the output clean.
# Under pytest a module-level filter is overridden by its warning capture,
# so use the documented marker instead; plain filter otherwise.
try:
    import pytest
    pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")
except ImportError:
    import warnings
    warnings.filterwarnings("ignore", category=DeprecationWarning)

HERE = os.path.dirname(os.path.abspath(__file__))       # <repo>/sparql
ROOT = os.path.dirname(HERE)                             # <repo>

SAMPLE     = os.path.join(ROOT, "sample_data", "biosamples-SAMEA116114076.ttl")
TRANSLATED = os.path.join(ROOT, "sample_data", "biosamples-SAMEA116114076-translated.ttl")
LLM_TTL    = os.path.join(ROOT, "ena-bioschemas-crosswalk", "ena53_to_biosample_sssom.ttl")

QUERIES = ("fold-geography.rq", "lexical-match.rq", "rewrite-mapping-inline.rq",
           "rewrite-mapping-as-rdf.rq", "prune-translated-wrappers.rq")

SC_HTTP  = "http://schema.org/"     # as spelled in the BioSamples export
SC_HTTPS = "https://schema.org/"    # as spelled in the mapping files
BS = "https://bioschemas.org/"
LOO = URIRef(BS + "locationOfOrigin")
SCN = Namespace(SC_HTTP)


def load(path):
    g = Graph()
    g.parse(path, format="turtle")
    return g


def run(name, graph):
    """Execute sparql/<name> against <graph>; return a Graph of the results."""
    out = Graph()
    with open(os.path.join(HERE, name)) as f:
        for t in graph.query(f.read()):
            out.add(t)
    return out


def canon(graph):
    """Copy with literal datatypes/languages stripped, for isomorphism checks."""
    out = Graph()
    for s, p, o in graph:
        out.add((s, p, Literal(str(o)) if isinstance(o, Literal) else o))
    return out


def test_query_files_exist():
    for name in QUERIES:
        assert os.path.exists(os.path.join(HERE, name)), f"missing {name}"


def test_fold_geography():
    g = load(SAMPLE)
    fold = run("fold-geography.rq", g)
    assert len(fold) == 8, f"expected 8 triples, got {len(fold)}"
    # the country stays a separate text value on locationOfOrigin
    countries = {str(o) for o in fold.objects(None, LOO) if isinstance(o, Literal)}
    assert countries == {"Croatia"}, countries
    # one Place node, with GeoCoordinates and the locality name
    places = [o for o in fold.objects(None, LOO) if not isinstance(o, Literal)]
    assert len(places) == 1
    place = places[0]
    assert (place, RDF.type, SCN.Place) in fold
    geos = list(fold.objects(place, SCN.geo))
    assert len(geos) == 1
    geo = geos[0]
    assert {str(o) for o in fold.objects(geo, SCN.latitude)} == {"44.87632"}
    assert {str(o) for o in fold.objects(geo, SCN.longitude)} == {"15.57215"}
    assert {str(o) for o in fold.objects(place, SCN.name)} == \
        {"PLITVICKA JEZERA | MEDEDA SPILJA CAVE"}


def test_lexical_match():
    g = load(SAMPLE)
    with open(os.path.join(HERE, "lexical-match.rq")) as f:
        text = f.read()
    sel = text.replace("CONSTRUCT { ?sample ?property ?value }",
                       "SELECT DISTINCT ?field ?property")
    assert sel != text, "SELECT projection pattern not found in lexical-match.rq"
    # the file as shipped: containment mode
    lex = run("lexical-match.rq", g)
    pairs = {(str(f), str(p)) for f, p in g.query(sel)}
    assert len(lex) == 12, f"expected 12 triples, got {len(lex)}"
    assert len(pairs) == 12, f"expected 12 pairs, got {len(pairs)}"
    assert ("project name", BS + "project") in pairs
    assert ("sample collection method", BS + "collectionMethod") in pairs
    # exact mode: drop the containment term from the FILTER
    exact_sel = sel.replace("FILTER(?nf = ?pn || contains(?nf, ?pn))",
                            "FILTER(?nf = ?pn)")
    exact = {(str(f), str(p)) for f, p in g.query(exact_sel)}
    assert exact == {("sex", BS + "sex"),
                     ("scientific_name", BS + "scientificName")}, exact


def test_rewrite_mapping_inline():
    g = load(SAMPLE)
    base = load(TRANSLATED)
    rw = run("rewrite-mapping-inline.rq", g)
    assert len(rw) == 16, f"expected 16 triples, got {len(rw)}"
    expected = {t for t in base if str(t[1]).startswith(BS) and t[1] != LOO}
    assert set(rw) == expected, \
        "differs from the mapping triples in the bundled translated TTL"


def test_rewrite_mapping_as_rdf():
    g = load(SAMPLE)
    merged = Graph()
    for t in g:
        merged.add(t)
    for t in load(LLM_TTL):
        merged.add(t)
    jn = run("rewrite-mapping-as-rdf.rq", merged)
    assert len(jn) == 15, f"expected 15 triples, got {len(jn)}"
    preds = {str(p) for s, p, o in jn}
    # the LLM pass's pre-curation targets must surface
    assert BS + "studyTitle" in preds, "expected bioschemas:studyTitle"
    assert SC_HTTPS + "contactPoint" in preds, "expected schema:contactPoint"
    assert SC_HTTPS + "isPartOf" in preds, "expected schema:isPartOf"


def test_prune_translated_wrappers():
    g = load(SAMPLE)
    kept = run("prune-translated-wrappers.rq", g)
    assert len(g) == 164, f"source triple count changed: {len(g)}"
    assert len(kept) == 84, f"expected 84 kept triples, got {len(kept)}"
    # the 17 untranslated PropertyValues must survive
    pvs = {s for s, p, o in kept
           if p == RDF.type and str(o) == SC_HTTP + "PropertyValue"}
    assert len(pvs) == 17, f"expected 17 preserved wrappers, got {len(pvs)}"


def test_composition_reproduces_translated_ttl():
    g = load(SAMPLE)
    base = load(TRANSLATED)
    final = Graph()
    for name in ("prune-translated-wrappers.rq", "fold-geography.rq",
                 "rewrite-mapping-inline.rq"):
        for t in run(name, g):
            final.add(t)
    assert len(final) == len(base) == 108, f"{len(final)} vs baseline {len(base)}"
    assert canon(final).isomorphic(canon(base)), \
        "composition is not graph-isomorphic to the bundled translated TTL"


def main():
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    failures = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS  {name}")
        except AssertionError as e:
            failures += 1
            print(f"FAIL  {name}: {e}")
        except Exception as e:  # a broken query file lands here, not in a traceback storm
            failures += 1
            print(f"ERROR {name}: {type(e).__name__}: {e}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
