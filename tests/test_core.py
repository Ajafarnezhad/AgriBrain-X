import math
import os
import unittest
from dataclasses import replace

from agribrain.config import DEFAULTS
from agribrain.control import analyze, risk_index
from agribrain.engines import DemoEngine, LTCEngine
from agribrain.projections import project, seasonal
from agribrain.schemas import Conditions, Scenario


class FieldTests(unittest.TestCase):
    def setUp(self):
        self.engine = DemoEngine()

    def test_scale(self):
        self.assertEqual([risk_index(x) for x in (-1, .12, .45, 2)], [0, 0, 1, 1])
        report = analyze(Conditions(current_angle=50), self.engine)
        self.assertAlmostEqual(report['angle'], 35 + 145 * report['risk'])
        self.assertAlmostEqual(report['angle_change'], report['angle'] - 50)

    def test_persistence_only_compounds_under_dry_heat_or_sun(self):
        dry = Conditions(sun=.8, temperature=.64, moisture=.29)
        early = analyze(replace(dry, duration=1), self.engine)
        late = analyze(replace(dry, duration=60), self.engine)
        self.assertGreater(late['risk'], early['risk'])
        self.assertEqual(late['persistence_factor'], 4)
        self.assertEqual(analyze(replace(dry, moisture=.3), self.engine)['persistence_factor'], 1)

    def test_overrides_do_not_change_stress_and_frost_wins(self):
        normal = analyze(Conditions(), self.engine)
        rain = analyze(Conditions(rain=True), self.engine)
        frost = analyze(Conditions(rain=True, frost=True), self.engine)
        self.assertEqual((rain['angle'], frost['angle']), (75, 180))
        self.assertEqual(normal['risk'], rain['risk'])
        self.assertEqual(normal['risk'], frost['risk'])


class ProjectionTests(unittest.TestCase):
    def test_seeded_weather_range_and_coverage(self):
        scenario = Scenario(years=2, seed=42)
        result = seasonal(scenario, DemoEngine())
        self.assertEqual(result, seasonal(scenario, DemoEngine()))
        self.assertNotEqual(result, seasonal(replace(scenario, seed=43), DemoEngine()))
        self.assertEqual(result['days'], 730)
        self.assertEqual(len(result['months']), 24)
        for row in result['months']:
            self.assertTrue(all(0 <= row[key] <= 1 for key in ('risk', 'temperature', 'moisture')))
            self.assertAlmostEqual(row['angle'], 35 + 145 * row['risk'])

    def test_energy_and_cashflow_arithmetic(self):
        data = project(Scenario(years=3, panels=1000, capex_per_watt=1))
        self.assertEqual(data['capacity_kwp'], 550)
        self.assertEqual(data['annual_fixed_kwh'], 935_000)
        self.assertEqual(data['extra_kwh'], 701_250)
        self.assertEqual(data['series'][0]['fixed_cash'], -550_000)
        self.assertEqual(data['series'][3]['adaptive_cash'], data['net_adaptive'] * 3 - 660_000)
        self.assertAlmostEqual(data['payback_adaptive'], 660_000 / data['net_adaptive'])

    def test_nonpositive_income_has_no_payback(self):
        a = replace(DEFAULTS, energy_price=0, crop_rescue_fraction=0, incentive_per_kwh=0,
                    cleaning_value_per_mw_year=0)
        data = project(Scenario(), a)
        self.assertIsNone(data['payback_fixed'])
        self.assertIsNone(data['payback_adaptive'])


@unittest.skipUnless(os.getenv('AGRI_TEST_LTC') == '1', 'Enable with AGRI_TEST_LTC=1 and install .[ml]')
class CheckpointTests(unittest.TestCase):
    def test_checkpoint_loads_and_batched_inference_matches_single_rows(self):
        engine = LTCEngine()
        inputs = [(.78, .64, .41), (.12, .3, .8), (.9, .86, .22)]
        batch = engine.score(inputs * 172)
        self.assertEqual(len(batch), 516)  # crosses the inference chunk boundary
        for i, sample in enumerate(inputs):
            self.assertTrue(math.isfinite(batch[i]) and 0 <= batch[i] <= 1)
            self.assertAlmostEqual(batch[i], engine.score([sample])[0], places=5)
            self.assertAlmostEqual(batch[i], batch[513 + i], places=5)
        report = analyze(Conditions(), engine)
        self.assertEqual(report['engine'], 'ltc')
        self.assertEqual(len(seasonal(Scenario(years=1), engine)['months']), 12)
