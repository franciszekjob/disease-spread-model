# Disease Spread Model for AGH

Mesa-based aplikacja do symulacji rozprzestrzeniania chorób na kampusie AGH. Model V1 odwzorowuje pół-realny kampus z warstwami kontaktów:

- `dom/akademik`
- `zajęcia`
- `społeczność kampusowa`
- `wydarzenia społeczne` z cyklicznym „czwartkiem studenckim”

Rdzeń epidemiologiczny używa stanu `SEIR+Q` dla studentów i działa w kroku czasowym `1 godzina`.

## Funkcje

- interaktywny tryb `web` na `mesa==2.4.0`
- tryb `batch` do powtórzeń Monte Carlo i eksportu CSV
- pełna reprodukowalność przez `random_seed`
- syntetyczny generator kampusu oraz obsługa wejściowego scenariusza YAML
- interwencje: izolacja objawowych, tracing po stałych grupach, kwarantanna, nauka zdalna, limity wydarzeń, dystans społeczny

## Instalacja

```bash
uv sync
```

## Uruchamianie

Interaktywny serwer Mesa:

```bash
uv run python main.py web --scenario examples/default_scenario.yaml --port 8521
```

Eksperyment batch:

```bash
uv run python main.py batch --scenario examples/default_scenario.yaml --repetitions 20 --output outputs/batch_results.csv
```

Możesz też użyć entrypointu pakietu:

```bash
uv run python -m disease_spread_model web
```

## Konfiguracja

Główny obiekt scenariusza to `SimulationConfig`, z sekcjami:

- `population`
- `campus`
- `disease`
- `schedule`
- `interventions`
- `runtime`
- `output`

Przykładowy scenariusz i specyfikacja batch znajdują się w [examples/default_scenario.yaml](/Users/franciszekjob/studia/AGH/s8/mmis/disease-spread-model/examples/default_scenario.yaml).

## Testy

```bash
uv run python -m unittest discover -s tests -v
```
