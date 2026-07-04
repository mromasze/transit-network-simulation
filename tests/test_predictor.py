from src.network import build_synthetic_ring_radial
from src.predictor import train_predictor


def test_predictor_trains_and_predicts():
    network = build_synthetic_ring_radial(ring_size=8, num_spokes=8, nodes_per_spoke=1)
    bundle = train_predictor(node_ids=network.hub_nodes, epochs=20, hidden_dim=32, seed=0)
    demand = bundle.predict_hourly_demand(hour=8)
    assert len(demand) == 8
    assert all(value >= 0 for value in demand.values())
    assert bundle.spawn_count(hour=8) >= 1
