"""Build a local order snapshot and check the six-month holdout."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plotly", action="store_true", help="Also build Chinese and English HTML in figures/")
    parser.add_argument("--notebooks", action="store_true", help="Run both notebooks and keep the originals unchanged")
    args = parser.parse_args()
    steps = ["download_data", "prepare_data", "generate_dashboard", "verify"]
    if args.plotly:
        steps.extend(["generate_dashboard_cn", "generate_plotly_dashboard"])
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    for name in steps:
        print(f"\n>>> {name}", flush=True)
        subprocess.run([sys.executable, "-B", f"scripts/{name}.py"], cwd=ROOT, env=env, check=True)
    if args.notebooks:
        import nbformat
        from nbclient import NotebookClient

        for name in ["01-sql-exploration", "02-trend-analysis-forecast"]:
            path = ROOT / "notebooks" / f"{name}.ipynb"
            nb = nbformat.read(path, as_version=4)
            nbformat.validate(nb)
            client = NotebookClient(nb, kernel_name="python3", timeout=120,
                                    resources={"metadata": {"path": str(path.parent)}})
            client.execute()
            print(f"[OK] {path.name}")
    print("\n[OK] Prepared data/ and figures/dashboard_data.json")


if __name__ == "__main__":
    main()
