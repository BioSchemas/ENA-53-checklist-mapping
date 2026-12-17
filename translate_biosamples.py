#!/usr/bin/env python3
"""translate_biosamples.py — BioSamples record -> Bioschemas/schema.org markup.

Driven by the curated ENA-53 -> BioSample SSSOM mapping. The mapping part of
the translation is emitted by a SPARQL CONSTRUCT query (field -> property
bindings supplied as a VALUES clause). Latitude/longitude fold into a
schema:Place > schema:GeoCoordinates; fields the mapping does not cover are
kept as schema:PropertyValue so no data is lost.

Usage:
    python3 translate_biosamples.py [SAMPLE.ttl] [MAPPING.csv] [OUT.ttl]
"""
import csv
import sys
from decimal import Decimal, InvalidOperation

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, XSD

SC = Namespace("http://schema.org/")

CURIE_MAP = {
    "ENA_53": "https://www.ebi.ac.uk/ena/browser/view/ERC000053#",
    "bioschemas": "https://bioschemas.org/",
    "schema": "https://schema.org/",
    "skos": "http://www.w3.org/2004/02/skos/core#",
    "semapv": "https://w3id.org/semapv/vocab/",
    "orcid": "https://orcid.org/",
}


def expand(curie):
    prefix, local = curie.split(":", 1)
    return CURIE_MAP[prefix] + local


def norm(s):
    """Lower-case, turn underscores into spaces, collapse whitespace."""
    return " ".join(str(s).replace("_", " ").lower().split())


def sq(s):
    """Escape a string for use inside a SPARQL double-quoted literal."""
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def dec(s):
    """Typed decimal literal when the value parses as a number, else plain."""
    try:
        Decimal(str(s))
        return Literal(str(s), datatype=XSD.decimal)
    except InvalidOperation:
        return Literal(str(s))


def load_mapping(path):
    """normalised field name -> object CURIE, from an SSSOM CSV."""
    lookup = {}
    with open(path) as f:
        rows = [l for l in f if not l.lstrip().startswith("#")]
    for r in csv.DictReader(rows):
        oid = (r["object_id"] or "").strip()
        if not oid:
            continue
        lookup[norm(r["subject_label"])] = oid
        lookup[norm(r["subject_id"].split(":", 1)[1])] = oid
    return lookup


def translate(sample_path, mapping_path, out_path):
    g = Graph()
    g.parse(sample_path, format="turtle")
    sample = next(g.subjects(RDF.type, SC.Sample), None)
    if sample is None:
        sys.exit(f"no sc:Sample found in {sample_path}")

    lookup = load_mapping(mapping_path)
    location_of_origin = URIRef(expand("bioschemas:locationOfOrigin"))

    values = []            # (field name literal, property IRI) for CONSTRUCT
    unmatched = []
    drop_nodes, drop_refs = set(), set()
    coord, place_name, place_country = {}, None, None

    for pv in g.objects(sample, SC.additionalProperty):
        name, val = g.value(pv, SC.name), g.value(pv, SC.value)
        if name is None:
            continue
        nn = norm(name)
        oid = lookup.get(nn)
        if oid is None:
            unmatched.append(str(name))
            continue
        # this field is translated: drop the generic PropertyValue wrapper
        drop_nodes.add(pv)
        drop_refs.add((sample, SC.additionalProperty, pv))
        words = set(nn.split())
        if "latitude" in nn and not words & {"start", "end"} and "lat" not in coord:
            coord["lat"] = val
        elif "longitude" in nn and not words & {"start", "end"} and "long" not in coord:
            coord["long"] = val
        elif "locality" in nn and place_name is None:
            place_name = val
        elif "country" in nn and place_country is None:
            place_country = val
        else:
            values.append((str(name), expand(oid)))

    # ---- output graph: keep structure + unmatched PropertyValues ----
    out = Graph()
    for pfx, ns in g.namespaces():
        out.bind(pfx, ns, override=True)
    out.bind("bioschemas", Namespace("https://bioschemas.org/"), override=True)
    for t in g:
        if t not in drop_refs and t[0] not in drop_nodes:
            out.add(t)

    # ---- SPARQL CONSTRUCT: the mapping-driven translation ----
    n_construct = 0
    if values:
        pairs = " ".join(f"({sq(n)} <{p}>)" for n, p in values)
        query = (
            "PREFIX sc: <http://schema.org/>\n"
            "CONSTRUCT { ?s ?p ?o } WHERE {\n"
            "  ?s a sc:Sample ; sc:additionalProperty ?pv .\n"
            "  ?pv sc:name ?n ; sc:value ?o .\n"
            f"  VALUES (?n ?p) {{ {pairs} }}\n"
            "}\n"
        )
        for t in g.query(query):
            out.add(t)
            n_construct += 1

    # ---- wrap coordinates and locality in a Place ----
    if coord or place_name is not None:
        place = BNode()
        out.add((place, RDF.type, SC.Place))
        out.add((sample, location_of_origin, place))
        if "lat" in coord and "long" in coord:
            geo = BNode()
            out.add((geo, RDF.type, SC.GeoCoordinates))
            out.add((geo, SC.latitude, dec(coord["lat"])))
            out.add((geo, SC.longitude, dec(coord["long"])))
            out.add((place, SC.geo, geo))
        if place_name is not None:
            out.add((place, SC.name, place_name))

    # ---- country stays a separate locationOfOrigin value ----
    if place_country is not None:
        out.add((sample, location_of_origin, place_country))

    out.serialize(destination=out_path, format="turtle")
    print(f"CONSTRUCT mapping triples : {n_construct}")
    print(f"Place/GeoCoordinates      : lat={'lat' in coord}, long={'long' in coord}, "
          f"name={place_name is not None}, country={place_country is not None}")
    print(f"unmatched kept as Property: {len(unmatched)}")
    print(f"output                    : {out_path} ({len(out)} triples)")


if __name__ == "__main__":
    a = sys.argv[1:]
    translate(
        a[0] if len(a) > 0 else "sample_data/biosamples-SAMEA116114076.ttl",
        a[1] if len(a) > 1 else "ena_53_to_biosample_sssom-CURATED.csv",
        a[2] if len(a) > 2 else "sample_data/biosamples-SAMEA116114076-translated.ttl",
    )