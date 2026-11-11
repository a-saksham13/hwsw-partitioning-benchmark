from hwswbench.io import load_problem_json, save_problem_json
from hwswbench.synthetic import generate_random_dag


def test_problem_json_round_trip(tmp_path):
    original = generate_random_dag(n_tasks=9, seed=321)
    path = tmp_path / "nested" / "instance.json"
    metadata = {"seed": 321, "suite": "unit-test"}

    save_problem_json(original, path, metadata=metadata)
    loaded, loaded_metadata = load_problem_json(path)

    assert loaded == original
    assert loaded_metadata == metadata
    assert loaded.evaluate((0,) * loaded.n_tasks) == original.evaluate(
        (0,) * original.n_tasks
    )
