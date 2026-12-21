# Architecture and assumptions

## Boundaries

`web.py` validates JSON through `schemas.py`, injects an `Engine`, and delegates computation to `control.py` or `projections.py`. The core receives typed scenario objects and can be tested without a browser. `network.py` is only imported by `LTCEngine` so the demo does not import PyTorch. `config.py` contains a single set of energy and financial assumptions used by both projection views.

The Jinja template renders the app shell and initial report. `dashboard.js` handles interaction, requests, and exports. `charts.js` turns response series into responsive SVG; CSS and illustrations are bundled with the wheel. The dashboard does not send scenario data to any third party.

## Field policy

1. Score the normalized features in order: irradiance, ambient temperature, soil moisture.
2. When moisture is below 0.30 and temperature exceeds 0.65 or irradiance exceeds 0.70, multiply the raw score by `1 + 0.05 × duration_seconds`.
3. Map the resulting score from `[0.12, 0.45]` to `[0, 1]`, clipping outside the interval. This is a stress index, not a calibrated probability.
4. The normal tilt is `35 + 145 × stress_index`. Rain overrides to 75°, frost to 180°; frost wins if both are set. Overrides do not overwrite the risk estimate. The 0–180° dial is a simulation convention, not a specification for actuators.

The demo heuristic is `0.02 + 0.12 × sun + 0.12 × temperature + 0.18 × (1 − moisture)²`. It has no training data or calibration claims.

## LTC runtime

The notebook architecture is preserved: `Linear(3, 16)` → `LTC` with `AutoNCP(16, 1)` → sigmoid. The provided checkpoint is loaded as a CPU state dict without arbitrary-pickle fallback. Inputs have shape `(batch, 1, 3)`. The recurrent state is reset for each sample; neither monitor nor seasonal replay carries hidden state across observations. Persistence in monitor mode comes from policy, not a recurrent multistep forecast.

On Linux, to avoid fetching GPU packages for this project:

```bash
python -m pip install 'torch==2.8.0+cpu' --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e '.[ml]'
AGRI_TEST_LTC=1 python -m unittest discover -s tests -v
agribrain --engine ltc
```

For other platforms, use the matching CPU distribution from [PyTorch](https://pytorch.org/get-started/locally/). There is no training dataset, training pipeline, or quantitative validation claim in this repository.

## Seasonal simulation

The generator combines an annual sine wave and seeded Gaussian noise, then clips features to `[0, 1]`. It applies independent daily inference and notebook-inspired adjustments for rainy conditions (wet soil plus low solar input) and hot/dry conditions. It averages all synthetic days by calendar month using 365-day years. The same seed and engine reproduce the same scenario within the same runtime; this is not a climate model.

## Energy and finances

| Assumption | Default |
| --- | --- |
| Module power | 550 W |
| Fixed specific yield | 1,700 kWh/kWp/year |
| Adaptive energy uplift | 25% over fixed |
| Energy tariff (both systems) | $0.25/kWh |
| Adaptive CAPEX premium | 20% over fixed |
| Annual OPEX | $10/panel fixed; $3/panel adaptive |
| Crop value in adaptive scenario | $150,000/ha × 30%, at 2,000 panels/ha |
| Illustrative incentive | $0.02 per adaptive kWh |
| Illustrative cleaning benefit | $1,600/MWp/year |

- Capacity (kWp) = panels × panel watts / 1,000.
- Annual fixed generation = capacity × specific yield; adaptive generation adds the assumed uplift.
- Net income = annual energy and other modeled benefits − annual OPEX.
- Cumulative cash flow = year × annual net income − CAPEX. Year 0 includes the upfront cost.
- Simple payback = CAPEX / annual net income, or `null` when net income is non-positive.

These are stylized estimates. The model does not account for site/weather calibration, curtailment, degradation, financing, discounting, taxes, costs of crop production, or jurisdiction-specific eligibility for incentives. Adaptive revenue categories are assumed independent. Review assumptions before comparing real installations.

## Delivery pipeline

```mermaid
flowchart LR
  A[Push or pull request] --> B[Build and install wheel]
  A --> C[Install CPU PyTorch]
  A --> D[Start app and Chromium]
  B --> E[Unit and API matrix]
  C --> F[Strict checkpoint and inference checks]
  D --> G[Browser smoke tests and screenshots]
  E --> H[Wheel artifact]
  G --> I[Screenshot artifact]
```
