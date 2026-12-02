"""In-memory deterministic fictional CDMO records used by the document generator.

No files are written by this module. Public measurements are not used.

Reported numbers are the rounded mean of three replicates. Each replicate is a
kinetic trend (slow when frozen, faster when warm) plus Gaussian noise from
``random.Random(SEED)``. A handful of sentinel cells are pinned afterwards so
the demo's hard cases stay exact. Relative potency is scaled to the same arm's
own time zero, which is exactly 100.
"""

import calendar
import random
from datetime import date, timedelta

SEED = 20261202
STUDY_START = date(2024, 2, 1)
TEST_LAG_DAYS = 2
REPLICATES = 3

FIELDS = [
    "record_id", "provenance_status", "fictional_product", "source_cdmo",
    "source_batch_id", "source_batch_alias", "source_study_id", "study_arm",
    "source_condition", "pull_value", "pull_unit", "attribute_code", "source_attribute",
    "source_value", "replicate_1", "replicate_2", "replicate_3", "value_decimals",
    "source_unit", "source_method", "source_spec_version", "demo_spec_status",
    "pull_date", "test_date", "source_document_id", "source_location", "synthetic_case_tags",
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

# Canonical readout order. This is a synthetic source-data set, not a specification.
attrs = ["particle_size", "pdi", "encapsulation", "integrity", "potency", "pH", "osmolality", "lipid_oxidation"]
BASE = [111.0, 0.075, 97.5, 98.0, 100.0, 7.20, 300.0, 0.40]
OFF_CDMO = [2.0, 0.006, 0.5, 0.7, 0.8, 0.025, 3.0, 0.08]
OFF_BATCH = [1.0, 0.003, 0.4, 0.4, 0.5, 0.012, 1.5, 0.04]
DECIMALS = [2, 3, 1, 1, 1, 2, 2, 2]
# Replicate-level standard deviation, in the canonical unit (potency: percent of T0).
REPLICATE_SD = [0.55, 0.003, 0.28, 0.22, 0.40, 0.012, 0.70, 0.025]
# Per-step kinetic rates in each arm's own time unit.
# particle and dispersity and lipid rise; encapsulation, integrity and potency
# are first-order decay constants; pH and osmolality drift linearly.
RATES = {
    "LT":      [0.55, 0.0016, 0.0014, 0.0017, 0.0022, 0.001, 0.08, 0.012],
    "REF":     [1.35, 0.0040, 0.0070, 0.0090, 0.0110, 0.004, 0.22, 0.035],
    "EXC":     [1.50, 0.0070, 0.0180, 0.0220, 0.0400, 0.008, 0.35, 0.050],
    "ICH_LT":  [1.70, 0.0050, 0.0100, 0.0140, 0.0160, 0.006, 0.30, 0.045],
    "ICH_INT": [2.20, 0.0065, 0.0140, 0.0200, 0.0240, 0.009, 0.45, 0.070],
    "ICH_ACC": [3.00, 0.0090, 0.0120, 0.0265, 0.0350, 0.014, 0.60, 0.100],
}

ARM_ORDER = ["LT", "REF", "EXC", "ICH_LT", "ICH_INT", "ICH_ACC"]
ARMS = {
    "LT": {
        "study_arm": "Long-term frozen",
        "code": "LT",
        "source_condition": "-20 ± 5 C",
        "display_condition": "-20 ± 5 °C",
        "pulls": [0, 3, 6, 9, 12],
        "pull_unit": "month",
        "pulls_text": "0, 3, 6, 9, 12 months",
        "ich": False,
        "humidity": "ambient, uncontrolled",
    },
    "REF": {
        "study_arm": "Refrigerated hold",
        "code": "REF",
        "source_condition": "5 ± 3 C",
        "display_condition": "5 ± 3 °C",
        "pulls": [0, 1, 2, 3],
        "pull_unit": "month",
        "pulls_text": "0, 1, 2, 3 months",
        "ich": False,
        "humidity": "ambient, uncontrolled",
    },
    "EXC": {
        "study_arm": "Temperature excursion",
        "code": "EXC",
        "source_condition": "25 C",
        "display_condition": "25 °C",
        "pulls": [0, 1, 3],
        "pull_unit": "day",
        "pulls_text": "0, 1, 3 days",
        "ich": False,
        "humidity": "closed container; RH not controlled",
    },
    "ICH_LT": {
        "study_arm": "ICH long-term 25/60",
        "code": "ICHLT",
        "source_condition": "25 ± 2 C / 60 ± 5 %RH",
        "display_condition": "25 ± 2 °C / 60 ± 5 %RH",
        "pulls": [0, 3, 6],
        "pull_unit": "month",
        "pulls_text": "0, 3, 6 months",
        "ich": True,
        "humidity": "60 ± 5 %RH",
    },
    "ICH_INT": {
        "study_arm": "ICH intermediate 30/65",
        "code": "ICHINT",
        "source_condition": "30 ± 2 C / 65 ± 5 %RH",
        "display_condition": "30 ± 2 °C / 65 ± 5 %RH",
        "pulls": [0, 3],
        "pull_unit": "month",
        "pulls_text": "0, 3 months",
        "ich": True,
        "humidity": "65 ± 5 %RH",
    },
    "ICH_ACC": {
        "study_arm": "ICH accelerated 40/75",
        "code": "ICHACC",
        "source_condition": "40 ± 2 C / 75 ± 5 %RH",
        "display_condition": "40 ± 2 °C / 75 ± 5 %RH",
        "pulls": [0, 1, 3],
        "pull_unit": "month",
        "pulls_text": "0, 1, 3 months",
        "ich": True,
        "humidity": "75 ± 5 %RH",
    },
}

# The ICH climatic arms are an extra stress set on one batch. They are not the
# proposed storage condition for this frozen product, and the other CDMOs do
# not run them.
ICH_BATCHES = {("Northstar", "NS-B2401")}
SELECT = {"Northstar": ["NS-B2401"], "Meridian": ["MF-B2412", "MF-B2413"], "Summit": ["SB-B2423"]}

# Curated term map written with the answer keys. Unit conversion is not assay equivalence.
TERM_MAPPINGS = [
    ("Northstar", "Mean particle diameter", "nm", "particle_size", "nm", "1", "broad_readout_group_only", "Unit conversion is exact; measurand and method equivalence not established"),
    ("Northstar", "PDI", "1", "particle_dispersity", "1", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Northstar", "Encap. efficiency", "%", "rna_encapsulation", "%", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Northstar", "RNA integrity", "%", "rna_integrity", "%", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Northstar", "Relative potency", "% of T0", "relative_expression", "% of T0", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Northstar", "pH", "pH", "pH", "pH", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Northstar", "Osmolality", "mOsm/kg", "osmolality", "mOsm/kg", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Northstar", "Lipid oxidation marker", "ug/mL", "lipid_oxidation_readout", "ug/mL", "1", "broad_readout_group_only", "Unit conversion is exact; measurand and method equivalence not established"),
    ("Meridian", "Particle size", "Å", "particle_size", "nm", "0.1", "broad_readout_group_only", "Unit conversion is exact; measurand and method equivalence not established"),
    ("Meridian", "Dispersity", "1", "particle_dispersity", "1", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Meridian", "RNA encapsulation", "%", "rna_encapsulation", "%", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Meridian", "Full length RNA", "%", "rna_integrity", "%", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Meridian", "Cell expression vs initial", "% of T0", "relative_expression", "% of T0", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Meridian", "Acidity", "pH", "pH", "pH", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Meridian", "Osmolarity", "mOsm/kg", "osmolality", "mOsm/kg", "1", "unresolved_label_unit_conflict", "Do not apply concept mapping until label/unit conflict is resolved"),
    ("Meridian", "Oxidized lipid", "mg/L", "lipid_oxidation_readout", "ug/mL", "1", "broad_readout_group_only", "Unit conversion is exact; measurand and method equivalence not established"),
    ("Summit", "Z-average", "nm", "particle_size", "nm", "1", "broad_readout_group_only", "Unit conversion is exact; measurand and method equivalence not established"),
    ("Summit", "Polydispersity index", "1", "particle_dispersity", "1", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Summit", "RNA EE", "%", "rna_encapsulation", "%", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Summit", "Intact transcript", "%", "rna_integrity", "%", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Summit", "Relative expression", "% of T0", "relative_expression", "% of T0", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Summit", "pH value", "pH", "pH", "pH", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Summit", "Osmolality result", "mOsm/kg", "osmolality", "mOsm/kg", "1", "synthetic_poc_candidate", "Preserve method; no between-assay equivalence is asserted"),
    ("Summit", "Lipid peroxide index", "ug/mL", "lipid_oxidation_readout", "ug/mL", "1", "broad_readout_group_only", "Unit conversion is exact; measurand and method equivalence not established"),
]


def arms_for(cdmo, batch_id):
    """Arm definitions for one batch, in protocol order."""
    include_ich = (cdmo, batch_id) in ICH_BATCHES
    return [(key, ARMS[key]) for key in ARM_ORDER if include_ich or not ARMS[key]["ich"]]


def shift_months(start, months):
    months = int(months)
    year = start.year + (start.month - 1 + months) // 12
    month = (start.month - 1 + months) % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def pull_and_test_dates(pull_unit, nominal):
    if pull_unit == "month":
        pulled = shift_months(STUDY_START, nominal)
    elif pull_unit == "day":
        pulled = STUDY_START + timedelta(days=int(nominal))
    else:
        raise ValueError(pull_unit)
    tested = pulled + timedelta(days=TEST_LAG_DAYS)
    return pulled.isoformat(), tested.isoformat()


def _rate(cdmo_i, batch_i, arm, attr_i):
    scale = 1.0 + 0.08 * (cdmo_i - 1) + 0.05 * (batch_i - 2)
    return RATES[arm][attr_i] * scale


def kinetic_level(cdmo_i, batch_i, arm, t, attr_i):
    """Noise-free level in the canonical unit. Potency is still absolute here."""
    base = BASE[attr_i] + (cdmo_i - 1) * OFF_CDMO[attr_i] + (batch_i - 2) * OFF_BATCH[attr_i]
    k = _rate(cdmo_i, batch_i, arm, attr_i)
    t = float(t)
    if attr_i in (0, 1, 7):
        return base + k * t + 0.08 * k * t * t
    if attr_i in (2, 3, 4):
        return base * (2.718281828 ** (-k * t))
    return base + k * t


def value_for(cdmo_i, batch_i, arm, t, attr_i, rng):
    """Return ``(mean, [rep, rep, rep])`` before unit conversion and display rounding.

    ``rng`` must be the shared ``random.Random(SEED)`` used for the whole run.
    Three Gaussian draws are consumed on every call, including time-zero potency.
    """
    noises = [rng.gauss(0.0, REPLICATE_SD[attr_i]) for _ in range(REPLICATES)]
    level = kinetic_level(cdmo_i, batch_i, arm, t, attr_i)
    if attr_i == 4:
        origin = kinetic_level(cdmo_i, batch_i, arm, 0, attr_i)
        if int(t) == 0:
            reps = [100.0, 100.0, 100.0]
        else:
            relative = 100.0 * level / origin
            reps = [relative + noise for noise in noises]
    else:
        reps = [level + noise for noise in noises]
    return sum(reps) / len(reps), reps


def _format(value, digits):
    return f"{float(value):.{int(digits)}f}"


def _tag_join(tags):
    seen = []
    for tag in tags:
        if tag and tag not in seen:
            seen.append(tag)
    return ";".join(seen)


def _apply_status(row, lower, upper):
    if row["source_value"] == "":
        row["demo_spec_status"] = "not_evaluated_missing"
        return
    value = float(row["source_value"])
    tags = [tag for tag in row["synthetic_case_tags"].split(";") if tag not in ("outside_demo_spec",)]
    if lower is not None and value < lower:
        row["demo_spec_status"] = "below_demo_limit"
        tags.append("outside_demo_spec")
    elif upper is not None and value > upper:
        row["demo_spec_status"] = "above_demo_limit"
        tags.append("outside_demo_spec")
    else:
        row["demo_spec_status"] = "within_demo_limit"
    row["synthetic_case_tags"] = _tag_join(tags)


def _pin(row, value, lower, upper, *extra_tags):
    digits = int(row["value_decimals"])
    pinned = round(float(value), digits)
    delta = 10 ** (-digits)
    row["source_value"] = _format(pinned, digits)
    row["replicate_1"] = _format(pinned - delta, digits)
    row["replicate_2"] = _format(pinned, digits)
    row["replicate_3"] = _format(pinned + delta, digits)
    tags = [tag for tag in row["synthetic_case_tags"].split(";") if tag]
    tags.extend(extra_tags)
    row["synthetic_case_tags"] = _tag_join(tags)
    _apply_status(row, lower, upper)


def limits_for(cdmo, version, attr_i):
    canonical_limits = [
        (None, 150.0), (None, 0.25), (90.0, None), (90.0, None),
        (80.0, None), (6.8, 7.6), (270.0, 330.0), (None, 3.0),
    ]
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


def _find(records, **wanted):
    hits = [row for row in records if all(row[key] == value for key, value in wanted.items())]
    if len(hits) != 1:
        raise RuntimeError((wanted, len(hits)))
    return hits[0]


rows = []
spec_rows = []
_rng = random.Random(SEED)

for cdmo, config in cdmos.items():
    for version in ("DEMO-1", "DEMO-2"):
        for attr_i, attr in enumerate(attrs):
            lower, upper = limits_for(cdmo, version, attr_i)
            spec_rows.append({
                "spec_id": f"{config['doc_prefix']}-{version}-{attr_i + 1}",
                "provenance_status": "synthetic_illustrative",
                "source_cdmo": cdmo,
                "source_spec_version": version,
                "source_attribute": config["terms"][attr_i],
                "attribute_code": attr,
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
            alias = batch + " / MB-71"  # deliberately unresolved source alias, not a merge
        for arm_key, arm in arms_for(cdmo, batch):
            study = f"{config['doc_prefix']}-{arm['code']}-24{cdmo_i + 1}{batch_i}"
            doc = f"DOC-{config['doc_prefix']}-{arm['code']}-24{cdmo_i + 1}{batch_i}"
            for pull_i, t in enumerate(arm["pulls"]):
                pull_date, test_date = pull_and_test_dates(arm["pull_unit"], t)
                for attr_i, attr in enumerate(attrs):
                    missing = cdmo == "Summit" and batch_i == 3 and arm_key == "LT" and t == 0 and attr == "encapsulation"
                    _mean, replicates = value_for(cdmo_i, batch_i, arm_key, t, attr_i, _rng)
                    digits = DECIMALS[attr_i]
                    if cdmo == "Meridian" and attr == "particle_size":
                        replicates = [value * 10 for value in replicates]
                        digits = 1
                    replicates = [round(value, 4) for value in replicates]
                    reported = round(sum(replicates) / len(replicates), digits)
                    method = config["methods"][attr_i]
                    tags = ["synthetic", "kinetic_replicates"]
                    if arm["ich"]:
                        tags.append("ich_stress_arm")
                    if cdmo == "Summit" and attr == "particle_size" and arm_key == "LT" and t >= 6:
                        method = "ZAVG-5R"
                        tags.append("method_change_comparability_review")
                    if cdmo == "Meridian" and batch_i == 2:
                        tags.append("conflicting_batch_alias_review")
                    if missing:
                        tags.append("missing_baseline_value")
                    spec_version = "DEMO-1" if pull_i < 2 else "DEMO-2"
                    if pull_i >= 2:
                        tags.append("illustrative_demo_spec_revision")
                    lower, upper = limits_for(cdmo, spec_version, attr_i)
                    location = f"Table {1 if arm_key == 'LT' else 2 if arm_key == 'REF' else 3}, row {4 + pull_i}, test {attr_i + 1}"
                    row = {
                        "record_id": f"SYN-{config['doc_prefix']}-{batch_i}-{arm_key}-{t}-{attr_i + 1}",
                        "provenance_status": "synthetic_illustrative",
                        "fictional_product": "LNP-101",
                        "source_cdmo": cdmo,
                        "source_batch_id": batch,
                        "source_batch_alias": alias,
                        "source_study_id": study,
                        "study_arm": arm["study_arm"],
                        "source_condition": arm["source_condition"],
                        "pull_value": t,
                        "pull_unit": arm["pull_unit"],
                        "attribute_code": attr,
                        "source_attribute": config["terms"][attr_i],
                        "source_value": "" if missing else _format(reported, digits),
                        "replicate_1": "" if missing else _format(replicates[0], 4),
                        "replicate_2": "" if missing else _format(replicates[1], 4),
                        "replicate_3": "" if missing else _format(replicates[2], 4),
                        "value_decimals": digits,
                        "source_unit": config["units"][attr_i],
                        "source_method": method,
                        "source_spec_version": spec_version,
                        "demo_spec_status": "",
                        "pull_date": pull_date,
                        "test_date": "" if missing else test_date,
                        "source_document_id": doc,
                        "source_location": location,
                        "synthetic_case_tags": _tag_join(tags),
                        "_lower": lower,
                        "_upper": upper,
                    }
                    _apply_status(row, lower, upper)
                    rows.append(row)

def _pin_existing(batch_id, study_arm, pull, attribute_code, value, *extra_tags):
    row = _find(rows, source_batch_id=batch_id, study_arm=study_arm, pull_value=pull, attribute_code=attribute_code)
    _pin(row, value, row["_lower"], row["_upper"], *extra_tags)
    return row


# Pinned sentinels. Kinetics and noise still ran above, so the random stream does
# not depend on these overrides. Replicates are reset to sit on the pinned mean.
_pin_existing(
    "MF-B2413", "Refrigerated hold", 3, "integrity", 87.2,
    "illustrative_oos_exception", "pinned_sentinel",
)
_pin_existing(
    "NS-B2401", "ICH accelerated 40/75", 3, "integrity", 89.5,
    "borderline_out_of_specification", "pinned_sentinel",
)


def _spike(batch_id, study_arm, pull, attribute_code, tag):
    """Lift one in-spec point above both neighbouring pulls."""
    target = _find(rows, source_batch_id=batch_id, study_arm=study_arm, pull_value=pull, attribute_code=attribute_code)
    series = [
        row for row in rows
        if row["source_batch_id"] == batch_id
        and row["study_arm"] == study_arm
        and row["attribute_code"] == attribute_code
        and row["source_value"] != ""
    ]
    series.sort(key=lambda row: float(row["pull_value"]))
    earlier = [row for row in series if float(row["pull_value"]) < float(pull)]
    later = [row for row in series if float(row["pull_value"]) > float(pull)]
    if not earlier or not later:
        raise RuntimeError((batch_id, study_arm, pull, attribute_code))
    neighbors = float(earlier[-1]["source_value"]), float(later[0]["source_value"])
    digits = int(target["value_decimals"])
    bump = {"particle_size": 3.0, "pdi": 0.02}[attribute_code]
    bumped = round(max(neighbors) + bump, digits)
    upper = target["_upper"]
    if upper is not None and bumped >= float(upper):
        raise RuntimeError(("spike would cross the limit", bumped, upper))
    if bumped <= max(neighbors):
        raise RuntimeError(("spike is not above neighbors", bumped, neighbors))
    _pin(target, bumped, target["_lower"], target["_upper"], tag, "pinned_sentinel")


# Month 6 is pulled above both the month-3 and month-9 particle-size results,
# and month 2 dispersity is pulled above both neighbours. Both stay inside the
# fictional limits: an out-of-trend flag, not an out-of-specification result.
_spike("NS-B2401", "Long-term frozen", 6, "particle_size", "borderline_out_of_trend")
_spike("NS-B2401", "Refrigerated hold", 2, "pdi", "borderline_out_of_trend")


def documented_rows():
    selected = {batch for batches in SELECT.values() for batch in batches}
    return [row for row in rows if row["source_batch_id"] in selected]


def term_mapping_rows():
    mapped = []
    for cdmo, attribute, unit, concept, target_unit, multiplier, status, rule in TERM_MAPPINGS:
        mapped.append({
            "source_cdmo": cdmo,
            "source_attribute": attribute,
            "source_unit": unit,
            "target_poc_concept": concept,
            "target_unit": target_unit,
            "numeric_multiplier": multiplier,
            "mapping_status": status,
            "comparison_rule": rule,
            "provenance_status": "curated_synthetic_reference_not_validated_ontology",
        })
    return mapped


def _check_invariants():
    documented = documented_rows()
    conflict = _find(documented, source_batch_id="MF-B2413", study_arm="Refrigerated hold", pull_value=3, attribute_code="integrity")
    if conflict["source_value"] != "87.2":
        raise RuntimeError(conflict["source_value"])
    borderline = _find(documented, source_batch_id="NS-B2401", study_arm="ICH accelerated 40/75", pull_value=3, attribute_code="integrity")
    if borderline["source_value"] != "89.5" or borderline["demo_spec_status"] != "below_demo_limit":
        raise RuntimeError((borderline["source_value"], borderline["demo_spec_status"]))
    missing = [row for row in documented if row["source_value"] == ""]
    if len(missing) != 1 or "missing_baseline_value" not in missing[0]["synthetic_case_tags"]:
        raise RuntimeError(missing)
    if missing[0]["test_date"] != "":
        raise RuntimeError("the unavailable result must not gain a test date")
    aliases = [row for row in documented if "MB-71" in row["source_batch_alias"]]
    if not aliases:
        raise RuntimeError("missing unresolved alias")
    if not any(row["source_method"] == "ZAVG-5R" for row in documented):
        raise RuntimeError("missing method change")
    potency_origins = [
        row for row in documented
        if row["attribute_code"] == "potency" and int(row["pull_value"]) == 0
    ]
    if not potency_origins or any(float(row["source_value"]) != 100.0 for row in potency_origins):
        raise RuntimeError("relative potency time zero must stay 100")
    oos = [row for row in documented if "outside_demo_spec" in row["synthetic_case_tags"]]
    oot = [row for row in documented if "borderline_out_of_trend" in row["synthetic_case_tags"]]
    if len(oos) < 2 or len(oot) < 2:
        raise RuntimeError((len(oos), len(oot)))
    if any(row["demo_spec_status"] != "within_demo_limit" for row in oot):
        raise RuntimeError("out-of-trend sentinels must stay inside the fictional limit")
    dated = [row for row in documented if row["source_value"] != "" and not row["test_date"]]
    if dated:
        raise RuntimeError("reported results need a test date")


_check_invariants()

