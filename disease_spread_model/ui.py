from __future__ import annotations

from mesa.visualization.ModularVisualization import ModularServer
from mesa.visualization.UserParam import Checkbox, NumberInput, Slider
from mesa.visualization.modules import BarChartModule, ChartModule, PieChartModule, TextElement

from .config import SimulationConfig
from .model import DiseaseSpreadModel


class StatusText(TextElement):
    def render(self, model: DiseaseSpreadModel) -> str:
        activation = "aktywna" if model.intervention_state.active else "nieaktywna"
        return (
            f"Dzien: {model.current_day}, godzina: {model.current_hour % 24}, "
            f"interwencja: {activation}, aktywne infekcje: {model.active_infections}"
        )


def create_server(config: SimulationConfig | None = None, port: int = 8521) -> ModularServer:
    compartments = ChartModule(
        [
            {"Label": "S", "Color": "#1d4ed8"},
            {"Label": "E", "Color": "#f59e0b"},
            {"Label": "I", "Color": "#dc2626"},
            {"Label": "Q", "Color": "#7c3aed"},
            {"Label": "R", "Color": "#15803d"},
        ]
    )
    epidemic_curve = ChartModule(
        [
            {"Label": "Daily New Infections", "Color": "#ea580c"},
            {"Label": "Active Quarantines", "Color": "#6d28d9"},
        ]
    )
    layer_chart = BarChartModule(
        [
            {"Label": "Home Layer Infections", "Color": "#2563eb"},
            {"Label": "Class Layer Infections", "Color": "#059669"},
            {"Label": "Campus Layer Infections", "Color": "#d97706"},
            {"Label": "Event Layer Infections", "Color": "#dc2626"},
        ]
    )
    context_chart = PieChartModule(
        [
            {"Label": "Home Context", "Color": "#93c5fd"},
            {"Label": "Class Context", "Color": "#86efac"},
            {"Label": "Campus Context", "Color": "#fdba74"},
            {"Label": "Event Context", "Color": "#fca5a5"},
            {"Label": "Isolation Context", "Color": "#c4b5fd"},
        ]
    )

    model_params = {
        "config": config or SimulationConfig(),
        "population_size": Slider("Populacja", 2_000, 200, 10_000, 100),
        "dorm_resident_share": Slider("Udzial w akademikach", 0.45, 0.05, 0.95, 0.05),
        "class_group_count": Slider("Liczba grup zajeciowych", 80, 10, 250, 5),
        "beta_home": Slider("Beta dom", 0.08, 0.0, 0.2, 0.005),
        "beta_class": Slider("Beta zajecia", 0.05, 0.0, 0.2, 0.005),
        "beta_campus": Slider("Beta kampus", 0.03, 0.0, 0.2, 0.005),
        "beta_event": Slider("Beta wydarzenia", 0.07, 0.0, 0.25, 0.005),
        "incubation_hours_min": Slider("Inkubacja min (h)", 36, 12, 120, 6),
        "incubation_hours_max": Slider("Inkubacja max (h)", 96, 24, 168, 6),
        "asymptomatic_share": Slider("Udzial asymptomatycznych", 0.35, 0.0, 0.9, 0.05),
        "mean_compliance": Slider("Sredni compliance", 0.7, 0.0, 1.0, 0.05),
        "isolate_symptomatic": Checkbox("Izoluj objawowych", False),
        "quarantine_contacts": Checkbox("Kwarantanna kontaktow stalych", False),
        "cancel_events": Checkbox("Anuluj wydarzenia", False),
        "remote_learning_share": Slider("Udzial zajec zdalnych", 0.0, 0.0, 1.0, 0.05),
        "distancing_multiplier": Slider("Mnoznik dystansu", 1.0, 0.2, 1.0, 0.05),
        "social_contact_reduction": Slider("Redukcja kontaktow spolecznych", 0.0, 0.0, 1.0, 0.05),
        "event_capacity_multiplier": Slider("Pojemnosc wydarzen", 1.0, 0.0, 1.0, 0.05),
        "random_seed": NumberInput("Seed", 42),
        "simulation_days": NumberInput("Dni symulacji", 90),
    }

    server = ModularServer(
        DiseaseSpreadModel,
        [StatusText(), compartments, epidemic_curve, layer_chart, context_chart],
        "AGH Disease Spread Model",
        model_params,
    )
    server.port = port
    return server
