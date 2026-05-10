# Disease Spread Simulation (Agent-Based Model)

Agent-based model of infectious disease spread among AGH students using [Mesa](https://mesa.readthedocs.io/) (v2.x). Each student is an agent with health state and schedule; **transmission** is stochastic, **well-mixed within hourly venue buckets** (dorm squad, dorm floor, in-person lecture bucket, Miasteczko), not a pairwise contact network or a grid walk.

## Features

- ~7k students: dorm residents (squads of 4) + commuters; **280** cohorts of **25** (``students_per_class``; quotas split res/com across cohorts).
- Hourly ticks, SEIR + asymptomatic (`S → E → Ia/Is → R`); Ia infectiousness scaled by `beta_asymptomatic_factor` (default 0.5 vs Is)
- Places from `src/disease_spread_model/places.json` (dorms, pavilions, Miasteczko)
- Interventions: online lecture probability, social distancing (lectures + Miasteczko), symptom & squad quarantine, Thursday Miasteczko “curfew” factor
- Lecture keys are **per cohort** (`LE|cohort|building`) — parallel cohorts in the same building at the same hour do **not** mix (small-class semantics).

## Math (snapshot)

- **Within bucket** with `n` co-located agents, `I_eff = Σ` (1 for each `Is`, `beta_asymptomatic_factor` for each `Ia`), per-susceptible escape probability `exp(-β_eff · I_eff / (n−1))` for `n ≥ 2`, so `P(new infection) = 1 − exp(-β_eff · I_eff / (n−1))` per hour.
- **β_eff** = `beta_base_hourly × beta_mult_<setting> × social_distancing_factor` (distancing applies to lecture + Miasteczko only).
- **`target_r0`** in `SimConfig` is a calibration **target**, not applied automatically — use `scripts/calibrate_beta.py`.

## Prerequisites

- Python >= 3.13  
- [uv](https://docs.astral.sh/uv/)

## Installation

```bash
uv sync
```

## Usage

**Single run** (CSV + SEIR + daily incidence + infections-by-setting plots; add `--geo` for map frames + GIF):

```bash
uv run agh-sim --out-dir figures
# or
uv run python -m disease_spread_model.runner --hours $((100*24))
```

Geo frames sample infectious counts at **`geo_snapshot_hours`** (default: 12 only) using the **same** locations as the simulation for that hour (no RNG re-roll). Use e.g. `with_overrides(..., geo_snapshot_hours=(8, 12, 18))` for more frames per day.

**Calibrate β** against a simple proxy for `target_r` (heterogeneous model — read script docstring):

```bash
uv run python scripts/calibrate_beta.py --target 1.8 --replicates 8
```

**Parameter sweep** (ρ_online × replicates):

```bash
uv run python scripts/sweep.py --out figures/sweep_rho_online.png
```

**Live web dashboard** (recommended — real-time Plotly graphs + **scatter map** in local east/north metres from lat/lon in `places.json`; markers = infectious count on site this hour — not an OSM/tile basemap):

```bash
uv sync
uv run agh-dashboard
```

Open **http://127.0.0.1:8050** — use **Play** / **Pause**, **burst** (hours per tick), and **Reset model** after changing scenario sliders.

**Mesa `ModularServer` (`agh-viz`)** — legacy chart-only UI (no map). Prefer `agh-dashboard`. May break on Mesa 3.x.

```bash
uv run agh-viz
```

**Plot places** (scatter of `places.json`):

```bash
uv run python scripts/plot_places.py
```

## Tests

```bash
uv run python -m unittest discover -s tests -v
```
