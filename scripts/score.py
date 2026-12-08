"""Calculate a 1-5 wallet assessment from a fixed rubric and rating log."""

import argparse
import json
from decimal import Decimal
from pathlib import Path

DEFAULT_RUBRIC = Path(__file__).resolve().parents[1] / "rubric.json"
VALID_OUTCOMES = ("blocked", "unverified")


def required_text(record, key, location):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{location} requires a nonempty {key}")
    return value


def records(record, key, location):
    items = record.get(key)
    if not isinstance(items, list) or not items or not all(isinstance(item, dict) for item in items):
        raise ValueError(f"{location} requires a nonempty list of {key}")
    return items


def validate_rubric(rubric):
    if not isinstance(rubric, dict):
        raise ValueError("rubric must be an object")
    required_text(rubric, "version", "rubric")
    category_ids, weights = set(), {}
    for category in records(rubric, "categories", "rubric"):
        category_id = required_text(category, "id", "category")
        if category_id in category_ids:
            raise ValueError(f"duplicate category ID: {category_id}")
        category_ids.add(category_id)
        required_text(category, "name", category_id)
        for criterion in records(category, "criteria", category_id):
            cid = required_text(criterion, "id", category_id)
            if cid in weights:
                raise ValueError(f"duplicate criterion ID: {cid}")
            required_text(criterion, "rule", cid)
            points = criterion.get("points")
            if type(points) not in (int, float):
                raise ValueError(f"{cid} points must be numeric")
            weight = Decimal(str(points))
            if not weight.is_finite() or weight <= 0:
                raise ValueError(f"{cid} points must be positive and finite")
            weights[cid] = weight
    if sum(weights.values()) != Decimal("100.0"):
        raise ValueError(f"rubric weights must total 100 (currently {sum(weights.values())})")
    return weights


def validate_observations(observations, valid_ids, label):
    if not isinstance(observations, dict):
        raise ValueError(f"{label} must be an object keyed by test ID")
    for cid, item in observations.items():
        if cid not in valid_ids:
            raise ValueError(f"unknown {label} ID: {cid}")
        if not isinstance(item, dict):
            raise ValueError(f"{cid} observation must be an object")
        outcome = item.get("outcome")
        rating = item.get("rating")
        if outcome == "rated":
            if type(rating) is not int or rating not in range(1, 6):
                raise ValueError(f"{cid} requires an integer rating from 1 to 5")
        elif outcome in VALID_OUTCOMES:
            if rating is not None:
                raise ValueError(f"{cid} must not have a rating when outcome is {outcome}")
        else:
            raise ValueError(f"{cid} outcome must be rated, blocked, or unverified")
        remark = item.get("remark", "")
        if not isinstance(remark, str):
            raise ValueError(f"{cid} remark must be text")


def number(value):
    value = value.quantize(Decimal("0.01"))
    return int(value) if value == value.to_integral_value() else float(value)


def score_group(criteria, observations):
    total_weight = sum(Decimal(str(c["points"])) for c in criteria)
    earned = Decimal(0)
    unresolved = Decimal(0)
    rated_count = 0
    for criterion in criteria:
        cid = criterion["id"]
        weight = Decimal(str(criterion["points"]))
        observation = observations.get(cid, {"outcome": "unverified"})
        if observation.get("outcome") == "rated":
            rating = Decimal(observation["rating"])
            earned += weight * (rating - 1) / 4
            rated_count += 1
        else:
            unresolved += weight
    coverage = Decimal(rated_count) / Decimal(len(criteria)) * 100
    return {
        "available_points": number(total_weight),
        "earned_points": number(earned),
        "unresolved_points": number(unresolved),
        "possible_range": [number(earned), number(earned + unresolved)],
        "coverage_percent": number(coverage),
        "rated_tests": rated_count,
        "total_tests": len(criteria),
        "final_score": number(earned) if unresolved == 0 else None,
        "status": "complete" if unresolved == 0 else "incomplete",
    }


def score(rubric, run):
    weights = validate_rubric(rubric)
    if not isinstance(run, dict) or run.get("rubric_version") != rubric["version"]:
        raise ValueError(f"run must specify rubric_version {rubric['version']}")
    if type(run.get("eligible")) is not bool:
        raise ValueError("eligible must be a boolean")
    if not run["eligible"]:
        return {"rubric_version": rubric["version"], "eligible": False, "status": "out_of_scope",
                "final_score": None, "coverage_percent": None, "categories": {},
                "wallet_specific": {}}

    common_ids = set(weights)
    observations = run.get("observations")
    validate_observations(observations, common_ids, "observation")

    categories = {}
    all_criteria = []
    for category in rubric["categories"]:
        criteria = category["criteria"]
        all_criteria.extend(criteria)
        categories[category["id"]] = dict(
            score_group(criteria, observations), name=category["name"]
        )
    common = score_group(all_criteria, observations)

    custom_results = {}
    custom_definitions = rubric.get("wallet_specific", {}).get(run.get("wallet"), [])
    custom_observations = run.get("wallet_specific_tests", {})
    custom_ids = {test["id"] for test in custom_definitions}
    validate_observations(custom_observations, custom_ids, "wallet-specific test")
    for test in custom_definitions:
        item = custom_observations.get(test["id"], {"outcome": "unverified"})
        custom_results[test["id"]] = {
            "name": test["name"],
            "outcome": item.get("outcome", "unverified"),
            "rating": item.get("rating"),
            "remark": item.get("remark", ""),
        }

    return {
        "rubric_version": rubric["version"],
        "eligible": True,
        "status": common["status"],
        "available_points": common["available_points"],
        "earned_points": common["earned_points"],
        "unresolved_points": common["unresolved_points"],
        "possible_range": common["possible_range"],
        "coverage_percent": common["coverage_percent"],
        "rated_tests": common["rated_tests"],
        "total_tests": common["total_tests"],
        "final_score": common["final_score"],
        "categories": categories,
        "wallet_specific": custom_results,
    }


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="path to the JSON rating log")
    parser.add_argument("--rubric", type=Path, default=DEFAULT_RUBRIC, help="path to the rubric JSON")
    args = parser.parse_args()
    try:
        result = score(read_json(args.rubric), read_json(args.run))
    except (ValueError, OSError) as error:
        parser.exit(2, f"Cannot score assessment: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
