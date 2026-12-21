"""Translate risk estimates into simulated panel recommendations."""
from dataclasses import asdict

from .engines import Engine
from .schemas import Conditions


def clip(x):
    return min(1.0, max(0.0, x))


def risk_index(raw):
    return clip((raw - .12) / (.45 - .12))


def analyze(c: Conditions, engine: Engine):
    raw, = engine.score([(c.sun, c.temperature, c.moisture)])
    factor = 1 + .05 * c.duration if c.moisture < .3 and (c.temperature > .65 or c.sun > .7) else 1
    risk = risk_index(raw * factor)
    angle = 35 + 145 * risk
    if c.frost:
        mode, angle, message = "Frost protection", 180, "Night / frost override takes priority."
    elif c.rain:
        mode, angle, message = "Rain collection", 75, "Rain override selects a simulated runoff position."
    elif risk > .8:
        mode, message = "Crop protection", "High estimated stress shifts the simulation toward protection."
    elif risk > .4:
        mode, message = "Balanced operation", "Moderate estimated stress calls for a balance of shade and solar capture."
    else:
        mode, message = "Energy priority", "Estimated stress is low; the panel stays closer to its energy reference."
    return {
        "engine": engine.name, "conditions": asdict(c), "raw_score": raw, "risk": risk,
        "angle": angle, "angle_change": angle - c.current_angle, "mode": mode,
        "message": message, "persistence_factor": factor,
    }
