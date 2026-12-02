"""Offline checks for retrieval boundaries, tier stopping, pagination and authentication."""

import io
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import client


def payload(label, uri=None, synonyms=None):
    return {"collection": [{"@id": uri or "urn:" + label, "prefLabel": label,
                             "synonym": synonyms or []}],
            "totalCount": 1, "pageCount": 1, "nextPage": None}


class StrategyTests(unittest.TestCase):
    tiers = [["OBI", "AFO"], ["NCIT"]]

    def test_preferred_does_not_search_fallback(self):
        with patch.object(client, "search_terms", return_value=payload("unrelated")) as search:
            result = client.search_with_preferences("specimen", self.tiers)
        self.assertEqual([call.args[1] for call in search.call_args_list], ["OBI", "AFO"])
        self.assertEqual(result["unsearched_ontologies"], ["NCIT"])

    def test_grouped_queries_each_ontology_in_preference_order(self):
        with patch.object(client, "search_terms", return_value=payload("specimen")) as search:
            result = client.search_with_preferences("specimen", self.tiers, strategy="grouped")
        self.assertEqual([call.args[1] for call in search.call_args_list], ["OBI", "AFO", "NCIT"])
        self.assertEqual([group["tier"] for group in result["groups"]], [1, 1, 2])
        self.assertEqual(result["returned_count"], 3)
        self.assertEqual(result["exact_label_or_synonym_count"], 1)

    def test_tiered_finishes_tier_after_exact_synonym(self):
        with patch.object(client, "search_terms", side_effect=[
            payload("sample", synonyms=["Specimen"]), payload("unrelated")
        ]) as search:
            result = client.search_with_preferences(" specimen ", self.tiers, strategy="tiered")
        self.assertEqual(search.call_count, 2)
        self.assertEqual(result["stop_reason"], "exact_label_or_synonym_threshold_reached")
        self.assertEqual(result["unsearched_ontologies"], ["NCIT"])

    def test_broad_hits_do_not_stop_tiered_search(self):
        with patch.object(client, "search_terms", side_effect=[
            payload("personal attribute"), payload("concept attribute"), payload("specimen")
        ]) as search:
            result = client.search_with_preferences("specimen", self.tiers, strategy="tiered")
        self.assertEqual(search.call_count, 3)
        self.assertEqual(result["exact_label_or_synonym_count"], 1)

    def test_imported_duplicates_do_not_inflate_stop_threshold(self):
        with patch.object(client, "search_terms", return_value=payload("specimen", "urn:shared")) as search:
            result = client.search_with_preferences("specimen", self.tiers, strategy="tiered", min_exact=2)
        self.assertEqual(search.call_count, 3)
        self.assertEqual(result["exact_label_or_synonym_count"], 1)
        self.assertEqual(result["stop_reason"], "all_configured_tiers_searched")

    def test_no_exact_match_reports_exhaustion(self):
        with patch.object(client, "search_terms", return_value=payload("unrelated")):
            result = client.search_with_preferences("specimen", self.tiers, strategy="tiered")
        self.assertEqual(result["stop_reason"], "all_configured_tiers_searched")
        self.assertEqual(result["exact_label_or_synonym_count"], 0)

    def test_paging_budget_marks_incomplete_retrieval(self):
        first = dict(payload("one"), nextPage=2, pageCount=3, totalCount=3)
        second = dict(payload("two"), nextPage=3, pageCount=3, totalCount=3)
        with patch.object(client, "search_terms", side_effect=[first, second]) as search:
            result = client.search_with_preferences("sample", [["OBI"]], max_pages=2)
        group = result["groups"][0]
        self.assertTrue(group["truncated"])
        self.assertEqual(group["pages_fetched"], 2)
        self.assertEqual(group["total_count"], 3)
        self.assertEqual([call.kwargs["page"] for call in search.call_args_list], [1, 2])

    def test_auth_or_network_failure_is_not_an_empty_tier(self):
        with patch.object(client, "search_terms", side_effect=ValueError("Authentication failed.")) as search:
            with self.assertRaisesRegex(ValueError, "Authentication failed"):
                client.search_with_preferences("sample", self.tiers, strategy="tiered")
        self.assertEqual(search.call_count, 1)

    def test_empty_query_never_reaches_network(self):
        with patch.object(client, "search_terms") as search:
            with self.assertRaises(ValueError):
                client.search_with_preferences(" ", self.tiers)
        search.assert_not_called()


class ApiAndConfigTests(unittest.TestCase):
    def test_property_search_uses_distinct_endpoint_and_filters(self):
        with patch.object(client, "get_json", return_value={}) as get:
            client.search_terms("has input", "OBI", exact=True,
                                require_definitions=False, kind="properties")
        path, params = get.call_args.args
        self.assertEqual(path, "/property_search")
        self.assertEqual(params["property_types"], "object")
        self.assertEqual(params["require_exact_match"], "true")
        self.assertEqual(params["require_definitions"], "false")
        self.assertNotIn("also_search_obsolete", params)

    def test_class_search_preserves_obsolete_exclusion(self):
        with patch.object(client, "get_json", return_value={}) as get:
            client.search_terms("specimen", "OBI")
        self.assertEqual(get.call_args.args[0], "/search")
        self.assertEqual(get.call_args.args[1]["also_search_obsolete"], "false")

    def test_property_list_labels_support_tiered_stopping(self):
        response = {"collection": [{"@id": "urn:has-input", "label": ["has specified input"]}],
                    "totalCount": 1, "pageCount": 1}
        with patch.object(client, "search_terms", return_value=response) as search:
            result = client.search_with_preferences(
                "has specified input", [["OBI"], ["NCIT"]], kind="properties", strategy="tiered")
        self.assertEqual(search.call_count, 1)
        self.assertEqual(result["exact_label_or_synonym_count"], 1)

    def test_real_configuration_covers_all_inventory_ids(self):
        config = client.load_preferences()
        self.assertEqual(set(config["concept_profiles"]), {"C%02d" % n for n in range(1, 20)})
        name, tiers, external = client.resolve_preferences(config, concept="c11")
        self.assertEqual(name, "sampling")
        self.assertEqual(tiers[0], ["OBI", "AFO"])
        self.assertIn("IOF", external)
        configured = {name for profile in config["profiles"].values() for tier in profile["tiers"] for name in tier}
        self.assertFalse(configured.intersection({"IDMP-O", "IOF", "Pistoia-CMC"}))

    def test_custom_tiers_override_profile_sources(self):
        config = client.load_preferences()
        _, tiers, _ = client.resolve_preferences(config, tiers=["ncit,obi", "CHEBI"])
        self.assertEqual(tiers, [["NCIT", "OBI"], ["CHEBI"]])
        for tiers in (["OBI", "OBI,NCIT"], ["OBI", ""]):
            with self.assertRaises(ValueError):
                client.resolve_preferences(config, tiers=tiers)
        with self.assertRaises(ValueError):
            client.resolve_preferences(config, concept="C99")

    def test_key_only_in_header(self):
        with patch.dict(os.environ, {"BIOPORTAL_API_KEY": "offline-placeholder"}):
            with patch.object(client, "urlopen", return_value=io.BytesIO(b'{}')) as opened:
                client.search_terms("specimen", "OBI")
        request = opened.call_args.args[0]
        self.assertEqual(request.get_header("Authorization"), "apikey token=offline-placeholder")
        self.assertNotIn("offline-placeholder", request.full_url)

    def test_missing_key_stops_without_network(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(client, "ENV_FILE", Path("/nonexistent/bioportal.env")):
            with patch.object(client, "urlopen") as opened:
                with self.assertRaisesRegex(ValueError, "Set BIOPORTAL_API_KEY"):
                    client.search_terms("specimen", "OBI")
                opened.assert_not_called()

    def test_catalog_reports_missing_configured_sources(self):
        config = client.load_preferences()
        with patch.object(client, "get_json", return_value=[{"acronym": "OBI", "name": "Investigations"}]):
            result = client.discover_ontologies(config)
        self.assertEqual(result["ontologies"][0]["acronym"], "OBI")
        self.assertIn("AFO", result["configured_not_listed"])


if __name__ == "__main__":
    unittest.main()
