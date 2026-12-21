# JSON API

The local base URL is `http://127.0.0.1:4561`. POST routes take a JSON object. Omitted known fields use defaults, unknown fields are ignored, and invalid field values receive a `400` with an `error` string. Booleans and numeric strings are not accepted where a number is required. JSON request bodies are limited to 16 KiB.

| Method | Route | Output |
| --- | --- | --- |
| GET | `/api/health` | `status`, active `engine` (`demo` or `ltc`) |
| POST | `/api/analyze` | Input echo, stress index, angle, mode, and narrative |
| POST | `/api/seasonal` | Monthly means, peak risk, and daily mean risk |
| POST | `/api/project` | Annual assumptions, energy, benefit categories, cash-flow series, and payback |

## Analyze one field scenario

```bash
curl -sS http://127.0.0.1:4561/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{"sun":0.78,"temperature":0.64,"moisture":0.41,"duration":15,"current_angle":35,"rain":true}'
```

- `sun`, `temperature`, and `moisture`: normalized `[0, 1]`; default `0.78`, `0.64`, `0.41`.
- `duration`: integer seconds in `[1, 60]`; default `15`. `current_angle`: `[0, 180]` degrees; default `35`.
- `rain`, `frost`: booleans, default `false`. Frost takes precedence.
- Output `risk` is an index in `[0, 1]`. `angle` and `angle_change` are degrees. `raw_score` is the pre-policy estimate.

## Simulate seasons and build an energy/finance scenario

```bash
curl -sS http://127.0.0.1:4561/api/seasonal \
  -H 'Content-Type: application/json' -d '{"years":3,"seed":42}'
curl -sS http://127.0.0.1:4561/api/project \
  -H 'Content-Type: application/json' -d '{"years":8,"panels":2400,"capex_per_watt":0.95}'
```

`years` is an integer from `1` to `25` (API default `8`; seasonal dashboard default `3`). `seed` is an integer from `0` to `4294967295` (default `42`); only the seasonal engine uses it. `panels` is an integer from `1` to `100000` (default `2400`); `capex_per_watt` is from `0.5` to `2` USD/W (default `0.95`). These two fields only affect energy/finance projections.

`/api/seasonal` reports 12 observations per year: `risk`, `temperature` and `moisture` are normalized monthly means; `angle` is a mean recommendation in degrees. `peak_risk` is the largest monthly mean and `mean_risk` is weighted by days. `/api/project` reports capacity in kWp, energy in kWh, money in USD and payback in years; `series` starts at year 0. The dashboards scale values to MWp, GWh and million USD where appropriate. See [formulas and limitations](ARCHITECTURE.md).
