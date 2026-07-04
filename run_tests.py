import subprocess
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent
    result = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q"], cwd=root)
    if result.returncode != 0:
        return result.returncode

    subprocess.run(
        [
            sys.executable,
            "run_experiments.py",
            "--name",
            "test_batch",
            "--steps",
            "60",
            "--passengers",
            "25",
            "--drt",
            "4",
        ],
        cwd=root,
        check=True,
    )
    output = root / "output" / "test_batch"
    required = [
        output / "steps.csv",
        output / "arrivals.csv",
        output / "simulation_timeseries.png",
        root / "output" / "summary_table.csv",
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        print("Brakujące pliki raportu:", ", ".join(missing))
        return 1

    print("Testy i generowanie raportów zakończone pomyślnie.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
