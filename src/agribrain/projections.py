"""Deterministic synthetic seasonal data, energy estimates and cash flow."""
import math
import random
from dataclasses import asdict
from statistics import fmean

from .config import DEFAULTS, Assumptions
from .control import clip, risk_index
from .engines import Engine
from .schemas import Scenario

MONTH_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def seasonal(s: Scenario, engine: Engine):
    rng = random.Random(s.seed)
    samples = []
    for day in range(365 * s.years):
        signal = math.sin((day - 79) * math.tau / 365)
        samples.append((
            clip(.5 + .4 * signal + rng.gauss(0, .1)),
            clip(.5 + .4 * signal + rng.gauss(0, .05)),
            clip(.5 - .3 * signal + rng.gauss(0, .1)),
        ))
    risks = [risk_index(.1 if soil > .85 and sun < .3 else raw * (1.5 if temp > .7 and soil < .3 else 1))
             for raw, (sun, temp, soil) in zip(engine.score(samples), samples, strict=True)]
    rows, start = [], 0
    for year in range(1, s.years + 1):
        for month, days in enumerate(MONTH_DAYS, 1):
            end = start + days
            risk = fmean(risks[start:end])
            rows.append({"year": year, "month": month, "risk": risk, "angle": 35 + 145 * risk,
                         "temperature": fmean(row[1] for row in samples[start:end]),
                         "moisture": fmean(row[2] for row in samples[start:end])})
            start = end
    return {"engine": engine.name, "months": rows, "peak_risk": max(r["risk"] for r in rows),
            "mean_risk": fmean(risks), "days": len(samples)}


def project(s: Scenario, a: Assumptions = DEFAULTS):
    capacity = s.panels * a.panel_watts / 1000
    fixed = capacity * a.fixed_yield
    adaptive = fixed * (1 + a.tracking_gain)
    capex_fixed = capacity * 1000 * s.capex_per_watt
    capex_adaptive = capex_fixed * (1 + a.adaptive_capex_premium)
    costs_fixed = s.panels * a.fixed_opex_per_panel
    costs_adaptive = s.panels * a.adaptive_opex_per_panel
    revenue = {"energy": adaptive * a.energy_price,
               "crop": s.panels / a.panels_per_hectare * a.crop_value_per_hectare * a.crop_rescue_fraction,
               "incentive": adaptive * a.incentive_per_kwh,
               "cleaning": capacity / 1000 * a.cleaning_value_per_mw_year}
    net_fixed = fixed * a.energy_price - costs_fixed
    net_adaptive = sum(revenue.values()) - costs_adaptive
    rows = [{"year": y, "fixed_kwh": fixed * y, "adaptive_kwh": adaptive * y,
             "fixed_cash": net_fixed * y - capex_fixed, "adaptive_cash": net_adaptive * y - capex_adaptive}
            for y in range(s.years + 1)]
    return {"scenario": asdict(s), "assumptions": asdict(a), "capacity_kwp": capacity,
            "annual_fixed_kwh": fixed, "annual_adaptive_kwh": adaptive, "series": rows,
            "extra_kwh": (adaptive - fixed) * s.years, "annual_revenue": revenue,
            "capex_fixed": capex_fixed, "capex_adaptive": capex_adaptive,
            "net_fixed": net_fixed, "net_adaptive": net_adaptive,
            "payback_fixed": capex_fixed / net_fixed if net_fixed > 0 else None,
            "payback_adaptive": capex_adaptive / net_adaptive if net_adaptive > 0 else None}
