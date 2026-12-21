"""Shared scenario assumptions. Values are illustrative, not calibrated."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Assumptions:
    panel_watts: int = 550
    fixed_yield: int = 1700          # kWh/kWp/year
    tracking_gain: float = 0.25
    energy_price: float = 0.25      # USD/kWh (same tariff for both systems)
    adaptive_capex_premium: float = 0.20
    fixed_opex_per_panel: float = 10
    adaptive_opex_per_panel: float = 3
    panels_per_hectare: int = 2000
    crop_value_per_hectare: int = 150_000
    crop_rescue_fraction: float = 0.30
    incentive_per_kwh: float = 0.02
    cleaning_value_per_mw_year: float = 1600


DEFAULTS = Assumptions()
