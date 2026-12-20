"""Reference validator for Skill-O, the open standard for ontologies in Agent Skills skills.

Checks that an Agent Skills skill which carries an ontology does so as the
specification says, and that skills sharing one ontology carry the same one.
It reads files only: it never fetches anything and never runs anything a skill
contains.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SH, SKOS

SPEC_VERSIONS = {"1.4", "1.3", "1.2", "1.1", "1.0", "0.1"}  # 0.1 is the draft that 1.0 released with the same rules; 1.1
# adds only advice; 1.2 only lets checks pass that wrongly failed; 1.3 only allows extension ontologies beside ontology.ttl;
# 1.4 adds contexts, access roles and required skills, which bind only the skills that use them, and advice on examples
# The one entailment regime an ontology may ask for, with sh:entailment (SHACL 1.0, section 6.1); none is the default.
RDFS_ENTAILMENT = URIRef("http://www.w3.org/ns/entailment/RDFS")
SO = Namespace("https://skill-ontology.ai/ns#")
BREAKS = SO.breaks
# What an invalid example names with so:breaks when its fault is a record outside the skill's context, or one its role may
# not read, rather than a fault a shape catches (Skill-O 1.4).
CONTEXT_RULE, ACCESS_RULE = SO.ContextRule, SO.AccessRule
ODRL = Namespace("http://www.w3.org/ns/odrl/2/")
POLICY_TYPES = {ODRL.Policy, ODRL.Set, ODRL.Offer, ODRL.Agreement}
READ_ACTIONS = {ODRL.read, ODRL.use}  # in ODRL, use includes read
SKILL_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")  # an Agent Skills name
NEW_KEYS = ("context", "access-role", "requires")  # metadata keys added in 1.4
ONTOLOGY_DIR = "ontology"
MAIN_FILE = "ontology.ttl"
ALLOWED_SUFFIXES = {".ttl", ".md"}
SIZE_LIMIT = 512 * 1024
SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
IRI = re.compile(r"^(https?://[^\s<>\"{}|\\^`]+|urn:[a-z0-9][a-z0-9-]{0,31}:\S+)$", re.I)
# SHACL features beyond SHACL Core. Each can run code or queries, so a skill may not carry them.
BEYOND_CORE = {
    "sparql", "SPARQLConstraint", "SPARQLTarget", "SPARQLTargetType", "SPARQLAskValidator",
    "SPARQLSelectValidator", "SPARQLConstraintComponent", "rule", "SPARQLRule", "TripleRule",
    "js", "JSConstraint", "JSTarget", "JSFunction", "JSLibrary", "JSRule", "jsLibrary",
    "jsFunctionName", "select", "ask", "construct", "update", "prefixes", "declare",
}
TERM_TYPES = {OWL.Class, RDFS.Class, OWL.ObjectProperty, OWL.DatatypeProperty,
              OWL.AnnotationProperty, RDF.Property}
# What a skill may say about a term from another namespace without changing its meaning.
NEUTRAL = {RDF.type, RDFS.label, RDFS.comment, RDFS.isDefinedBy, RDFS.seeAlso,
           SKOS.closeMatch, SKOS.exactMatch, SKOS.broadMatch, SKOS.narrowMatch,
           SKOS.relatedMatch, SKOS.definition, SKOS.prefLabel, SKOS.altLabel,
           SKOS.note, SKOS.inScheme, SKOS.topConceptOf}


@dataclass
class Finding:
    level: str  # "error", "warning" or "advice"; advice never fails a check, even with --strict
    path: str
    message: str

    def as_dict(self) -> dict:
        return {"level": self.level, "path": self.path, "message": self.message}


@dataclass
class Skill:
    path: Path
    name: str | None = None
    iri: str | None = None
    version: str | None = None
    graph: Graph | None = None  # the ontology, its extensions, its other files and its imports
    base: Graph | None = None  # what the practice compares: the ontology without its extensions, with the imports they need
    extensions: dict[tuple[str, str], Graph] = field(default_factory=dict)  # (IRI, version) of each extension: its file
    context: str | None = None  # the context the skill works in, from metadata.context (1.4)
    role: str | None = None  # the role it acts as, from metadata.access-role (1.4)
    requires: list[str] = field(default_factory=list)  # the skills it calls, from metadata.requires (1.4)
    owned: tuple[str, ...] = ()  # the namespaces of the ontology and its extensions
    findings: list[Finding] = field(default_factory=list)

    def error(self, message: str, where: Path | None = None) -> None:
        self.findings.append(Finding("error", str(where or self.path), message))

    def warn(self, message: str, where: Path | None = None) -> None:
        self.findings.append(Finding("warning", str(where or self.path), message))

    def advise(self, message: str, where: Path | None = None) -> None:
        self.findings.append(Finding("advice", str(where or self.path), message))


def read_front_matter(text: str) -> tuple[dict | None, str, str | None]:
    """Return the front matter, the body, and a fault if the front matter cannot be read."""
    if not text.startswith("---"):
        return None, text, "SKILL.md does not start with YAML front matter between --- lines"
    parts = text.split("\n---", 1)
    if len(parts) < 2:
        return None, text, "SKILL.md front matter has no closing --- line"
    head = parts[0][3:]
    body = parts[1].split("\n", 1)[1] if "\n" in parts[1] else ""
    try:
        data = yaml.safe_load(head)
    except yaml.YAMLError as exc:
        return None, body, f"SKILL.md front matter is not valid YAML: {exc}"
    if not isinstance(data, dict):
        return None, body, "SKILL.md front matter is not a mapping"
    return data, body, None


def parse(path: Path, skill: Skill) -> Graph | None:
    graph = Graph()
    try:
        graph.parse(path, format="turtle")
    except Exception as exc:  # rdflib raises several exception types for bad Turtle
        skill.error(f"not valid Turtle: {str(exc).splitlines()[0]}", path)
        return None
    return graph


def ontologies_in(graph: Graph) -> set[URIRef]:
    return {s for s in graph.subjects(RDF.type, OWL.Ontology) if isinstance(s, URIRef)}


def check_skill(skill_dir: Path) -> Skill:
    skill = Skill(skill_dir)
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        skill.error("no SKILL.md")
        return skill
    front, body, fault = read_front_matter(skill_md.read_text(encoding="utf-8"))
    if fault:
        skill.error(fault, skill_md)
        return skill
    skill.name = front.get("name")
    metadata = front.get("metadata") or {}
    if not isinstance(metadata, dict):
        skill.error("metadata must be a mapping of string keys to string values", skill_md)
        metadata = {}
    for key, value in metadata.items():
        if key in ("ontology", "ontology-version", "skill-o", *NEW_KEYS) and not isinstance(value, str):
            skill.error(f"metadata.{key} must be a string: quote it, as in {key}: \"{value}\"", skill_md)

    iri = metadata.get("ontology")
    version = metadata.get("ontology-version")
    spec = metadata.get("skill-o")
    folder = skill_dir / ONTOLOGY_DIR

    requires = metadata.get("requires")
    if isinstance(requires, str):
        skill.requires = [r.strip() for r in requires.split(",") if r.strip()]
        for name in skill.requires:
            if not SKILL_NAME.match(name) or len(name) > 64:
                skill.error(f"metadata.requires names {name!r}, which is not a skill name: lower-case letters, digits "
                            "and single hyphens, at most 64 characters, separated by commas", skill_md)
        if skill.name in skill.requires:
            skill.error("metadata.requires names the skill itself", skill_md)
    if iri is None:
        if folder.exists():
            skill.error("has an ontology/ folder but SKILL.md names no ontology in metadata.ontology", skill_md)
        for key in ("ontology-version", "skill-o", "context", "access-role"):
            if key in metadata:
                skill.error(f"metadata.{key} is set but metadata.ontology is not", skill_md)
        return skill  # a plain skill: nothing more to check

    iri, version = str(iri), (str(version) if version is not None else None)
    skill.iri, skill.version = iri, version
    if not IRI.match(iri):
        skill.error(f"metadata.ontology must be an absolute http, https or urn IRI, not {iri!r}", skill_md)
    if version is None:
        skill.error("metadata.ontology-version is required when metadata.ontology is set", skill_md)
    elif not SEMVER.match(version):
        skill.error(f"metadata.ontology-version must be a semantic version such as \"1.0.0\", not {version!r}", skill_md)
    for key, attr in (("context", "context"), ("access-role", "role")):
        value = metadata.get(key)
        if isinstance(value, str):
            if IRI.match(value):
                setattr(skill, attr, value)
            else:
                skill.error(f"metadata.{key} must be an absolute http, https or urn IRI, not {value!r}", skill_md)
    if spec is not None and str(spec) not in SPEC_VERSIONS:
        skill.error(f"metadata.skill-o {spec!r} is not a version of the Skill-O specification "
                    f"this validator knows ({', '.join(sorted(SPEC_VERSIONS))})", skill_md)

    if not folder.is_dir():
        skill.warn("names an ontology but carries no ontology/ folder, so an app working offline "
                   "cannot read the terms or check records", skill_md)
        return skill
    if f"{ONTOLOGY_DIR}/" not in body:
        skill.warn("the SKILL.md body never points to ontology/, so an agent may not know to read it", skill_md)

    check_folder(skill, folder)
    return skill


AIP_FILE = "procedure.aip"
AIP_ONTOLOGY_DIR = "references/ontology"


def check_procedure(proc_dir: Path) -> Skill:
    """Check an AIP procedure folder (procedure.aip) that carries its ontology in references/ontology/.

    AIP has no metadata, so the ontology's IRI and version are read from ontology.ttl itself.
    The procedure's own syntax is for AIP's validator, not this one."""
    skill = Skill(proc_dir, name=f"{proc_dir.name} (AIP)")
    folder = proc_dir / AIP_ONTOLOGY_DIR
    if (proc_dir / ONTOLOGY_DIR).exists():
        skill.error("an AIP procedure may hold only references/, assets/ and scripts/ beside procedure.aip; "
                    f"put the ontology in {AIP_ONTOLOGY_DIR}/", proc_dir / ONTOLOGY_DIR)
    if not folder.is_dir():
        return skill  # a procedure without an ontology: nothing more to check
    main = folder / MAIN_FILE
    if not main.is_file():
        skill.error(f"{AIP_ONTOLOGY_DIR}/ has no {MAIN_FILE}", folder)
        return skill
    graph = parse(main, skill)
    if graph is None:
        return skill
    declared = ontologies_in(graph)
    if len(declared) != 1:
        skill.error(f"{MAIN_FILE} must declare exactly one owl:Ontology (found {len(declared)})", main)
        return skill
    name = next(iter(declared))
    skill.iri = str(name)
    infos = sorted(str(o) for o in graph.objects(name, OWL.versionInfo))
    if len(infos) != 1 or not SEMVER.match(infos[0]):
        skill.error("an AIP procedure has no metadata, so ontology.ttl must give exactly one "
                    "owl:versionInfo, a semantic version such as \"1.0.0\"", main)
        return skill
    skill.version = infos[0]
    text = (proc_dir / AIP_FILE).read_text(encoding="utf-8")
    if f"{AIP_ONTOLOGY_DIR}/" not in text:
        skill.warn(f"procedure.aip never names {AIP_ONTOLOGY_DIR}/ in a Use line, so an agent may not know to read it",
                   proc_dir / AIP_FILE)
    check_folder(skill, folder)
    return skill


def check_folder(skill: Skill, folder: Path) -> None:
    total = 0
    for item in sorted(folder.rglob("*")):
        if item.is_dir():
            continue
        total += item.stat().st_size
        rel = item.relative_to(folder)
        if item.suffix not in ALLOWED_SUFFIXES:
            skill.error("ontology/ may hold only .ttl and .md files", item)
        elif len(rel.parts) > 1 and rel.parts[0] not in ("imports", "examples"):
            skill.error("ontology/ may have only the subfolders imports/ and examples/", item)
        elif rel.parts[0] == "examples" and (len(rel.parts) != 3 or rel.parts[1] not in ("valid", "invalid")) \
                and item.suffix == ".ttl":
            skill.error("example records go in ontology/examples/valid/ or ontology/examples/invalid/", item)
    if total > SIZE_LIMIT:
        skill.warn(f"ontology/ holds {total // 1024} KB; keep it under {SIZE_LIMIT // 1024} KB so an agent can read it", folder)

    main = folder / MAIN_FILE
    if not main.is_file():
        skill.error(f"ontology/ has no {MAIN_FILE}", folder)
        return
    main_graph = parse(main, skill)
    if main_graph is None:
        return
    declared = ontologies_in(main_graph)
    expected = URIRef(skill.iri)
    if expected not in declared:
        skill.error(f"{MAIN_FILE} does not declare <{skill.iri}> a owl:Ontology, as metadata.ontology says it should", main)
    if len(declared) > 1:
        skill.error(f"{MAIN_FILE} declares {len(declared)} ontologies; it must declare exactly one", main)
    if expected in declared:
        infos = {str(o) for o in main_graph.objects(expected, OWL.versionInfo)}
        if skill.version and infos != {skill.version}:
            found = ", ".join(sorted(infos)) or "none"
            skill.error(f"owl:versionInfo must be exactly \"{skill.version}\" to match metadata.ontology-version (found {found})", main)

    whole = Graph()
    for prefix, namespace in main_graph.namespaces():
        whole.bind(prefix, namespace, replace=True)
    whole += main_graph
    base = Graph()
    base += main_graph
    # Any other file at the top may declare an extension: an ontology of its own that builds on the skill's (Skill-O 1.3).
    extensions: dict[URIRef, tuple[Path, Graph, str | None]] = {}
    base_names = {expected, *declared, *(v for n in declared for v in main_graph.objects(n, OWL.versionIRI))}
    for extra in sorted(folder.glob("*.ttl")):
        if extra.name == MAIN_FILE:
            continue
        g = parse(extra, skill)
        if g is None:
            continue
        whole += g
        for prefix, namespace in g.namespaces():
            if prefix not in dict(whole.namespaces()):
                whole.bind(prefix, namespace)
        names = ontologies_in(g)
        if not names:
            base += g  # shapes and terms with no ontology of their own belong to the skill's
            continue
        if len(names) > 1:
            skill.error(f"declares {len(names)} ontologies; a file at the top of ontology/ may declare at most one, "
                        "an extension of the skill's ontology", extra)
            continue
        name = next(iter(names))
        if name in declared or name == expected:
            skill.error(f"declares <{name}>, which {MAIN_FILE} declares; an extension needs an IRI of its own", extra)
            continue
        if name in extensions:
            skill.error(f"declares <{name}>, which {extensions[name][0].name} already declares; "
                        "each extension needs an IRI of its own", extra)
            continue
        infos = sorted(str(o) for o in g.objects(name, OWL.versionInfo))
        version = infos[0] if len(infos) == 1 and SEMVER.match(infos[0]) else None
        if version is None:
            skill.error(f"the extension <{name}> must give exactly one owl:versionInfo, a semantic version "
                        f"such as \"1.0.0\" (found {', '.join(infos) or 'none'})", extra)
        if not set(g.objects(name, OWL.imports)) & base_names:
            skill.warn(f"<{name}> is declared at the top of ontology/, so it is read as an extension of <{skill.iri}>, "
                       "but it does not owl:imports it; an extension should import the ontology it extends, "
                       "and an ontology from elsewhere belongs in ontology/imports/", extra)
        extensions[name] = (extra, g, version)

    available: dict[URIRef, Path] = {}
    carried: dict[URIRef, Graph] = {}  # each ontology in imports/, by IRI and version IRI
    imported = Graph()
    for imp in sorted((folder / "imports").glob("*.ttl")) if (folder / "imports").is_dir() else []:
        g = parse(imp, skill)
        if g is None:
            continue
        names = ontologies_in(g)
        if not names:
            skill.error("a file in ontology/imports/ must declare its owl:Ontology", imp)
        for name in names:
            if name in extensions or name in declared:
                skill.error(f"declares <{name}>, which a file at the top of ontology/ declares too", imp)
            available[name] = imp
            carried[name] = g
            for v in g.objects(name, OWL.versionIRI):
                available[v] = imp
                carried[v] = g
        imported += g
    for name in ontologies_in(main_graph):
        available[name] = main
        for v in main_graph.objects(name, OWL.versionIRI):
            available[v] = main
    for name, (path, g, _) in extensions.items():
        available[name] = path
        for v in g.objects(name, OWL.versionIRI):
            available[v] = path

    for graph in (whole, imported):
        for subject, target in graph.subject_objects(OWL.imports):
            if target not in available:
                skill.error(f"owl:imports <{target}> is not carried in ontology/imports/ or at the top of ontology/; "
                            "a skill must carry every ontology it imports", main)

    def reach(start: Graph) -> set[int]:
        """The files in imports/ that a graph imports, directly or in steps."""
        seen: dict[int, Graph] = {}
        queue = list(start.objects(None, OWL.imports))
        while queue:
            g = carried.get(queue.pop())
            if g is not None and id(g) not in seen:
                seen[id(g)] = g
                queue.extend(g.objects(None, OWL.imports))
        return set(seen)

    # An import that only extensions need is no part of the skill's ontology, so the practice does not compare it.
    only_extensions = set().union(*(reach(g) for _, g, _ in extensions.values())) - reach(base)
    kept: set[int] = set()
    for g in carried.values():
        if id(g) not in only_extensions and id(g) not in kept:
            kept.add(id(g))
            base += g
    if not carried:
        base += imported

    owned = {namespace_of(skill.iri), *(namespace_of(str(n)) for n in extensions)}
    check_shacl_core(skill, whole + imported, main)
    check_terms(skill, whole, main, owned)
    check_taxonomy(skill, whole + imported, main)
    whole += imported
    skill.owned = tuple(owned)
    check_contexts_and_access(skill, whole, main)
    skill.graph = whole
    skill.base = base
    skill.extensions = {(str(n), v): g for n, (_, g, v) in extensions.items() if v}
    check_shapes_and_examples(skill, folder, whole)


def check_shacl_core(skill: Skill, graph: Graph, where: Path) -> None:
    used = set()
    for s, p, o in graph:
        for term in (p, o):
            if isinstance(term, URIRef) and str(term).startswith(str(SH)):
                local = str(term)[len(str(SH)):]
                if local in BEYOND_CORE:
                    used.add(local)
    if used:
        skill.error("shapes must use SHACL Core only; found " + ", ".join(f"sh:{u}" for u in sorted(used)), where)


def namespace_of(iri: str) -> str:
    return iri if iri.endswith(("#", "/")) else iri + "#"


def check_terms(skill: Skill, graph: Graph, where: Path, owned: set[str] | None = None) -> None:
    owned = tuple(owned or {namespace_of(skill.iri)})  # the skill's namespace and those of its extensions
    unlabelled, undescribed, changed = [], [], set()
    for kind in TERM_TYPES:
        for term in graph.subjects(RDF.type, kind):
            if not isinstance(term, URIRef):
                continue
            if str(term).startswith(owned):
                if (term, RDFS.label, None) not in graph:
                    unlabelled.append(term)
                if (term, RDFS.comment, None) not in graph and (term, SKOS.definition, None) not in graph:
                    undescribed.append(term)
    for s, p, _ in graph:
        if isinstance(s, URIRef) and not str(s).startswith(owned) and str(s) != skill.iri \
                and p not in NEUTRAL and not str(p).startswith(str(SH)) \
                and (s, RDF.type, SH.NodeShape) not in graph and (s, RDF.type, SH.PropertyShape) not in graph \
                and (s, RDF.type, OWL.Ontology) not in graph:
            changed.add(s)
    short = lambda terms: ", ".join(sorted(graph.namespace_manager.normalizeUri(t) for t in terms)[:8])
    if unlabelled:
        skill.warn(f"{len(unlabelled)} term(s) have no rdfs:label: {short(unlabelled)}", where)
    if undescribed:
        skill.warn(f"{len(undescribed)} term(s) have no rdfs:comment saying what they mean: {short(undescribed)}", where)
    if changed:
        skill.warn("adds axioms to terms from other namespaces, which changes their meaning for every "
                   f"skill that uses them; specialise them with a term of your own instead: {short(changed)}", where)


CLASS_TYPES = (OWL.Class, RDFS.Class)


def placing_properties(graph: Graph) -> set[URIRef]:
    """dcterms:subject and every property the graph declares, directly or in steps, an rdfs:subPropertyOf it."""
    found, queue = {DCTERMS.subject}, [DCTERMS.subject]
    while queue:
        for sub in graph.subjects(RDFS.subPropertyOf, queue.pop()):
            if isinstance(sub, URIRef) and sub not in found:
                found.add(sub)
                queue.append(sub)
    return found


def check_taxonomy(skill: Skill, graph: Graph, where: Path) -> None:
    """Skill-O 1.1, Taxonomy: the ontology's own classes each fall into a concept of a taxonomy, and what a class names as
    its concept is a skos:Concept. A class without a place is advice, which never fails a check; naming a concept that is
    not one is a warning."""
    own = namespace_of(skill.iri)
    classes = {c for kind in CLASS_TYPES for c in graph.subjects(RDF.type, kind) if isinstance(c, URIRef) and str(c).startswith(own)}
    if not classes:
        return
    placing = placing_properties(graph)
    concepts = set(graph.subjects(RDF.type, SKOS.Concept))
    named = {c: {o for p in placing for o in graph.objects(c, p)} for c in classes}
    wrong = sorted({o for values in named.values() for o in values if o not in concepts}, key=str)
    short = lambda terms: ", ".join(sorted(graph.namespace_manager.normalizeUri(t) if isinstance(t, URIRef) else str(t) for t in terms)[:8])
    if wrong:
        skill.warn(f"a class names as its concept something that is not a skos:Concept the folder declares: {short(wrong)}", where)

    def placed(c: URIRef, seen: set) -> bool:
        if named.get(c):
            return True
        seen.add(c)
        return any(s in classes and s not in seen and placed(s, seen) for s in graph.objects(c, RDFS.subClassOf))

    lone = [c for c in classes if not placed(c, set())]
    schemes = [s for s in graph.subjects(RDF.type, SKOS.ConceptScheme) if str(s).startswith(own)]
    if not schemes and len(lone) == len(classes):
        skill.advise("the ontology carries no taxonomy: declare a skos:ConceptScheme of its own whose concepts name the "
                     "areas of the work, and name each class's concept with dcterms:subject (Skill-O 1.1, Taxonomy)", where)
    elif lone:
        skill.advise(f"{len(lone)} class(es) fall into no concept of the taxonomy: {short(lone)}; name each one's concept "
                     "with dcterms:subject, or a sub-property of it, or make it a subclass of a class that has one", where)


# Skill-O 1.4: contexts, access roles and made-up examples.

def broader_classes(graph: Graph, cls: URIRef) -> set[URIRef]:
    """The class and every class it is an rdfs:subClassOf, directly or in steps."""
    found, queue = {cls}, [cls]
    while queue:
        for sup in graph.objects(queue.pop(), RDFS.subClassOf):
            if isinstance(sup, URIRef) and sup not in found:
                found.add(sup)
                queue.append(sup)
    return found


def broader_properties(graph: Graph, prop: URIRef) -> set[URIRef]:
    found, queue = {prop}, [prop]
    while queue:
        for sup in graph.objects(queue.pop(), RDFS.subPropertyOf):
            if isinstance(sup, URIRef) and sup not in found:
                found.add(sup)
                queue.append(sup)
    return found


def is_class(graph: Graph, term) -> bool:
    return any((term, RDF.type, kind) in graph for kind in CLASS_TYPES)


def is_property(graph: Graph, term) -> bool:
    return any((term, RDF.type, kind) in graph for kind in TERM_TYPES - set(CLASS_TYPES))


@dataclass
class Scope:
    """What a skill may touch: the terms its context includes and the records its access role may read."""
    graph: Graph
    context: URIRef | None
    role: URIRef | None

    def included(self) -> set:
        return set(self.graph.objects(self.context, SO.includes)) if self.context else set()

    def class_in_context(self, cls: URIRef) -> bool:
        return self.context is None or bool(broader_classes(self.graph, cls) & self.included())

    def property_in_context(self, prop: URIRef) -> bool:
        if self.context is None:
            return True
        props = broader_properties(self.graph, prop)
        if props & self.included():
            return True
        domains = {d for p in props for d in self.graph.objects(p, RDFS.domain) if isinstance(d, URIRef)}
        return any(self.class_in_context(d) for d in domains)

    def rules(self, kind: URIRef) -> list[set]:
        """The targets of each permission (or prohibition) that lets the role read, from every ODRL policy in the folder."""
        if self.role is None:
            return []
        out = []
        policies = {s for t in POLICY_TYPES for s in self.graph.subjects(RDF.type, t)}
        for policy in policies:
            for rule in self.graph.objects(policy, kind):
                assignees = set(self.graph.objects(rule, ODRL.assignee)) or set(self.graph.objects(policy, ODRL.assignee))
                actions = set(self.graph.objects(rule, ODRL.action))
                if self.role in assignees and actions & READ_ACTIONS:
                    out.append(set(self.graph.objects(rule, ODRL.target)) or set(self.graph.objects(policy, ODRL.target)))
        return out

    def matches(self, targets: set, term: URIRef, as_class: bool) -> bool:
        terms = broader_classes(self.graph, term) if as_class else broader_properties(self.graph, term)
        labels = {c for t in terms for c in self.graph.objects(t, SO.classification)}
        contexts = {c for c in self.graph.subjects(RDF.type, SO.Context)
                    if set(self.graph.objects(c, SO.includes)) & terms}
        return bool(targets & (terms | labels | contexts))

    def readable(self, term: URIRef, as_class: bool) -> bool:
        if self.role is None:
            return True
        allowed = any(self.matches(t, term, as_class) for t in self.rules(ODRL.permission))
        refused = any(self.matches(t, term, as_class) for t in self.rules(ODRL.prohibition))
        if as_class:
            return allowed and not refused
        # A property no rule names, with no classification of its own, is read with the record it belongs to.
        named = (any(self.matches(t, term, False) for t in self.rules(ODRL.permission) + self.rules(ODRL.prohibition))
                 or any(True for p in broader_properties(self.graph, term) for _ in self.graph.objects(p, SO.classification)))
        return not refused and (allowed or not named)

    def outside(self, records: Graph, owned: tuple[str, ...]) -> list[tuple[str, URIRef, str]]:
        """Each statement in the records that the skill's context leaves out or its role may not read:
        (focus, the rule it breaks, a message)."""
        found = []
        short = self.graph.namespace_manager.normalizeUri
        for focus, cls in records.subject_objects(RDF.type):
            if not isinstance(cls, URIRef) or not is_class(self.graph, cls):
                continue
            if not self.class_in_context(cls):
                found.append((focus, CONTEXT_RULE, f"a record of {short(cls)}, which the context <{self.context}> does not include"))
            if not self.readable(cls, True):
                found.append((focus, ACCESS_RULE, f"a record of {short(cls)}, which the role <{self.role}> may not read"))
        for focus, prop in {(s, p) for s, p, _ in records}:
            if not isinstance(prop, URIRef) or not str(prop).startswith(owned) or not is_property(self.graph, prop):
                continue
            if not self.property_in_context(prop):
                found.append((focus, CONTEXT_RULE, f"{short(prop)}, which the context <{self.context}> does not include"))
            if not self.readable(prop, False):
                found.append((focus, ACCESS_RULE, f"{short(prop)}, which the role <{self.role}> may not read"))
        return found


def scope_of(skill: Skill, graph: Graph) -> Scope:
    return Scope(graph, URIRef(skill.context) if skill.context else None, URIRef(skill.role) if skill.role else None)


def check_contexts_and_access(skill: Skill, graph: Graph, where: Path) -> None:
    """Skill-O 1.4: contexts name declared terms, classifications are concepts, policies name declared targets, and a skill
    that names a context or a role names one the folder declares and grants something."""
    short = lambda terms: ", ".join(sorted(graph.namespace_manager.normalizeUri(t) if isinstance(t, URIRef) else str(t)
                                           for t in terms)[:8])
    contexts = set(graph.subjects(RDF.type, SO.Context))
    for context in contexts:
        members = set(graph.objects(context, SO.includes))
        strangers = {m for m in members if not (is_class(graph, m) or is_property(graph, m))}
        if strangers:
            skill.error(f"the context {short([context])} includes terms the folder does not declare as a class or "
                        f"property: {short(strangers)}", where)
        if not any(is_class(graph, m) for m in members):
            skill.warn(f"the context {short([context])} includes no class, so no record falls within it", where)
    if skill.context and URIRef(skill.context) not in contexts:
        skill.error(f"metadata.context names <{skill.context}>, which the folder does not declare a so:Context", where)

    labelled = set(graph.subjects(SO.classification, None))
    concepts = set(graph.subjects(RDF.type, SKOS.Concept))
    wrong = {o for o in graph.objects(None, SO.classification) if o not in concepts}
    if wrong:
        skill.warn(f"so:classification names something that is not a skos:Concept the folder declares: {short(wrong)}", where)
    if labelled:
        own = skill.owned or (namespace_of(skill.iri),)
        bare = {c for kind in CLASS_TYPES for c in graph.subjects(RDF.type, kind) if isinstance(c, URIRef)
                and str(c).startswith(own)
                and not any(True for b in broader_classes(graph, c) for _ in graph.objects(b, SO.classification))}
        if bare:
            skill.warn(f"{len(bare)} class(es) carry no so:classification, though the ontology classifies others: "
                       f"{short(bare)}", where)

    policies = {s for t in POLICY_TYPES for s in graph.subjects(RDF.type, t)}
    for policy in policies:
        for kind in (ODRL.permission, ODRL.prohibition):
            for rule in graph.objects(policy, kind):
                for target in set(graph.objects(rule, ODRL.target)) | set(graph.objects(policy, ODRL.target)):
                    if not (is_class(graph, target) or is_property(graph, target) or target in contexts
                            or target in concepts):
                        skill.error(f"an access policy names the target {short([target])}, which the folder declares "
                                    "as no class, property, context or concept", where)
    if skill.role:
        scope = scope_of(skill, graph)
        if not scope.rules(ODRL.permission):
            skill.error(f"metadata.access-role names <{skill.role}>, but no ODRL policy in the folder lets that role read "
                        "anything, so every record would be refused", where)


RESERVED_HOSTS = ("example.org", "example.com", "example.net", "localhost")
RESERVED_SUFFIXES = (".example", ".test", ".invalid", ".localhost", ".example.org", ".example.com", ".example.net")
EMAIL = re.compile(r"[\w.+-]+@((?:[\w-]+\.)+[\w-]+)")
PHONE = re.compile(r"\+?\d[\d ()./-]{7,}\d")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def reserved(host: str) -> bool:
    host = host.lower().rstrip(".")
    return host in RESERVED_HOSTS or host.endswith(RESERVED_SUFFIXES)


def check_made_up(skill: Skill, example: Path, data: Graph, graph: Graph) -> None:
    """Skill-O 1.4: examples are made up. Advice that an example names a real address, mailbox or telephone number is a
    warning, which fails only with --strict."""
    from urllib.parse import urlsplit

    owned = skill.owned or (namespace_of(skill.iri),)
    nodes = {n for s, p, o in data for n in (s, o) if isinstance(n, URIRef)} - set(data.objects(None, RDF.type))
    strangers = set()
    for node in nodes:
        text = str(node)
        if text.startswith(owned) or text.lower().startswith("urn:example:") or (node, None, None) in graph \
                or (None, None, node) in graph:
            continue
        if text.lower().startswith("mailto:"):
            continue  # judged as a mailbox below
        host = urlsplit(text).hostname or ""
        if not reserved(host):
            strangers.add(text)
    if strangers:
        skill.warn("an example names addresses that are neither the ontology's nor reserved for examples, which may "
                   f"point to real people or organisations: {', '.join(sorted(strangers)[:5])}; use example.org or "
                   "urn:example: for made-up records", example)
    mailboxes, phones = set(), set()
    for node in {n for _, _, n in data} | nodes:
        text = str(node)
        for match in EMAIL.finditer(text):
            if not reserved(match.group(1)):
                mailboxes.add(match.group(0))
        if isinstance(node, Literal) and node.datatype in (None, URIRef("http://www.w3.org/2001/XMLSchema#string")):
            for match in PHONE.finditer(text):
                value = match.group(0).strip()
                if sum(ch.isdigit() for ch in value) >= 9 and not ISO_DATE.match(value):
                    phones.add(value)
    if mailboxes:
        skill.warn(f"an example holds mailboxes outside the domains reserved for examples: {', '.join(sorted(mailboxes)[:5])}",
                   example)
    if phones:
        skill.warn(f"an example holds what looks like a telephone number: {', '.join(sorted(phones)[:5])}; "
                   "examples should hold made-up data only", example)


def entailment(graph: Graph) -> str:
    """The inference a check applies: RDFS when the ontology asks for it with sh:entailment, otherwise none."""
    return "rdfs" if (None, SH.entailment, RDFS_ENTAILMENT) in graph else "none"


def shacl(records: Graph, graph: Graph, allow_warnings: bool):
    """Check records against the shapes, with the ontology and its imports in the data graph beside them, so that a
    shape can use a fact the ontology states, such as the concept scheme a value is in."""
    from pyshacl import validate

    return validate(records + graph, shacl_graph=graph, inference=entailment(graph), allow_warnings=allow_warnings)


def check_shapes_and_examples(skill: Skill, folder: Path, graph: Graph) -> None:
    from pyshacl import validate
    from pyshacl.errors import ReportableRuntimeError

    asked = {o for o in graph.objects(None, SH.entailment)} - {RDFS_ENTAILMENT}
    if asked:
        skill.error("sh:entailment may name only RDFS (<http://www.w3.org/ns/entailment/RDFS>), not "
                    + ", ".join(f"<{o}>" for o in sorted(asked)), folder / MAIN_FILE)

    scope = scope_of(skill, graph)
    shapes = set(graph.subjects(RDF.type, SH.NodeShape)) | set(graph.subjects(RDF.type, SH.PropertyShape))
    if not shapes:
        skill.warn("the ontology states no SHACL shapes, so records written with it cannot be checked", folder / MAIN_FILE)
        return
    try:
        validate(Graph(), shacl_graph=graph, meta_shacl=True, inference="none")
    except ReportableRuntimeError as exc:
        skill.error(f"the shapes are not well-formed SHACL: {str(exc).splitlines()[0]}", folder / MAIN_FILE)
        return

    for kind, should_conform in (("valid", True), ("invalid", False)):
        for example in sorted((folder / "examples" / kind).glob("*.ttl")):
            data = parse(example, skill)
            if data is None:
                continue
            # An invalid example may name the shapes it breaks with so:breaks; those statements are not part of the record.
            named = {o for o in data.objects(None, BREAKS)}
            data.remove((None, BREAKS, None))
            check_made_up(skill, example, data, graph)
            # A record outside the skill's context, or one its role may not read, is a fault as a shape's result is (1.4).
            outside = scope.outside(data, skill.owned or (namespace_of(skill.iri),))
            # A valid record may draw warnings; a planted fault counts as caught by a result at any severity.
            conforms, report, text = shacl(data, graph, allow_warnings=should_conform)
            if should_conform and not conforms:
                first = next((line.strip() for line in text.splitlines() if "Message:" in line), "see the SHACL report")
                skill.error(f"a valid example does not conform to the shapes ({first})", example)
            if should_conform and outside:
                skill.error(f"a valid example holds {outside[0][2]}", example)
            conforms = conforms and not outside
            if not should_conform and conforms:
                skill.error("an invalid example conforms to the shapes, so the rule it plants a fault "
                            "against does not catch it", example)
            if not should_conform and not conforms and named:
                # A named shape must report at some severity; no other shape may report a violation, since warnings and
                # information are advice that a rich ontology gives often and a planted fault does not set out to test.
                hit, violated = {rule for _, rule, _ in outside}, {rule for _, rule, _ in outside}
                for result in report.objects(None, SH.result):  # top-level results; sh:detail ones explain them
                    source = report.value(result, SH.sourceShape)
                    shapes = {source, *graph.subjects(SH.property, source)}
                    hit |= shapes
                    if report.value(result, SH.resultSeverity) == SH.Violation:
                        violated |= shapes
                short = lambda terms: ", ".join(sorted(graph.namespace_manager.normalizeUri(t) for t in terms))
                if named - hit:
                    skill.error(f"an invalid example says it breaks {short(named - hit)}, but that shape reports nothing", example)
                others = {t for t in violated if isinstance(t, URIRef)} - named
                if others:
                    skill.error(f"an invalid example violates {short(others)} as well as the shapes it names; "
                                "plant one fault at a time", example)


def check_together(skills: list[Skill]) -> tuple[list[Finding], list[dict]]:
    """Skills naming the same ontology and version must carry the same graph; report the practices.
    The comparison leaves out extensions, so one skill may extend a shared ontology without leaving its practice;
    skills that carry the same extension at the same version must carry the same graph for it too."""
    findings: list[Finding] = []
    by_version: dict[tuple[str, str], list[tuple[Skill, Graph]]] = {}
    for s in skills:
        if s.iri and s.version and s.base is not None:
            by_version.setdefault((s.iri, s.version), []).append((s, s.base))
        for key, g in s.extensions.items():
            by_version.setdefault(key, []).append((s, g))
    for (iri, version), group in by_version.items():
        first, first_graph = group[0]
        for other, graph in group[1:]:
            if other is not first and not isomorphic(first_graph, graph):
                findings.append(Finding("error", str(other.path),
                    f"carries a different <{iri}> {version} from {first.path}; skills that name the same "
                    "ontology and version must carry the same graph (raise the version if it changed)"))
    practices: dict[tuple[str, str], list[Skill]] = {}
    for s in skills:
        if s.iri and s.version and SEMVER.match(s.version):
            practices.setdefault((s.iri, s.version.split(".")[0]), []).append(s)
    findings += check_requires(skills)
    groups = [{"ontology": iri, "major": major, "skills": sorted(str(s.name or s.path.name) for s in group),
               "versions": sorted({s.version for s in group})}
              for (iri, major), group in sorted(practices.items()) if len(group) > 1]
    return findings, groups


def check_requires(skills: list[Skill]) -> list[Finding]:
    """Skill-O 1.4: a skill that names the skills it calls in metadata.requires shares their ontology's major version
    where both carry the same ontology, and the calls do not go round in a circle. A required skill the run did not
    find is advice: it may be installed elsewhere."""
    findings: list[Finding] = []
    by_name = {s.name: s for s in skills if isinstance(s.name, str)}
    for s in skills:
        for name in s.requires:
            other = by_name.get(name)
            if other is None:
                findings.append(Finding("advice", str(s.path), f"requires {name!r}, which is not among the skills checked; "
                                        "make sure it is installed beside this one"))
                continue
            if s.iri and s.iri == other.iri and s.version and other.version and SEMVER.match(s.version) \
                    and SEMVER.match(other.version) and s.version.split(".")[0] != other.version.split(".")[0]:
                findings.append(Finding("error", str(s.path),
                    f"requires {name!r}, which carries <{s.iri}> at major version {other.version.split('.')[0]}, "
                    f"not {s.version.split('.')[0]}; a skill and the skills it calls must read each other's records"))
    # A circle of requirements leaves no skill to start from.
    def circle(start: Skill) -> bool:
        seen, queue = set(), list(start.requires)
        while queue:
            name = queue.pop()
            if name == start.name:
                return True
            if name in seen or name not in by_name:
                continue
            seen.add(name)
            queue.extend(by_name[name].requires)
        return False
    for s in skills:
        if s.requires and s.name not in s.requires and circle(s):
            findings.append(Finding("warning", str(s.path), "metadata.requires leads in a circle back to this skill"))
    return findings


def find_skills(paths: list[Path]) -> list[Path]:
    found: list[Path] = []
    for path in paths:
        if (path / "SKILL.md").is_file() or (path / AIP_FILE).is_file():
            found.append(path)
        elif path.is_dir():
            homes = {p.parent for pattern in ("SKILL.md", AIP_FILE) for p in path.rglob(pattern)
                     if ONTOLOGY_DIR not in p.parent.parts[len(path.parts):]}
            found.extend(sorted(homes))
    return found


def run(paths: list[Path]) -> dict:
    dirs = find_skills(paths)
    # A folder with SKILL.md is an Agent Skills skill, even if AIP exported it; one with only procedure.aip is an AIP procedure.
    skills = [check_skill(d) if (d / "SKILL.md").is_file() else check_procedure(d) for d in dirs]
    together, practices = check_together(skills)
    findings = [f for s in skills for f in s.findings] + together
    return {
        "skill_count": len(skills),
        "skills": len(skills),  # the older name for skill_count, kept until 2.0
        "with_ontology": sum(1 for s in skills if s.iri),
        "errors": sum(1 for f in findings if f.level == "error"),
        "warnings": sum(1 for f in findings if f.level == "warning"),
        "advice": sum(1 for f in findings if f.level == "advice"),
        "findings": [f.as_dict() for f in findings],
        "practices": practices,
    }


def run_files(skills: dict[str, dict[str, str]]) -> dict:
    """Check skills held in memory, each a map from a path inside the skill to its text, keyed by the skill's folder name.
    For apps that receive skills as uploads rather than folders. Paths are checked to stay inside their skill."""
    import tempfile

    with tempfile.TemporaryDirectory(prefix="skill-o-") as tmp:
        root = Path(tmp)
        for name, files in skills.items():
            home = (root / name).resolve()
            if home.parent != root.resolve():
                raise ValueError(f"{name!r} is not a plain folder name")
            for rel, text in files.items():
                target = (home / rel).resolve()
                if not target.is_relative_to(home):
                    raise ValueError(f"{rel!r} is outside its skill")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
        result = run([root])
    prefix = str(root) + "/"
    for f in result["findings"]:
        f["path"] = f["path"].replace(prefix, "")
    return result


def load_ontology(home: Path) -> tuple[Skill, Graph | None]:
    """Check one skill or AIP procedure and return it with its whole ontology: terms, shapes and imports."""
    skill = check_skill(home) if (home / "SKILL.md").is_file() else check_procedure(home)
    return skill, skill.graph


def check_records(home: Path, records: list[Path]) -> dict:
    """Check records against the shapes a skill carries, as an agent or app would after the skill writes them."""
    skill, graph = load_ontology(home)
    if graph is None:
        problems = [f["message"] for f in (x.as_dict() for x in skill.findings) if f["level"] == "error"]
        reason = problems[0] if problems else "it carries no ontology"
        return {"skill": str(home), "checked": False, "reason": reason, "conforms": False, "results": []}
    data = Graph()
    for prefix, namespace in graph.namespaces():
        data.bind(prefix, namespace, replace=True)
    for record in records:
        data.parse(record, format="turtle")
        for prefix, namespace in Graph().parse(record, format="turtle").namespaces():
            data.bind(prefix, namespace, replace=True)
    conforms, report, _ = shacl(data, graph, allow_warnings=True)
    short = data.namespace_manager.normalizeUri
    results = []
    # A record outside the skill's context, or one its role may not read, does not conform (Skill-O 1.4).
    for focus, rule, message in scope_of(skill, graph).outside(data, skill.owned or (namespace_of(skill.iri),)):
        conforms = False
        results.append({"severity": "Violation", "focus": short(focus) if isinstance(focus, URIRef) else str(focus),
                        "path": None, "message": f"the records hold {message}"})
    for r in report.subjects(RDF.type, SH.ValidationResult):
        path = report.value(r, SH.resultPath)
        results.append({
            "severity": short(report.value(r, SH.resultSeverity)).split(":")[-1].split("#")[-1],
            "focus": short(report.value(r, SH.focusNode)),
            "path": short(path) if isinstance(path, URIRef) else None,
            "message": str(report.value(r, SH.resultMessage) or "no message"),
        })
    results.sort(key=lambda r: (r["severity"] != "Violation", r["focus"], r["path"] or ""))
    return {"skill": str(home), "ontology": skill.iri, "version": skill.version, "checked": True,
            "conforms": conforms, "results": results}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="skill-o",
        description="Check Agent Skills skills against Skill-O, the open standard for ontologies in skills.")
    sub = parser.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate", help="check one or more skills, or every skill under a folder")
    v.add_argument("paths", nargs="+", type=Path)
    v.add_argument("--json", action="store_true", help="print the result as JSON")
    v.add_argument("--strict", action="store_true", help="treat warnings as errors")
    c = sub.add_parser("check", help="check records against the shapes in a skill's ontology")
    c.add_argument("skill", type=Path, help="the skill (or AIP procedure) whose ontology the records use")
    c.add_argument("records", nargs="+", type=Path, help="Turtle files holding the records")
    c.add_argument("--json", action="store_true", help="print the result as JSON")
    c.add_argument("--strict", action="store_true", help="treat warnings as failures")
    args = parser.parse_args(argv)

    if args.command == "check":
        result = check_records(args.skill, args.records)
        if args.json:
            print(json.dumps(result, indent=2))
        elif not result["checked"]:
            print(f"NOT CHECKED: {result['skill']}: {result['reason']}")
        else:
            for r in result["results"]:
                where = f"{r['focus']} {r['path']}" if r["path"] else r["focus"]
                print(f"{r['severity'].upper()}: {where}: {r['message']}")
            count = sum(1 for r in result["results"] if r["severity"] == "Violation")
            print(f"<{result['ontology']}> {result['version']}: "
                  + ("the records conform." if result["conforms"] else f"{count} violation(s)."))
        if not result["checked"]:
            return 2
        failed = not result["conforms"] or (args.strict and result["results"])
        return 1 if failed else 0

    result = run(args.paths)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for f in result["findings"]:
            print(f"{f['level'].upper()}: {f['path']}: {f['message']}")
        for p in result["practices"]:
            print(f"PRACTICE: <{p['ontology']}> major {p['major']}: {', '.join(p['skills'])}")
        if not result["skill_count"]:
            print("No skills found (a skill is a folder holding SKILL.md).")
        print(f"{result['skill_count']} skill(s), {result['with_ontology']} with an ontology: "
              f"{result['errors']} error(s), {result['warnings']} warning(s)"
              + (f", {result['advice']} piece(s) of advice." if result.get("advice") else "."))
    failed = result["errors"] or (args.strict and result["warnings"]) or not result["skill_count"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
