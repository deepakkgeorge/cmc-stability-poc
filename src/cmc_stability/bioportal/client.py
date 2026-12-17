"""Read-only BioPortal searches and concept lookups using Python's standard library."""

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

BASE_URL = "https://data.bioontology.org"
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"
PREFERENCES_FILE = Path(__file__).resolve().parent / "ontology_preferences.json"


def load_api_key():
    """Prefer the process environment; otherwise read only our local key setting."""
    key = os.environ.get("BIOPORTAL_API_KEY")
    if key is None and ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            name, separator, value = line.strip().partition("=")
            if separator and name.strip() == "BIOPORTAL_API_KEY":
                key = value.strip()
                if len(key) >= 2 and key[0] == key[-1] and key[0] in "\"'":
                    key = key[1:-1]
                break
    if not key or not key.strip():
        raise ValueError(
            "Set BIOPORTAL_API_KEY in .env at the repository root or in the process environment."
        )
    key = key.strip()
    if any(character.isspace() for character in key):
        raise ValueError("BIOPORTAL_API_KEY must not contain whitespace.")
    return key


def get_json(path, params=None):
    url = BASE_URL + path
    if params:
        url += "?" + urlencode(params)
    request = Request(
        url,
        headers={
            "Authorization": "apikey token=" + load_api_key(),
            "Accept": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        messages = {
            401: "Authentication failed. Check your BioPortal key.",
            403: "Access denied. Check your BioPortal key and access permissions.",
            404: "The requested BioPortal resource was not found.",
            429: "BioPortal rate limit reached. Try again later.",
        }
        # Do not echo request headers or server response bodies containing secrets.
        raise ValueError(
            messages.get(error.code, "BioPortal returned HTTP " + str(error.code) + ".")
        ) from None
    except (URLError, TimeoutError):
        raise ValueError("Could not reach BioPortal. Check your connection and retry.") from None
    except (ValueError, UnicodeError):
        raise ValueError("BioPortal returned an unreadable JSON response.") from None


def search_terms(query, ontologies=None, limit=10, *, page=1,
                 exact=False, require_definitions=True, kind="classes"):
    """Return the first page of candidates; retrieval does not imply selection."""
    params = {
        "q": query,
        "require_definitions": str(require_definitions).lower(),
        "require_exact_match": str(exact).lower(),
        "pagesize": limit,
        "page": page,
    }
    if kind == "classes":
        params.update({
            "also_search_obsolete": "false",
            "include": "prefLabel,synonym,definition,oboId,obsolete,matchType",
        })
        endpoint = "/search"
    elif kind == "properties":
        params.update({"property_types": "object", "include": "label,definition,parents"})
        endpoint = "/property_search"
    else:
        raise ValueError("Search kind must be classes or properties.")
    if ontologies:
        params["ontologies"] = ontologies
    return get_json(endpoint, params)


def parse_ontologies(value):
    """Normalize filter acronyms without accepting an empty, unrestricted tier."""
    names = [name.strip().upper() for name in value.split(",")]
    if not names or any(not name for name in names):
        raise ValueError("Each tier must contain non-empty ontology acronyms.")
    if any(not all(c.isalnum() or c in "_-" for c in name) for name in names):
        raise ValueError("Ontology acronyms may contain letters, numbers, _ and -.")
    return list(dict.fromkeys(names))


def load_preferences(path=PREFERENCES_FILE):
    try:
        config = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError("Could not read ontology preferences JSON.") from None
    if not isinstance(config, dict):
        raise ValueError("Ontology preferences must be a JSON object.")
    profiles = config.get("profiles")
    if not isinstance(profiles, dict) or "general" not in profiles:
        raise ValueError("Preferences must define a general profile.")
    external_sources = config.get("external_sources", {})
    if not isinstance(external_sources, dict):
        raise ValueError("External sources must be a JSON object.")
    for name, profile in profiles.items():
        if not isinstance(profile, dict) or not isinstance(profile.get("tiers"), list) or not profile["tiers"]:
            raise ValueError("Each profile must define non-empty tiers: " + name)
        external = profile.get("external_sources", [])
        if not isinstance(external, list) or any(
            not isinstance(source, str) or source not in external_sources for source in external
        ):
            raise ValueError("Profile references an unknown external source: " + name)
        seen = set()
        for tier in profile["tiers"]:
            if not isinstance(tier, list) or not tier or not all(isinstance(x, str) for x in tier):
                raise ValueError("Each tier must be a non-empty acronym list: " + name)
            normalized = parse_ontologies(",".join(tier))
            if normalized != tier or seen.intersection(tier):
                raise ValueError("Use unique uppercase acronyms across profile tiers: " + name)
            seen.update(tier)
    concepts = config.get("concept_profiles", {})
    if not isinstance(concepts, dict) or any(
        not isinstance(value, str) or value not in profiles for value in concepts.values()
    ):
        raise ValueError("Concept preferences reference an unknown profile.")
    return config


def resolve_preferences(config, *, profile=None, concept=None, ontologies=None, tiers=None):
    if concept:
        profile = config.get("concept_profiles", {}).get(concept.upper())
        if not profile:
            raise ValueError("Unknown concept ID. Use C01 through C19 or choose --profile.")
    profile = profile or "general"
    if profile not in config["profiles"]:
        raise ValueError("Unknown profile. Use the profiles command to list choices.")
    selected = config["profiles"][profile]
    chosen = ([parse_ontologies(x) for x in tiers] if tiers else
              [parse_ontologies(ontologies)] if ontologies is not None else selected["tiers"])
    flattened = [name for tier in chosen for name in tier]
    if len(flattened) != len(set(flattened)):
        raise ValueError("An ontology may appear in only one search tier.")
    return profile, chosen, selected.get("external_sources", [])


def normalized_text(value):
    return " ".join(value.split()).casefold() if isinstance(value, str) else ""


def lexical_match(item, query):
    """Exact label/synonym matching is only a transparent retrieval heuristic."""
    values = []
    for key in ("prefLabel", "label", "synonym"):
        value = item.get(key, [])
        values.extend(value if isinstance(value, list) else [value])
    target = normalized_text(query)
    return any(normalized_text(value) == target for value in values)


def search_ontology(query, ontology, *, limit, max_pages, exact,
                    require_definitions, kind):
    collection = []
    total = 0
    page_count = 0
    more = False
    for page in range(1, max_pages + 1):
        response = search_terms(query, ontology, limit, page=page, exact=exact,
                                require_definitions=require_definitions, kind=kind)
        if not isinstance(response, dict) or not isinstance(response.get("collection"), list):
            raise ValueError("BioPortal returned an unexpected search response.")
        collection.extend(response["collection"])
        total = response.get("totalCount", len(collection))
        page_count = page
        more = bool(response.get("nextPage")) or page < response.get("pageCount", 0)
        if not more:
            break
    return {
        "ontology": ontology,
        "total_count": total,
        "pages_fetched": page_count,
        "truncated": more,
        "exact_label_or_synonym_count": len({
            item.get("@id", normalized_text(item.get("prefLabel", item.get("label", ""))))
            for item in collection if lexical_match(item, query)
        }),
        "collection": collection,
    }


def search_with_preferences(query, tiers, *, strategy="preferred", limit=10,
                            max_pages=1, min_exact=1, exact=False,
                            require_definitions=True, kind="classes"):
    if not query.strip():
        raise ValueError("Search query must not be empty.")
    if strategy not in ("preferred", "tiered", "grouped"):
        raise ValueError("Unknown search strategy.")
    groups = []
    exact_ids = set()
    stop_reason = "preferred_tier_only" if strategy == "preferred" else "all_configured_tiers_searched"
    searchable = tiers[:1] if strategy == "preferred" else tiers
    for rank, ontologies in enumerate(searchable, start=1):
        for ontology in ontologies:
            group = search_ontology(query, ontology, limit=limit, max_pages=max_pages,
                                    exact=exact, require_definitions=require_definitions, kind=kind)
            group["tier"] = rank
            group["preference_rank"] = len(groups) + 1
            groups.append(group)
            for item in group["collection"]:
                if lexical_match(item, query):
                    exact_ids.add(item.get("@id", normalized_text(
                        item.get("prefLabel", item.get("label", "")))))
        # Complete the whole tier so every ontology within it has a fair retrieval budget.
        if strategy == "tiered" and len(exact_ids) >= min_exact:
            stop_reason = "exact_label_or_synonym_threshold_reached"
            break
    searched = {group["ontology"] for group in groups}
    return {
        "query": query,
        "kind": kind,
        "strategy": strategy,
        "configured_tiers": tiers,
        "filters": {"exact": exact, "require_definitions": require_definitions,
                    "obsolete_classes_excluded": kind == "classes"},
        "budget": {"page_size_per_ontology": limit, "max_pages_per_ontology": max_pages},
        "tier_stop_min_exact": min_exact if strategy == "tiered" else None,
        "stop_reason": stop_reason,
        "unsearched_ontologies": [name for tier in tiers for name in tier if name not in searched],
        "returned_count": sum(len(group["collection"]) for group in groups),
        "exact_label_or_synonym_count": len(exact_ids),
        "groups": groups,
        "notice": "Ontology preference and lexical matches guide retrieval, not semantic selection. "
                  "Imported terms remain in each source group; returned_count is not a unique-concept count.",
    }


def discover_ontologies(config, show_all=False):
    records = get_json("/ontologies")
    if not isinstance(records, list):
        raise ValueError("BioPortal returned an unexpected ontology catalog.")
    configured = list(dict.fromkeys(name for profile in config["profiles"].values()
                                    for tier in profile["tiers"] for name in tier))
    catalog = {row["acronym"]: row for row in records if isinstance(row, dict) and "acronym" in row}
    return {
        "ontologies": [
            {"acronym": row["acronym"], "name": row.get("name"),
             "links": row.get("links", {})}
            for row in records if show_all or row.get("acronym") in configured
        ],
        "configured_not_listed": [name for name in configured if name not in catalog],
        "notice": "Catalog presence does not verify term coverage, schema axioms or submission version.",
    }


def get_concept(ontology, concept_uri):
    """Retrieve concept details using its ontology acronym and full class URI."""
    return get_json(
        "/ontologies/" + quote(ontology, safe="")
        + "/classes/" + quote(concept_uri, safe=""),
        {"include": "all"},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=PREFERENCES_FILE,
                        help="Ontology preferences JSON (default: beside this script)")
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("search", help="Retrieve candidate ontology terms")
    search.add_argument("query")
    search.add_argument("--strategy", choices=("preferred", "tiered", "grouped"), default="preferred")
    selector = search.add_mutually_exclusive_group()
    selector.add_argument("--profile", help="Source profile from ontology_preferences.json")
    selector.add_argument("--concept", help="Concept inventory ID, e.g. C11")
    sources = search.add_mutually_exclusive_group()
    sources.add_argument("--ontologies", help="Override sources with one ordered tier, e.g. OBI,NCIT")
    sources.add_argument("--tier", action="append", help="Override tiers; repeat in preference order")
    search.add_argument("--limit", type=int, choices=range(1, 101), default=10, metavar="1-100")
    search.add_argument("--max-pages", type=positive_int, default=1,
                        help="Maximum pages per ontology (default: 1)")
    search.add_argument("--min-exact", type=positive_int, default=1,
                        help="Unique lexical matches needed to stop tiered search (default: 1)")
    search.add_argument("--exact", action="store_true", help="Request BioPortal exact matching")
    search.add_argument("--allow-missing-definitions", action="store_true")
    search.add_argument("--kind", choices=("classes", "properties"), default="classes",
                        help="Search classes or object properties")
    commands.add_parser("profiles", help="Show source profiles and concept assignments without network access")
    catalog = commands.add_parser("ontologies", help="Verify configured sources against the BioPortal catalog")
    catalog.add_argument("--all", action="store_true", help="Show the full catalog")
    concept = commands.add_parser("concept", help="Retrieve a candidate's full details")
    concept.add_argument("ontology", help="BioPortal ontology acronym")
    concept.add_argument("uri", help="Full concept URI returned by search")
    args = parser.parse_args()
    try:
        if args.command == "search":
            config = load_preferences(args.config)
            profile, tiers, external = resolve_preferences(
                config, profile=args.profile, concept=args.concept,
                ontologies=args.ontologies, tiers=args.tier)
            result = search_with_preferences(
                args.query, tiers, strategy=args.strategy, limit=args.limit,
                max_pages=args.max_pages, min_exact=args.min_exact, exact=args.exact,
                require_definitions=not args.allow_missing_definitions, kind=args.kind)
            result.update({"profile": profile, "concept": args.concept.upper() if args.concept else None,
                           "external_sources_not_searched": external})
        elif args.command == "concept":
            result = get_concept(args.ontology, args.uri)
        elif args.command == "profiles":
            result = load_preferences(args.config)
        else:
            result = discover_ontologies(load_preferences(args.config), args.all)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, OSError) as error:
        # ValueError messages above are intentionally safe; filesystem errors may
        # include local paths, so report those generically.
        print(str(error) if isinstance(error, ValueError) else "Could not read local configuration.", file=sys.stderr)
        return 1
    return 0


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Must be a positive integer.")
    return number


if __name__ == "__main__":
    raise SystemExit(main())
