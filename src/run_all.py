"""
Run the whole project from raw data to dashboard data, in order, and stop at the first failure.
This is the reproducibility test: if it finishes, anyone who clones the repo can rebuild every number.

    python src/run_all.py
"""
import subprocess
import sys
import time

STEPS = [
    ("Clean the raw data",                    "src/clean.py"),
    ("Verify the cleaned data (17 checks)",   "src/checks.py"),
    ("Build the DuckDB database",             "src/build_db.py"),
    ("Cross-check all 12 answers",            "src/crosscheck.py"),
    ("Experiment readout",                    "src/experiment.py"),
    ("Bonus: daytime spillover",              "src/bonus_halo.py"),
    ("Bonus: 4-week night forecast",          "src/forecast.py"),
    ("Build dashboard data",                  "src/build_dashboard_data.py"),
]


def run(steps=STEPS):
    for i, (label, script) in enumerate(steps, 1):
        start = time.time()
        result = subprocess.run([sys.executable, script], capture_output=True, text=True)
        status = "OK  " if result.returncode == 0 else "FAIL"
        print(f"[{i}/{len(steps)}] {status} {label:40} {script}  ({time.time() - start:.0f}s)")
        if result.returncode != 0:
            print("\n----- error output -----\n" + result.stderr[-1500:] + result.stdout[-500:])
            sys.exit(1)
    print("\nAll steps passed. Now start the dashboard:  streamlit run dashboard/app.py")


if __name__ == "__main__":
    run()