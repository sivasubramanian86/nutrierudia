#!/usr/bin/env python3
"""Generate deterministic, synthetic NutritionLearning child nutrition and learning data."""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import random
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from typing import Iterator


TABLE_FIELDS: dict[str, tuple[str, ...]] = {
    "children": (
        "child_id", "age_months", "sex", "district", "urban_rural",
        "household_income_band", "mother_education_level", "distance_to_school_km",
        "anganwadi_id", "school_id", "enrolment_status", "observation_start", "consent_health",
        "consent_education",
    ),
    "growth_measurements": (
        "child_id", "measured_at", "height_cm", "weight_kg", "muac_cm",
        "hemoglobin_g_dl", "edema", "height_for_age_z", "weight_for_height_z",
        "weight_for_age_z", "bmi_for_age_z",
    ),
    "attendance": (
        "child_id", "school_id", "attendance_date", "present", "absence_reason",
    ),
    "learning_assessments": (
        "child_id", "assessed_at", "grade", "reading_fluency_score",
        "numeracy_score", "grade_level_proficiency",
    ),
    "meals": (
        "child_id", "meal_date", "meal_served", "calories", "protein_g",
        "fortification_flag",
    ),
    "schemes": (
        "scheme_id", "scheme_name", "benefit_type", "eligibility_rules_json",
        "state", "active",
    ),
    "referrals": (
        "referral_id", "child_id", "referral_type", "referred_to", "created_at",
        "status", "closed_at", "outcome", "consent_scope",
    ),
    "household_shocks": (
        "child_id", "shock_month", "shock_type", "severity",
    ),
}

DISTRICTS = ("TN-D01", "TN-D02", "TN-D03")
STRATA = ("urban", "semi_urban", "rural")
ABSENCE_REASONS = ("illness", "transport", "caregiving", "financial", "unknown")
SHOCK_TYPES = ("income_shock", "food_price_spike", "caregiver_illness", "displacement")


@contextmanager
def csv_writer(path: Path, fields: tuple[str, ...]) -> Iterator[csv.DictWriter]:
    """Write stable gzip CSVs so identical inputs yield identical bytes."""
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="raise")
                writer.writeheader()
                yield writer


def child_id(seed: int, ordinal: int) -> str:
    digest = hashlib.sha256(f"NutritionLearning:{seed}:{ordinal}".encode()).hexdigest()[:16]
    return f"syn_{digest}"


def school_days(year: int, month: int, count: int = 20) -> list[date]:
    day = date(year, month, 1)
    result: list[date] = []
    while len(result) < count:
        if day.weekday() < 5:
            result.append(day)
        day += timedelta(days=1)
    return result


def month_date(start: date, offset: int) -> date:
    month_index = start.year * 12 + start.month - 1 + offset
    year, month0 = divmod(month_index, 12)
    return date(year, month0 + 1, 1)


def make_schemes() -> list[dict[str, object]]:
    definitions = (
        ("SYN-NUTRI-01", "NutritionLearning nutrition support (synthetic)", "nutrition",
         {"age_months_max": 72, "income_band": "low"}),
        ("SYN-MEAL-01", "NutritionLearning school meals (synthetic)", "meal",
         {"age_months_min": 72, "age_months_max": 180, "enrolment_status": "enrolled"}),
        ("SYN-LEARN-01", "NutritionLearning learning bridge (synthetic)", "learning_support",
         {"enrolment_status": "enrolled", "grade_level_proficiency": False}),
    )
    return [
        {
            "scheme_id": scheme_id,
            "scheme_name": name,
            "benefit_type": benefit,
            "eligibility_rules_json": json.dumps(rules, sort_keys=True, separators=(",", ":")),
            "state": "TN (synthetic rules; not official)",
            "active": True,
        }
        for scheme_id, name, benefit, rules in definitions
    ]


def generate(output_dir: Path, *, seed: int = 1729, children: int = 20_000,
             months: int = 24, start_month: str = "2024-01") -> dict[str, int]:
    if children < 1 or months < 1:
        raise ValueError("children and months must be positive")
    try:
        start = date.fromisoformat(f"{start_month}-01")
    except ValueError as exc:
        raise ValueError("start-month must use YYYY-MM") from exc

    output_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    counts = {name: 0 for name in TABLE_FIELDS}
    writers: dict[str, csv.DictWriter] = {}

    with open_writers(output_dir, writers):
        for scheme in make_schemes():
            writers["schemes"].writerow(scheme)
            counts["schemes"] += 1

        for ordinal in range(children):
            cid = child_id(seed, ordinal)
            district = DISTRICTS[ordinal % len(DISTRICTS)]
            stratum = STRATA[(ordinal // len(DISTRICTS)) % len(STRATA)]
            age = rng.randint(36, 167)
            sex = rng.choice(("female", "male"))
            income = rng.choices(("low", "middle", "high"), weights=(0.42, 0.38, 0.20))[0]
            education = rng.choices(
                ("no_formal", "primary", "secondary", "higher"),
                weights=(0.12, 0.29, 0.43, 0.16),
            )[0]
            health_consent = rng.random() < 0.86
            education_consent = rng.random() < 0.90
            school_age = age >= 72
            if not school_age:
                enrollment = "not_school_age"
            else:
                options = ("enrolled", "never_enrolled", "out_of_school", "dropout")
                enrollment = rng.choices(options, weights=(0.91, 0.025, 0.035, 0.03))[0]
            school = f"SYN-{district}-{ordinal % 320:03d}" if enrollment == "enrolled" else ""
            anganwadi = f"SYN-{district}-A{ordinal % 180:03d}"
            distance = round(max(0.1, rng.gauss(1.8 if stratum == "urban" else 3.8, 1.4)), 2)
            child = {
                "child_id": cid,
                "age_months": age,
                "sex": sex,
                "district": district,
                "urban_rural": stratum,
                "household_income_band": income,
                "mother_education_level": education,
                "distance_to_school_km": distance,
                "anganwadi_id": anganwadi,
                "school_id": school,
                "enrolment_status": enrollment,
                "observation_start": start.isoformat(),
                "consent_health": health_consent,
                "consent_education": education_consent,
            }
            writers["children"].writerow(child)
            counts["children"] += 1

            income_risk = {"low": 0.48, "middle": 0.20, "high": 0.04}[income]
            setting_risk = {"urban": 0.04, "semi_urban": 0.10, "rural": 0.16}[stratum]
            risk = min(0.95, income_risk + setting_risk + rng.random() * 0.25)
            shock_months: dict[int, tuple[str, int]] = {}
            for month_offset in range(months):
                if rng.random() < (0.018 if income != "low" else 0.035):
                    shock_months[month_offset] = (rng.choice(SHOCK_TYPES), rng.randint(1, 3))

            if health_consent:
                for month_offset in range(0, months, 3):
                    measured = month_date(start, month_offset)
                    years = age / 12 + month_offset / 12
                    # Synthetic values are for pipeline exercises, not clinical interpretation.
                    height = max(70.0, rng.gauss(92 + (years - 3) * 5.2, 5.0))
                    weight = max(8.0, rng.gauss(13 + (years - 3) * 2.4, 3.0 + years * 0.25))
                    haz = rng.gauss(-0.15 - risk * 1.15, 0.72)
                    whz = rng.gauss(-0.05 - risk * 1.05, 0.78)
                    waz = rng.gauss(-0.10 - risk * 1.10, 0.76)
                    bmi_z = rng.gauss(-0.05 - risk * 0.95, 0.80)
                    writers["growth_measurements"].writerow({
                        "child_id": cid,
                        "measured_at": measured.isoformat(),
                        "height_cm": round(height, 1),
                        "weight_kg": round(weight, 1),
                        "muac_cm": round(max(9.0, rng.gauss(13.7 + (years - 3) * 0.42, 1.2)), 1),
                        "hemoglobin_g_dl": round(max(5.0, rng.gauss(12.6 - risk * 1.5, 1.0)), 1),
                        "edema": rng.random() < 0.003,
                        "height_for_age_z": round(haz, 2),
                        "weight_for_height_z": round(whz, 2),
                        "weight_for_age_z": round(waz, 2),
                        "bmi_for_age_z": round(bmi_z, 2),
                    })
                    counts["growth_measurements"] += 1

            if education_consent and enrollment == "enrolled":
                cumulative_present = 0
                cumulative_expected = 0
                for month_offset in range(months):
                    period = month_date(start, month_offset)
                    shock_penalty = 0.12 if month_offset in shock_months else 0.0
                    present_probability = max(0.55, 0.94 - risk * 0.19 - shock_penalty)
                    for school_day in school_days(period.year, period.month):
                        present = rng.random() < present_probability
                        reason = "" if present else rng.choice(ABSENCE_REASONS)
                        writers["attendance"].writerow({
                            "child_id": cid,
                            "school_id": school,
                            "attendance_date": school_day.isoformat(),
                            "present": present,
                            "absence_reason": reason,
                        })
                        counts["attendance"] += 1
                        cumulative_expected += 1
                        cumulative_present += int(present)
                        if health_consent:
                            served = present and rng.random() < 0.96
                            writers["meals"].writerow({
                                "child_id": cid,
                                "meal_date": school_day.isoformat(),
                                "meal_served": served,
                                "calories": rng.randint(380, 520) if served else 0,
                                "protein_g": round(rng.uniform(9.0, 16.0), 1) if served else 0,
                                "fortification_flag": served and rng.random() < 0.72,
                            })
                            counts["meals"] += 1
                    if month_offset % 6 == 5:
                        attendance_rate = cumulative_present / max(1, cumulative_expected)
                        reading = max(0, min(100, round(rng.gauss(55 + (attendance_rate - 0.8) * 32 - risk * 10, 12))))
                        numeracy = max(0, min(100, round(rng.gauss(58 + (attendance_rate - 0.8) * 27 - risk * 8, 13))))
                        assessed = month_date(start, month_offset)
                        proficient = reading >= 60 and numeracy >= 60
                        writers["learning_assessments"].writerow({
                            "child_id": cid,
                            "assessed_at": assessed.isoformat(),
                            "grade": max(1, min(10, (age + month_offset) // 12 - 5)),
                            "reading_fluency_score": reading,
                            "numeracy_score": numeracy,
                            "grade_level_proficiency": proficient,
                        })
                        counts["learning_assessments"] += 1

            if health_consent and education_consent:
                for month_offset, (shock_type, severity) in shock_months.items():
                    writers["household_shocks"].writerow({
                        "child_id": cid,
                        "shock_month": month_date(start, month_offset).isoformat(),
                        "shock_type": shock_type,
                        "severity": severity,
                    })
                    counts["household_shocks"] += 1

            if health_consent and risk > 0.68 and rng.random() < 0.32:
                writers["referrals"].writerow(referral(cid, "health", "consent_health", start, months, rng))
                counts["referrals"] += 1
            elif education_consent and enrollment == "enrolled" and risk > 0.68 and rng.random() < 0.25:
                writers["referrals"].writerow(referral(cid, "education", "consent_education", start, months, rng))
                counts["referrals"] += 1

    return counts


def referral(cid: str, kind: str, scope: str, start: date, months: int,
             rng: random.Random) -> dict[str, object]:
    offset = rng.randrange(months)
    created = month_date(start, offset) + timedelta(days=rng.randrange(28))
    status = rng.choice(("open", "completed", "closed"))
    closed = "" if status == "open" else (created + timedelta(days=rng.randrange(1, 31))).isoformat()
    outcome = "pending" if status == "open" else rng.choice(("connected", "follow_up", "not_reached"))
    return {
        "referral_id": f"SYN-R-{hashlib.sha256(f'{cid}:{kind}:{offset}'.encode()).hexdigest()[:14]}",
        "child_id": cid,
        "referral_type": kind,
        "referred_to": f"SYN-SERVICE-{kind.upper()}-{rng.randrange(1, 20):02d}",
        "created_at": created.isoformat(),
        "status": status,
        "closed_at": closed,
        "outcome": outcome,
        "consent_scope": scope,
    }


@contextmanager
def open_writers(output_dir: Path,
                 writers: dict[str, csv.DictWriter]) -> Iterator[None]:
    """Open all compressed tables and close them even if generation fails."""
    from contextlib import ExitStack

    with ExitStack() as stack:
        for name, fields in TABLE_FIELDS.items():
            path = output_dir / f"{name}.csv.gz"
            writers[name] = stack.enter_context(csv_writer(path, fields))
        yield


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data/generated"))
    parser.add_argument("--seed", type=int, default=1729)
    parser.add_argument("--children", type=int, default=20_000)
    parser.add_argument("--months", type=int, default=24)
    parser.add_argument("--start-month", default="2024-01", help="YYYY-MM; fixed default keeps runs reproducible")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    counts = generate(args.output_dir, seed=args.seed, children=args.children,
                      months=args.months, start_month=args.start_month)
    print(json.dumps({
        "output_dir": str(args.output_dir),
        "seed": args.seed,
        "children_requested": args.children,
        "months": args.months,
        "start_month": args.start_month,
        "rows_written": counts,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
