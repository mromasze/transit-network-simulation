from src.agents import PassengerAgent, PassengerState
from src.model import TransportModel


def test_passenger_total_cost_formula():
    model = TransportModel(
        num_passengers=1,
        num_drt=1,
        num_main_line=1,
        spawn_mode="fixed",
        use_predictor=False,
        seed=1,
    )
    passenger = next(agent for agent in model.schedule.agents if isinstance(agent, PassengerAgent))
    passenger.t_wait = 4
    passenger.t_travel = 10
    passenger.transfers = 2
    passenger.update_total_cost()
    expected = (model.alpha * 4) + (model.beta * 10) + (2 * model.gamma)
    assert passenger.t_total == expected


def test_model_spawns_requested_fleet():
    model = TransportModel(num_passengers=10, num_drt=7, num_main_line=5, use_predictor=False, spawn_mode="fixed", seed=1)
    assert model.count_drt() == 7
    assert model.count_main_lines() == 5
    assert len(model.main_line_paths) == 5


def test_simulation_runs_and_collects_metrics():
    model = TransportModel(
        num_passengers=20,
        num_drt=4,
        num_main_line=2,
        spawn_mode="fixed",
        use_predictor=True,
        predictor_epochs=10,
        seed=7,
    )
    for _ in range(80):
        model.step()

    summary = model.metrics.summary()
    steps_df = model.metrics.steps_dataframe()
    assert len(steps_df) == 80
    assert summary["completed_trips"] >= 0
    assert model.predictor is not None


def test_drt_fleet_count_stable_during_simulation():
    model = TransportModel(
        num_passengers=30,
        num_drt=10,
        num_main_line=3,
        spawn_mode="fixed",
        use_predictor=False,
        seed=42,
    )
    assert model.count_drt() == 10
    for _ in range(50):
        model.step()
        assert model.count_drt() == model.num_drt
    assert len(model.drt_fleet_summary()) == 10


def test_transfer_is_counted():
    model = TransportModel(
        num_passengers=15,
        num_drt=5,
        num_main_line=3,
        spawn_mode="fixed",
        use_predictor=False,
        seed=3,
    )
    for _ in range(120):
        model.step()

    arrivals = model.metrics.arrivals_dataframe()
    if not arrivals.empty:
        assert arrivals["transfers"].max() >= 1
