"""In-memory deterministic fictional CDMO records used by the document generator.

No files are written by this module. Public measurements are not used.
"""
FIELDS = [
    "record_id", "provenance_status", "fictional_product", "source_cdmo",
    "source_batch_id", "source_batch_alias", "source_study_id", "study_arm",
    "source_condition", "pull_value", "pull_unit", "source_attribute",
    "source_value", "source_unit", "source_method", "source_spec_version", "demo_spec_status",
    "source_document_id", "source_location", "synthetic_case_tags",
]

cdmos = {
    "Northstar": {
        "terms": ["Mean particle diameter", "PDI", "Encap. efficiency", "RNA integrity", "Relative potency", "pH", "Osmolality", "Lipid oxidation marker"],
        "units": ["nm", "1", "%", "%", "% of T0", "pH", "mOsm/kg", "ug/mL"],
        "methods": ["DLS-22", "DLS-22", "ENCAP-4", "CE-RNA-3", "CELL-8", "PH-2", "OSM-1", "LIPID-PX-1"],
        "doc_prefix": "NS",
    },
    "Meridian": {
        "terms": ["Particle size", "Dispersity", "RNA encapsulation", "Full length RNA", "Cell expression vs initial", "Acidity", "Osmolarity", "Oxidized lipid"],
        "units": ["Å", "1", "%", "%", "% of T0", "pH", "mOsm/kg", "mg/L"],
        "methods": ["PS-7", "PS-7", "QC-RNA-12", "CE-11", "BIO-3", "PH-MB", "OSM-MB", "OX-LIP-2"],
        "doc_prefix": "MF",
    },
    "Summit": {
        "terms": ["Z-average", "Polydispersity index", "RNA EE", "Intact transcript", "Relative expression", "pH value", "Osmolality result", "Lipid peroxide index"],
        "units": ["nm", "1", "%", "%", "% of T0", "pH", "mOsm/kg", "ug/mL"],
        "methods": ["ZAVG-5", "ZAVG-5", "EE-9", "RNA-CE-4", "TRANS-6", "PH-9", "OSM-3", "PEROX-7"],
        "doc_prefix": "SB",
    },
}

# The ordered readouts are a synthetic source-data set, not proposed specifications.
attrs = ["particle_size", "pdi", "encapsulation", "integrity", "potency", "pH", "osmolality", "lipid_oxidation"]
arms = {
    "LT": ("Long-term frozen", "-20 ± 5 C", [0, 3, 6, 9, 12], "month"),
    "REF": ("Refrigerated hold", "5 ± 3 C", [0, 1, 2, 3], "month"),
    "EXC": ("Temperature excursion", "25 C", [0, 1, 3], "day"),
}

def value_for(cdmo_i, batch_i, arm, t, attr_i):
    base = [111.0, .075, 97.5, 98.0, 100.0, 7.20, 300.0, .40][attr_i]
    # Small deterministic lot/provider offsets make comparisons meaningful.
    offset = (cdmo_i - 1) * [2.0, .006, .5, .7, .8, .025, 3.0, .08][attr_i] + (batch_i - 2) * [1.0, .003, .4, .4, .5, .012, 1.5, .04][attr_i]
    if arm == "LT":
        rates = [1.0, .003, -.12, -.16, -.20, .002, .15, .025]
        drift = rates[attr_i] * t
    elif arm == "REF":
        rates = [2.4, .018, -1.1, -1.4, -1.8, .008, .45, .13]
        drift = rates[attr_i] * t
    else:
        rates = [5.0, .055, -2.8, -3.6, -5.0, .025, 1.1, .35]
        drift = rates[attr_i] * t
    result = base + offset + drift
    if attr_i == 4:
        # A result expressed relative to its own T0 must start at 100%.
        result = 100.0 * (base + offset + drift) / (base + offset)
    if attr_i in (0, 5, 6, 7):
        return round(result, 2)
    if attr_i == 1:
        return round(result, 3)
    return round(result, 1)

rows = []
spec_rows = []
canonical_limits = [
    (None, 150.0), (None, 0.25), (90.0, None), (90.0, None),
    (80.0, None), (6.8, 7.6), (270.0, 330.0), (None, 3.0),
]

def limits_for(cdmo, version, attr_i):
    lower, upper = canonical_limits[attr_i]
    if cdmo == "Meridian" and attr_i == 0 and upper is not None:
        upper *= 10  # local particle-size limit is expressed in angstroms
    if cdmo == "Northstar" and version == "DEMO-2" and attr_i == 0:
        upper = 145.0
    if cdmo == "Meridian" and version == "DEMO-2" and attr_i == 3:
        lower = 91.0
    if cdmo == "Summit" and version == "DEMO-2" and attr_i == 7:
        upper = 2.5
    return lower, upper

for cdmo, config in cdmos.items():
    for version in ("DEMO-1", "DEMO-2"):
        for attr_i, attr in enumerate(attrs):
            lower, upper = limits_for(cdmo, version, attr_i)
            spec_rows.append({
                "spec_id": f"{config['doc_prefix']}-{version}-{attr_i+1}",
                "provenance_status": "synthetic_illustrative", "source_cdmo": cdmo,
                "source_spec_version": version, "source_attribute": config["terms"][attr_i],
                "source_unit": config["units"][attr_i],
                "demo_lower_limit": "" if lower is None else lower,
                "demo_upper_limit": "" if upper is None else upper,
                "notes": "Fictional demo threshold only; not a validated or regulatory specification",
            })

for cdmo_i, (cdmo, config) in enumerate(cdmos.items()):
    for batch_i in range(1, 4):
        batch = f"{config['doc_prefix']}-B{2400 + batch_i + cdmo_i * 10}"
        alias = batch
        if cdmo == "Meridian" and batch_i == 2:
            alias = batch + " / MB-71"  # deliberately conflicting source alias
        for arm, (study_type, condition, pulls, unit) in arms.items():
            study = f"{config['doc_prefix']}-{arm}-24{cdmo_i+1}{batch_i}"
            doc = f"DOC-{config['doc_prefix']}-{arm}-24{cdmo_i+1}{batch_i}"
            for pull_i, t in enumerate(pulls):
                for attr_i, attr in enumerate(attrs):
                    # One explicit missing record demonstrates that absence is retained, not imputed.
                    missing = cdmo == "Summit" and batch_i == 3 and arm == "LT" and t == 0 and attr == "encapsulation"
                    v = "" if missing else value_for(cdmo_i, batch_i, arm, t, attr_i)
                    source_unit = config["units"][attr_i]
                    if v != "" and cdmo == "Meridian" and attr == "particle_size":
                        v = round(v * 10, 1)  # angstrom representation; conversion is a later mapping concern
                    # One synthetic analytical-method transition is visible in source values.
                    method = config["methods"][attr_i]
                    tags = ["synthetic", "trend_case"]
                    if cdmo == "Summit" and attr == "particle_size" and arm == "LT" and t >= 6:
                        method = "ZAVG-5R"
                        tags.append("method_change_comparability_review")
                    if cdmo == "Meridian" and batch_i == 2:
                        tags.append("conflicting_batch_alias_review")
                    if missing:
                        tags.append("missing_baseline_value")
                    if v != "" and cdmo == "Meridian" and attr == "integrity" and arm == "REF" and batch_i == 3 and t == 3:
                        v = round(v - 7.0, 1)
                        tags.append("illustrative_trend_alert")
                    spec_version = "DEMO-1" if pull_i < 2 else "DEMO-2"
                    if pull_i >= 2:
                        tags.append("illustrative_demo_spec_revision")
                    lower, upper = limits_for(cdmo, spec_version, attr_i)
                    demo_status = "within_demo_limit"
                    if missing:
                        demo_status = "not_evaluated_missing"
                    elif lower is not None and v < lower:
                        demo_status = "below_demo_limit"
                        tags.append("outside_demo_spec")
                    elif upper is not None and v > upper:
                        demo_status = "above_demo_limit"
                        tags.append("outside_demo_spec")
                    location = f"Table {1 if arm == 'LT' else 2 if arm == 'REF' else 3}, row {4 + pull_i}, test {attr_i + 1}"
                    rows.append({
                        "record_id": f"SYN-{config['doc_prefix']}-{batch_i}-{arm}-{t}-{attr_i+1}",
                        "provenance_status": "synthetic_illustrative", "fictional_product": "LNP-101",
                        "source_cdmo": cdmo, "source_batch_id": batch, "source_batch_alias": alias,
                        "source_study_id": study, "study_arm": study_type, "source_condition": condition,
                        "pull_value": t, "pull_unit": unit, "source_attribute": config["terms"][attr_i],
                        "source_value": v, "source_unit": source_unit, "source_method": method,
                        "source_spec_version": spec_version, "demo_spec_status": demo_status,
                        "source_document_id": doc,
                        "source_location": location, "synthetic_case_tags": ";".join(tags),
                    })
