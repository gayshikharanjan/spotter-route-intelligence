
"""Weather Risk Engine implementing truck-specific wind, rain, snow, and load rules."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

RISK_LEVELS = ("LOW", "MODERATE", "HIGH", "SEVERE", "NO_TRAVEL")

RISK_SCORES: dict[str, int] = {
    "LOW": 1,
    "MODERATE": 2,
    "HIGH": 3,
    "SEVERE": 4,
    "NO_TRAVEL": 5,
}

UNAVAILABLE_RISK = "UNAVAILABLE"


@dataclass(frozen=True)
class RiskAssessment:
    """Structured weather risk assessment for a single checkpoint or time slot."""

    overall_risk: str
    risk_score: Optional[int]
    wind_risk: Optional[str]
    wind_risk_base: Optional[str]
    rain_risk: Optional[str]
    snow_risk: Optional[str]
    load_rule_applied: Optional[str]
    dominant_factors: list[str]
    data_available: bool

    def to_dict(self) -> dict:
        return {
            "overall_risk": self.overall_risk,
            "risk_score": self.risk_score,
            "wind_risk": self.wind_risk,
            "wind_risk_base": self.wind_risk_base,
            "rain_risk": self.rain_risk,
            "snow_risk": self.snow_risk,
            "load_rule_applied": self.load_rule_applied,
            "dominant_factors": self.dominant_factors,
            "data_available": self.data_available,
        }


def classify_wind_base(wind_mph: float) -> str:
    """Classify base wind risk (mph) before load weight adjustments.

    - Below 25 mph: LOW
    - 25-34 mph: MODERATE
    - 35-44 mph: HIGH
    - 45-54 mph: SEVERE
    - 55 mph or above: NO_TRAVEL
    """
    value = max(0.0, float(wind_mph))

    if value < 25.0:
        return "LOW"
    if value < 35.0:
        return "MODERATE"
    if value < 45.0:
        return "HIGH"
    if value < 55.0:
        return "SEVERE"

    return "NO_TRAVEL"


def classify_rain(rain_in_hr: float) -> str:
    """Classify rain precipitation intensity (in/hr).

    - Below 0.10 in/hr: LOW
    - 0.10-0.25: MODERATE
    - Above 0.25-0.50: HIGH
    - Above 0.50-1.00: SEVERE
    - Above 1.00: NO_TRAVEL
    """
    value = max(0.0, float(rain_in_hr))

    if value < 0.10:
        return "LOW"
    if value <= 0.25:
        return "MODERATE"
    if value <= 0.50:
        return "HIGH"
    if value <= 1.00:
        return "SEVERE"

    return "NO_TRAVEL"


def classify_snow(snow_in_hr: float) -> str:
    """Classify snowfall intensity (in/hr).

    - Below 0.5 in/hr: LOW
    - 0.5-1.0: MODERATE
    - Above 1.0-2.0: HIGH
    - Above 2.0-3.0: SEVERE
    - Above 3.0: NO_TRAVEL
    """
    value = max(0.0, float(snow_in_hr))

    if value < 0.5:
        return "LOW"
    if value <= 1.0:
        return "MODERATE"
    if value <= 2.0:
        return "HIGH"
    if value <= 3.0:
        return "SEVERE"

    return "NO_TRAVEL"


def apply_load_rules(
    wind_mph: float,
    load_weight_lbs: float,
) -> tuple[str, str, Optional[str]]:
    """Apply truck load weight wind escalation rules.

    Rules:
    - Wind >= 55 mph: NO_TRAVEL for every load.
    - Wind 45-54 mph and load > 30,000 lb: NO_TRAVEL.
    - Wind 35-44 mph and load > 40,000 lb: upgrade to SEVERE.
    """
    wind_val = max(0.0, float(wind_mph))
    load_val = max(0.0, float(load_weight_lbs))

    base_risk = classify_wind_base(wind_val)

    if wind_val >= 55.0:
        return (
            base_risk,
            "NO_TRAVEL",
            "Wind >= 55 mph: NO TRAVEL for every load",
        )

    if 45.0 <= wind_val < 55.0 and load_val > 30000.0:
        return (
            base_risk,
            "NO_TRAVEL",
            "Wind 45-54 mph with load > 30,000 lb upgraded to NO TRAVEL",
        )

    if 35.0 <= wind_val < 45.0 and load_val > 40000.0:
        return (
            base_risk,
            "SEVERE",
            "Wind 35-44 mph with load > 40,000 lb upgraded to SEVERE",
        )

    return base_risk, base_risk, None


def assess_weather_risk(
    wind_mph: Optional[float],
    rain_in_hr: Optional[float],
    snow_in_hr: Optional[float],
    load_weight_lbs: float,
) -> RiskAssessment:
    """Compute overall checkpoint risk as max(wind, rain, snow).

    A lower risk in one weather condition cannot cancel a higher risk
    in another. Missing weather metrics return UNAVAILABLE.
    """
    if wind_mph is None or rain_in_hr is None or snow_in_hr is None:
        return RiskAssessment(
            overall_risk=UNAVAILABLE_RISK,
            risk_score=None,
            wind_risk=None,
            wind_risk_base=None,
            rain_risk=None,
            snow_risk=None,
            load_rule_applied=None,
            dominant_factors=[],
            data_available=False,
        )

    wind_base, wind_adjusted, load_rule = apply_load_rules(
        wind_mph,
        load_weight_lbs,
    )

    rain_risk = classify_rain(rain_in_hr)
    snow_risk = classify_snow(snow_in_hr)

    factor_risks = {
        "wind": RISK_SCORES[wind_adjusted],
        "rain": RISK_SCORES[rain_risk],
        "snow": RISK_SCORES[snow_risk],
    }

    max_score = max(factor_risks.values())

    overall_risk = next(
        level
        for level, score in RISK_SCORES.items()
        if score == max_score
    )

    dominant_factors = [
        name
        for name, score in factor_risks.items()
        if score == max_score
    ]

    return RiskAssessment(
        overall_risk=overall_risk,
        risk_score=max_score,
        wind_risk=wind_adjusted,
        wind_risk_base=wind_base,
        rain_risk=rain_risk,
        snow_risk=snow_risk,
        load_rule_applied=load_rule,
        dominant_factors=dominant_factors,
        data_available=True,
    )
