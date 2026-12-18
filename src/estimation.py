"""Transparent, explicitly synthetic enrichment rules for the sample dataset."""

from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any

LANGUAGES = [
    "Hindi", "English", "Tamil", "Telugu", "Kannada", "Malayalam",
    "Bengali", "Marathi", "Gujarati", "Punjabi", "Odia",
]
CONTENT_CATEGORIES = [
    "Sports", "News", "Kids", "Entertainment", "Music", "Regional", "Finance",
    "Lifestyle", "Gaming", "Education", "Shopping", "Utilities",
]
INCOME_BANDS = ["Premium", "Upper-Middle", "Middle", "Lower-Middle", "Value"]
AGE_BANDS = ["18–24", "25–34", "35–44", "45–54", "55+"]
GENDER_BANDS = ["Male", "Female", "Unknown"]
AFFINITIES = ["Cricket fans", "Movie buffs", "Auto intenders", "Young parents"]


def _normalize_distribution(values: dict[str, float]) -> dict[str, float]:
    total = sum(values.values())
    if not values or total <= 0:
        return {"Unknown": 100.0}
    normalized = {key: round(value * 100 / total, 2) for key, value in values.items()}
    # Correct rounding on the final key so every saved distribution is exactly 100%.
    last = next(reversed(normalized))
    normalized[last] = round(normalized[last] + 100.0 - sum(normalized.values()), 2)
    return normalized


def _categories(name: str, env: str) -> list[str]:
    text = name.casefold()
    result: list[str] = []
    rules = [
        ("Sports", ("cricket", "sport", "hotstar")),
        ("News", ("news", "aaj tak", "hindustan", "jagran", "navbharat")),
        ("Finance", ("moneycontrol", "finance", "business")),
        ("Education", ("learncbse", "education", "school")),
        ("Kids", ("kids", "children", "young parents")),
        ("Music", ("music", "suno", "song")),
        ("Regional", ("eenadu", "sun nxt", "regional", "tamil", "telugu")),
        ("Gaming", ("game", "gaming")),
        ("Shopping", ("shop", "shopping", "commerce")),
        ("Lifestyle", ("lifestyle", "health", "food")),
    ]
    for category, cues in rules:
        if any(cue in text for cue in cues):
            result.append(category)
    if env in {"OTT", "CTV"} and "Entertainment" not in result:
        result.append("Entertainment")
    if not result:
        result = ["News"] if env == "Web" else ["Entertainment"]
    return result


def _language_mix(name: str, categories: list[str]) -> dict[str, float]:
    text = name.casefold()
    if "eenadu" in text:
        mix = {"Telugu": 80, "English": 20}
    elif "sun nxt" in text:
        mix = {"Tamil": 55, "Telugu": 15, "Malayalam": 15, "Kannada": 10, "English": 5}
    elif "zee5" in text:
        mix = {"Hindi": 45, "English": 20, "Tamil": 10, "Telugu": 10, "Bengali": 5, "Marathi": 5, "Kannada": 5}
    elif "hotstar" in text:
        mix = {"Hindi": 45, "English": 25, "Tamil": 10, "Telugu": 8, "Kannada": 5, "Malayalam": 4, "Bengali": 3}
    elif "viki" in text:
        mix = {"English": 65, "Hindi": 35}
    elif any(cue in text for cue in ("aaj tak", "navbharat", "livehindustan", "jagran")):
        mix = {"Hindi": 75, "English": 25}
    elif "cricbuzz" in text or "moneycontrol" in text or "hindustantimes" in text:
        mix = {"English": 55, "Hindi": 45}
    else:
        # A neutral two-language prior used only to make targeting interactions demonstrable.
        mix = {"Hindi": 55, "English": 45}
    return _normalize_distribution(mix)


def _age_mix(categories: list[str]) -> dict[str, float]:
    if "Sports" in categories:
        values = [22, 36, 22, 13, 7]
    elif "Education" in categories or "Kids" in categories:
        values = [30, 32, 21, 12, 5]
    elif "News" in categories or "Finance" in categories:
        values = [10, 23, 27, 23, 17]
    elif "Regional" in categories:
        values = [14, 27, 26, 19, 14]
    else:
        values = [21, 34, 23, 14, 8]
    return _normalize_distribution(dict(zip(AGE_BANDS, values)))


GENDER_ARCHETYPE_PRIORS = {
    "sports": [62, 33, 5],
    "family_education": [42, 53, 5],
    "finance": [57, 38, 5],
    "news": [54, 41, 5],
    "regional": [49, 46, 5],
    "entertainment": [48, 47, 5],
    "general": [50, 45, 5],
}
INCOME_ARCHETYPE_PRIORS = {
    "sports": [18, 26, 28, 17, 11],
    "family_education": [12, 20, 30, 22, 16],
    "finance": [25, 31, 24, 13, 7],
    "news": [12, 21, 29, 22, 16],
    "regional": [10, 18, 28, 24, 20],
    "entertainment": [16, 25, 28, 19, 12],
    "general": [15, 22, 28, 20, 15],
}
GENDER_ENV_FEMALE_DELTA = {"OTT": 2, "CTV": -2, "Web": 0}
INCOME_ENV_DELTAS = {
    "OTT": [2, 1, 0, -1, -2],
    "CTV": [4, 2, -1, -2, -3],
    "Web": [0, 0, 0, 0, 0],
}


def _audience_archetype(categories: list[str]) -> str:
    if "Kids" in categories or "Education" in categories:
        return "family_education"
    if "Finance" in categories:
        return "finance"
    if "Sports" in categories:
        return "sports"
    if "News" in categories:
        return "news"
    if "Regional" in categories:
        return "regional"
    if "Entertainment" in categories:
        return "entertainment"
    return "general"


def _gender_mix(categories: list[str], environment: str) -> tuple[dict[str, float], str, int]:
    archetype = _audience_archetype(categories)
    male, female, unknown = GENDER_ARCHETYPE_PRIORS[archetype]
    female_delta = GENDER_ENV_FEMALE_DELTA[environment]
    distribution = _normalize_distribution({
        "Male": male - female_delta,
        "Female": female + female_delta,
        "Unknown": unknown,
    })
    return distribution, archetype, female_delta


def _income_mix(categories: list[str], environment: str) -> tuple[dict[str, float], str, list[int]]:
    archetype = _audience_archetype(categories)
    base = INCOME_ARCHETYPE_PRIORS[archetype]
    deltas = INCOME_ENV_DELTAS[environment]
    adjusted = [value + delta for value, delta in zip(base, deltas)]
    return _normalize_distribution(dict(zip(INCOME_BANDS, adjusted))), archetype, deltas


def _states(name: str) -> list[str]:
    text = name.casefold()
    if "eenadu" in text:
        return ["Andhra Pradesh", "Telangana"]
    if "sun nxt" in text:
        return ["Tamil Nadu", "Kerala", "Karnataka", "Andhra Pradesh", "Telangana"]
    if "aaj tak" in text or "navbharat" in text or "jagran" in text:
        return ["Uttar Pradesh", "Madhya Pradesh", "Delhi"]
    return []


def _canonical_brand(name: str) -> str:
    text = name.casefold()
    if "hotstar" in text:
        return "JioHotstar"
    if "zee5" in text:
        return "ZEE5"
    if "jiotv" in text:
        return "JioTV+"
    return re.sub(r"\s+", " ", name.strip())


def _metadata() -> dict[str, dict[str, str]]:
    known = {"status": "Known", "method": "Copied from the supplied CSV; not independently verified.", "confidence": "High"}
    estimated = {"status": "Estimated", "method": "Rule-based classification from the property name and source environment; no external research used.", "confidence": "Low"}
    synthetic = {"status": "Estimated", "method": "Illustrative synthetic prior from the documented prototype assumptions; not platform analytics.", "confidence": "Low"}
    return {
        "property_name": known,
        "environment": {"status": "Estimated", "method": "Normalized from the source type field (OTT, CTV, or Web to Web/mWeb).", "confidence": "High"},
        "cpm_inr": known,
        "monthly_users": known,
        "canonical_brand": estimated,
        "property_id": {"status": "Estimated", "method": "Stable hash of normalized brand and inventory environment; used as an internal row key.", "confidence": "High"},
        "platforms": estimated,
        "environment_facets": estimated,
        "media_types": estimated,
        "content_categories": estimated,
        "languages": estimated,
        "language_distribution": synthetic,
        "geographies": estimated,
        "state_geographies": estimated,
        "metro_reach_pct": synthetic,
        "metro_reach_users": synthetic,
        "floor_cpm_inr": synthetic,
        "gender_distribution": synthetic,
        "age_distribution": synthetic,
        "income_distribution": synthetic,
        "affinities": estimated,
        "premium_video_eligible": estimated,
    }


def enrich_record(record: dict[str, Any]) -> dict[str, Any]:
    name = str(record["property_name"]).strip()
    source_env = str(record["type"]).strip()
    env = {"OTT": "OTT", "CTV": "CTV", "Web": "Web/mWeb"}.get(source_env, source_env)
    categories = _categories(name, source_env)
    languages = _language_mix(name, categories)
    states = _states(name)
    if source_env == "OTT":
        platforms = ["Unverified"]
        environment_facets = ["App", "OTT"]
        metro_reach = 38.0
        floor_factor = 0.78
    elif source_env == "CTV":
        platforms = ["CTV/Smart TV"]
        environment_facets = ["CTV"]
        metro_reach = 42.0
        floor_factor = 0.80
    else:
        platforms = ["Web"]
        environment_facets = ["Web/mWeb"]
        metro_reach = 46.0
        floor_factor = 0.82
    if states:
        metro_reach = min(metro_reach, 32.0)
    if source_env in {"OTT", "CTV"}:
        media_types = ["Video"]
    elif any(category in categories for category in ("Sports", "News")):
        media_types = ["Display", "Video"]
    else:
        media_types = ["Display"]

    # A conservative, fixed discount assumption rounded down to ₹5 increments.
    raw_floor = float(record["cpm_inr"]) * floor_factor
    floor_cpm = min(float(record["cpm_inr"]), math.floor(raw_floor / 5) * 5)
    affinity_tags: list[str] = []
    if "Sports" in categories:
        affinity_tags.append("Cricket fans")
    if "Entertainment" in categories:
        affinity_tags.append("Movie buffs")
    if "Kids" in categories:
        affinity_tags.append("Young parents")

    identity = f"{_canonical_brand(name).casefold()}|{source_env.casefold()}"
    property_id = hashlib.sha1(identity.encode("utf-8")).hexdigest()[:12]
    metadata = _metadata()
    gender_distribution, audience_archetype, gender_delta = _gender_mix(categories, source_env)
    income_distribution, _, income_deltas = _income_mix(categories, source_env)
    if source_env == "OTT":
        platform_method = "The source identifies OTT but gives no delivery devices. Platform availability is stored as Unverified; Android, iOS, and Smart TV support are not inferred."
    elif source_env == "CTV":
        platform_method = "Mapped source CTV environment to CTV/Smart TV. This does not verify this property's device coverage."
    else:
        platform_method = "Mapped source Web environment to Web. Mobile web availability is not specified by the source."
    metadata["platforms"] = {"status": "Estimated", "method": platform_method, "confidence": "Low"}
    metadata["environment_facets"] = {
        "status": "Estimated",
        "method": "OTT is retained from source; App is a UI facet inferred from OTT app-listing names, not verified device availability." if source_env == "OTT" else "Normalized from the source environment type.",
        "confidence": "Low",
    }
    metadata["geographies"] = {
        "status": "Estimated",
        "method": "National coverage is assumed from assignment context; the source has no country field. Regional state tags use name cues and require verification.",
        "confidence": "Low",
    }
    metadata["gender_distribution"] = {
        "status": "Estimated",
        "method": f"Synthetic {audience_archetype} category prior with {source_env} environment adjustment ({gender_delta:+d} percentage points to Female, offset from Male); not measured analytics.",
        "confidence": "Low",
    }
    metadata["income_distribution"] = {
        "status": "Estimated",
        "method": f"Synthetic {audience_archetype} category prior across the brief's five income bands with {source_env} adjustment {income_deltas}; not measured analytics.",
        "confidence": "Low",
    }
    metadata["floor_cpm_inr"] = {
        "status": "Estimated",
        "method": f"Source CPM × {floor_factor:.0%}, rounded down to the nearest ₹5 and capped at source CPM.",
        "confidence": "Low",
    }
    metadata["metro_reach_pct"] = {
        "status": "Estimated",
        "method": f"Prototype prior: {metro_reach:.0f}% of supplied monthly users for this environment; regional name cues lower the prior. Not measured reach.",
        "confidence": "Low",
    }
    metadata["metro_reach_users"] = {
        "status": "Estimated",
        "method": "Supplied monthly users × estimated Top 8 metro share, rounded to the nearest user.",
        "confidence": "Low",
    }
    metadata["language_distribution"] = {
        "status": "Estimated",
        "method": "Language weights are transparent prototype priors assigned from name cues, otherwise 55% Hindi / 45% English; no source language analytics.",
        "confidence": "Low",
    }
    return {
        **record,
        "property_id": property_id,
        "canonical_brand": _canonical_brand(name),
        "environment": env,
        "environment_facets": environment_facets,
        "platforms": platforms,
        "media_types": media_types,
        "content_categories": categories,
        "languages": list(languages),
        "language_distribution": languages,
        "geographies": ["National", "Top 8 metros", *states],
        "state_geographies": states,
        "metro_reach_pct": metro_reach,
        "metro_reach_users": max(1, round(int(record["monthly_users"]) * metro_reach / 100)),
        "floor_cpm_inr": floor_cpm,
        "gender_distribution": gender_distribution,
        "age_distribution": _age_mix(categories),
        "income_distribution": income_distribution,
        "affinities": affinity_tags,
        "premium_video_eligible": source_env in {"OTT", "CTV"},
        "estimation_metadata": metadata,
    }


def serialize_record(record: dict[str, Any]) -> dict[str, Any]:
    """Make nested values safe and readable in the cleaned CSV export."""
    output = dict(record)
    for key, value in list(output.items()):
        if isinstance(value, (dict, list)):
            output[key] = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return output
