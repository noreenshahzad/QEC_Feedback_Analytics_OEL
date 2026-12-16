
import csv
import os
import re
import subprocess
import statistics
from pathlib import Path

REPEATS = 3
THREADS = [1, 2, 4, 8]
SCHEDULES = ["static", "dynamic,1"]
PROCESSES = [1, 2, 4, 8]

BASELINE = Path("serial_output.txt").read_bytes()
results = []


def run_test(name, config, command, env=None):
    times = []
    matches = []

    print(f"\nRunning: {name} | {config}")

    for run in range(1, REPEATS + 1):
        process = subprocess.run(
            command,
            capture_output=True,
            env=env,
            text=False,
            timeout=600
        )

        if process.returncode != 0:
            raise RuntimeError(
                f"Failed: {name} {config}\n"
                f"{process.stderr.decode(errors='replace')}"
            )

        match = process.stdout == BASELINE

        stderr = process.stderr.decode(
            errors="replace"
        )

        timing_values = re.findall(
            r"(?m)^\s*(\d+\.\d+)\s*$",
            stderr
        )

        if not timing_values:
            raise RuntimeError(
                f"Execution time not found: {name} {config}"
            )

        elapsed = float(timing_values[-1])

        times.append(elapsed)
        matches.append(match)

        results.append({
            "implementation": name,
            "configuration": config,
            "run": run,
            "time_sec": elapsed,
            "match": match
        })

        print(
            f"Run {run}: {elapsed:.6f} sec | "
            f"{'MATCH' if match else 'MISMATCH'}"
        )

    average = statistics.mean(times)

    print(f"Average: {average:.6f} sec")

    if not all(matches):
        raise RuntimeError(
            f"Output mismatch in {name} {config}"
        )


# 1. Serial
for _ in range(REPEATS):
    pass

run_test(
    "Serial",
    "1 process",
    ["./serial", "corpus"]
)

# 2. OpenMP
for mode in ["local", "critical"]:
    for threads in THREADS:
        for schedule in SCHEDULES:
            env = os.environ.copy()
            env["OMP_NUM_THREADS"] = str(threads)
            env["OMP_SCHEDULE"] = schedule

            config = (
                f"{threads} threads, "
                f"{schedule}, {mode}"
            )

            run_test(
                "OpenMP",
                config,
                ["./omp_wc", "corpus", mode],
                env
            )

# 3. MPI
for processes in PROCESSES:
    run_test(
        "MPI",
        f"{processes} processes",
        [
            "mpirun", "--oversubscribe",
            "-np", str(processes),
            "./mpi_wc", "corpus"
        ]
    )

# 4. Python Socket
for workers in PROCESSES:
    run_test(
        "Python Socket",
        f"{workers} workers",
        [
            "python3",
            "coordinator.py",
            "corpus",
            str(workers)
        ]
    )

# Save all individual runs
with open("results.csv", "w", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "implementation",
            "configuration",
            "run",
            "time_sec",
            "match"
        ]
    )

    writer.writeheader()
    writer.writerows(results)

print("\n================================")
print("BENCHMARK COMPLETED SUCCESSFULLY")
print("================================")
print(f"Total runs: {len(results)}")
print("All outputs verified.")
print("File created: results.csv")
