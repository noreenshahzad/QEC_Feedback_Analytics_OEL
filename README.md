# QEC Feedback Analytics — Parallel Word Count

## 1. Project Overview

This project implements and compares different approaches for word counting on a text corpus. The main objective is to study parallel processing performance, execution time, workload distribution, and correctness against a serial baseline.

The project includes Serial C++, OpenMP, MPI, and Python Socket-based implementations.

## 2. Implementations

1. **Serial:** Sequential word counting using C++.
2. **OpenMP:** Shared-memory parallel word counting using local maps and critical sections.
3. **MPI:** Distributed word counting using multiple processes, data gathering, and reduction.
4. **Python Socket:** Coordinator-worker architecture using TCP sockets.
5. **Failure Recovery:** A recovery-enabled coordinator reassigns incomplete tasks when a worker fails.

## 3. Benchmark Configuration

- OpenMP threads: 1, 2, 4, 8
- OpenMP schedules: Static and Dynamic
- OpenMP approaches: Local maps and Critical sections
- MPI processes: 1, 2, 4, 8
- Python Socket workers: 1, 2, 4, 8
- Repetitions: 3 per configuration
- Total benchmark runs: 75

## 4. Benchmark Results

The following table shows the median execution time for the best configuration of each implementation.

| Implementation | Best Configuration | Median Time (seconds) |
|---|---|---:|
| Serial | 1 process | 0.596276 |
| OpenMP Local | 2 threads, Dynamic | 0.432692 |
| OpenMP Critical | 1 thread, Static | 0.594270 |
| MPI | 4 processes | 0.542127 |
| Python Socket | 2 workers | 4.414192 |

## 5. Correctness Verification

All 75 benchmark runs produced results matching the serial implementation. The `match` column in `results.csv` records the correctness verification.

The final output contained:

- Total words: 9,922,761
- Distinct words: 106,170
- Top 20 words: Identical across implementations.

The MPI and worker failure recovery outputs were also compared with the serial output using `diff` and produced exact matches.

## 6. Worker Failure Recovery

The recovery-enabled socket implementation uses a coordinator-worker architecture.

- The coordinator assigns files to available workers.
- Workers process their assigned files and return word counts.
- If a worker fails, the coordinator detects the disconnection.
- The incomplete task is placed back into the pending queue.
- Another available worker processes the reassigned file.
- The final result is aggregated without losing or double-counting completed files.

The failure test was performed using four workers. One worker was deliberately terminated during execution.

**Failure test result:**
- Worker failure detected.
- Incomplete file successfully reassigned.
- Completed files: 56/56.
- Final output matched the serial baseline.

## 7. Project Files

- `serial.cpp` — Serial implementation.
- `omp_wc.cpp` — OpenMP implementation.
- `mpi_wc.cpp` — MPI implementation.
- `coordinator.py` — Original Python socket coordinator.
- `worker.py` — Original Python socket worker.
- `coordinator_recovery.py` — Coordinator with failure recovery.
- `worker_recovery.py` — Recovery-enabled worker.
- `benchmark.py` — Benchmark automation script.
- `results.csv` — Individual benchmark results.
- `serial_output.txt` — Serial reference output.
- `omp_out.txt` — OpenMP output.
- `mpi_out.txt`, `mpi2_out.txt`, `mpi4_out.txt`, `mpi8_out.txt` — MPI outputs.
- `python2_out.txt`, `python4_out.txt`, `python8_out.txt` — Python Socket outputs.

## 8. How to Compile and Run

### Serial

```bash
g++ -O2 serial.cpp -o serial
./serial corpus > serial_output.txt
```

### OpenMP

```bash
g++ -O2 -fopenmp omp_wc.cpp -o omp_wc
OMP_NUM_THREADS=2 OMP_SCHEDULE=dynamic,1 ./omp_wc corpus local
```

### MPI

```bash
mpic++ -O2 mpi_wc.cpp -o mpi_wc
mpirun --oversubscribe -np 4 ./mpi_wc corpus
```

### Python Socket

```bash
python3 coordinator.py corpus 2
```

### Python Socket with Failure Recovery

Normal execution:

```bash
python3 coordinator_recovery.py corpus 4
```

Failure simulation:

```bash
python3 coordinator_recovery.py corpus 4 --test-failure
```

### Run All Benchmarks

```bash
python3 benchmark.py
```

The benchmark script executes the configured experiments and saves the results in `results.csv`.

## 9. Performance Analysis and Conclusion

The results show that OpenMP with local maps and two dynamic-scheduled threads achieved the lowest median execution time among the tested configurations.

MPI with four processes also performed well. Increasing the number of threads or processes did not always improve performance because of synchronization, communication, and workload overhead.

The OpenMP critical-section approach introduced synchronization contention. The Python Socket implementation had higher execution time because of communication and coordination overhead.

The failure recovery experiment demonstrated that incomplete tasks can be reassigned after a worker failure while preserving the correct final word counts.
