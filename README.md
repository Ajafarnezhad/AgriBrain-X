<div align="center">
  <img src="src/agribrain/static/brand.svg" alt="AgriBrain-X" width="64" />
  <h1>AgriBrain-X</h1>
  <p><strong>One field. Two harvests.</strong></p>
  <p>A research dashboard for exploring crop stress, simulated panel tilt, solar generation, and farm economics.</p>
  <p><a href="#quick-start">Quick start</a> · <a href="#screenshots">Screenshots</a> · <a href="docs/ARCHITECTURE.md">Architecture</a> · <a href="docs/API.md">JSON API</a> · <a href="docs/README.fa.md">راهنمای فارسی</a></p>
  <p><code>Python 3.11+</code> · <code>Flask</code> · <code>Optional PyTorch / LTC</code> · <code>No frontend build</code></p>
</div>

![AgriBrain-X field monitor: environmental controls, stress index, and a simulated panel orientation](docs/screenshots/01-field-monitor.png)

## What you can explore

- **Field monitor:** change normalized sunlight, temperature, and moisture; compare estimated stress and suggested tilt. Rain and frost overrides are explicit, and the JSON export records the evaluated inputs.
- **Seasonal lab:** generate the same synthetic daily weather again with a seed; view monthly averages across the full scenario.
- **Energy outlook:** compare cumulative fixed-tilt and adaptive-array generation under shared capacity and yield assumptions.
- **Financial model:** compare net income, simple payback, and undiscounted cash flow. Cost, crop value, and incentives are scenario assumptions, not promises.

> **Research simulation, not a farm controller.** The dashboard does not read live sensors or drive hardware. It does not validate crop stress, yield, or investment returns against field measurements.

## Quick start

From this directory, with Python 3.11 or newer:

```bash
python -m venv .venv
source .venv/bin/activate      # PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e .
agribrain
```

Open **<http://127.0.0.1:4561>**. Start in **Field monitor**, set the sliders, and choose **Run field analysis**. Use **Export report** to save the result. A browser and the local Python server are all you need for the dashboard; Node is only used for browser tests and screenshots.

### Run the original LTC checkpoint

The default `demo` engine uses a deterministic heuristic, not a trained network. To request the packaged checkpoint explicitly:

```bash
python -m pip install -e '.[ml]'
agribrain --engine ltc
```

The header and API responses identify the running engine. The LTC path loads a state dictionary with `weights_only=True` on CPU and exits on load errors rather than quietly using another engine. Only use checkpoints you trust. For Linux CPU-only PyTorch commands, see [the architecture guide](docs/ARCHITECTURE.md#ltc-runtime).

## Screenshots

Captured from the running dashboard with Chromium, using the demo engine. Click each screenshot for its full resolution.

| Seasonal lab | Energy outlook |
| :--- | :--- |
| [![Seasonal lab with synthetic crop-stress, temperature and moisture series](docs/screenshots/02-seasonal-lab.png)](docs/screenshots/02-seasonal-lab.png) | [![Energy outlook showing adaptive and fixed array generation](docs/screenshots/03-energy-outlook.png)](docs/screenshots/03-energy-outlook.png) |
| **Financial model** | **Mobile field monitor** |
| [![Cash-flow chart and annual revenue breakdown](docs/screenshots/04-financial-model.png)](docs/screenshots/04-financial-model.png) | [<img src="docs/screenshots/05-mobile-monitor.png" width="218" alt="Field monitor stacked for a mobile viewport">](docs/screenshots/05-mobile-monitor.png) |

For an alternate state, see the [dry-heat scenario](docs/screenshots/06-drought-scenario.png), captured after increasing irradiance and lowering soil moisture.

## Simulation pipeline

```mermaid
flowchart LR
  UI[Dashboard or JSON client] --> API[Flask + input validation]
  API --> FIELD[Field analysis]
  API --> DAY[Seeded synthetic weather]
  FIELD --> ENG{Scoring engine}
  DAY --> ENG
  ENG --> POLICY[Risk scaling / tilt policy]
  POLICY --> MON[Monthly aggregation for seasonal runs]
  API --> YIELD[Capacity and energy assumptions]
  YIELD --> CASH[Cash flow and payback]
  POLICY --> OUT[JSON and dashboard visuals]
  MON --> OUT
  CASH --> OUT
```

The energy and finance views are independent of the stress engine; switching to LTC does not change the financial assumptions. The original notebook and figures are preserved under [`docs/legacy/`](docs/legacy/), with [provenance notes](docs/legacy/README.md).

## Repository layout

```text
AgriBrain-X/
├── .github/                 # CI, dependency updates, issue and PR forms
├── docs/
│   ├── API.md               # Routes, units and payload examples
│   ├── ARCHITECTURE.md      # Pipeline, formulas and model limitations
│   ├── README.fa.md         # راهنمای فارسی
│   ├── legacy/              # Original notebook and historical plots
│   └── screenshots/         # Six dashboard captures
├── scripts/browser.mjs      # Chromium tests + reproducible screenshots
├── src/agribrain/
│   ├── cli.py, web.py       # Launcher and Flask application factory
│   ├── config.py, schemas.py
│   ├── engines.py, network.py
│   ├── control.py, projections.py
│   ├── static/, templates/  # CSS, ES modules, SVG and Jinja
│   └── weights/             # Original LTC checkpoint
├── tests/                   # Unit, API and optional checkpoint tests
├── pyproject.toml           # Python package, extras and CLI entry point
└── package.json              # Browser-test tooling only
```

## Checks and CI

```bash
python -m unittest discover -s tests -v
```

With the server running in a second terminal:

```bash
npm ci
npx playwright install chromium
npm test
npm run screenshots
```

[GitHub Actions](.github/workflows/ci.yml) builds and tests wheels across Python 3.11–3.13, exercises the optional LTC checkpoint separately, and publishes wheel and screenshot artifacts from successful jobs. See [CONTRIBUTING.md](CONTRIBUTING.md) for development and publication notes.

If the project helps your research or teaching, a GitHub star is appreciated.
