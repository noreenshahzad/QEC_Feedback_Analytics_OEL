# QEC Feedback Analytics — Parallel Word Count

## Project Overview
This project implements and compares different approaches for parallel word counting on a text corpus. The main objective is to analyze execution time and verify the correctness of each implementation against a serial baseline.

## Implementations

1. **Serial:** Sequential word counting using C++.
2. **OpenMP:** Shared-memory parallel word counting using local maps and critical sections.
3. **MPI:** Distributed word counting using multiple processes and result aggregation.
4. **Python Socket:** Coordinator-worker architecture using TCP sockets for distributing counting tasks.

## Benchmark Configuration

- OpenMP threads: 1, 2, 4, 8
- OpenMP schedules: Static and Dynamic
- OpenMP approaches: Local maps and Critical sections
- MPI processes: 1, 2, 4, 8
- Python Socket workers: 1, 2, 4, 8
- Repetitions: 3 per configuration
- Total benchmark runs: 75

## Benchmark Results

| Implementation | Best Configuration | Average Time (seconds) |
|---|---|---:|
| Serial | 1 process | 0.605235 |
| OpenMP Local | 2 threads, Static | 0.431971 |
| OpenMP Critical | 1 thread, Static | 0.593620 |
| MPI | 4 processes | 0.545778 |
| Python Socket | 2 workers | 4.485613 |

## Correctness Verification

All 75 benchmark runs produced output matching the serial implementation. The `match` column in `results.csv` records the verification result.

## Project Files

- `serial.cpp` — Serial implementation.
- `omp_wc.cpp` — OpenMP implementation.
- `mpi_wc.cpp` — MPI implementation.
- `coordinator.py` — Python coordinator.
- `worker.py` — Python worker.
- `benchmark.py` — Benchmark automation script.
- `results.csv` — Individual benchmark results.
- `serial_output.txt` — Serial reference output.
- `omp_out.txt` — OpenMP output.
- `mpi_out.txt`, `mpi2_out.txt`, `mpi4_out.txt`, `mpi8_out.txt` — MPI outputs.
- `python2_out.txt`, `python4_out.txt`, `python8_out.txt` — Python Socket outputs.

## How to Compile and Run

### Serial
```bash
g++ -O2 serial.cpp -o serial
./serial corpus > serial_output.txt
```

### OpenMP
```bash
g++ -O2 -fopenmp omp_wc.cpp -o omp_wc
OMP_NUM_THREADS=2 OMP_SCHEDULE=static ./omp_wc corpus local > omp_out.txt
```

### MPI
```bash
mpic++ -O2 mpi_wc.cpp -o mpi_wc
mpirun --oversubscribe -n 4 ./mpi_wc corpus > mpi4_out.txt
```

### Python Socket
```bash
python3 coordinator.py corpus 2 > python2_out.txt
```

### Run All Benchmarks
```bash
python3 benchmark.py
```

The benchmark script runs the configured experiments and saves the results in `results.csv`.

## Conclusion

The experiments show that OpenMP with local maps and two threads achieved the best average execution time among the tested configurations. MPI with four processes also performed well. OpenMP critical sections introduced synchronization overhead, while the Python Socket implementation had higher execution time due to communication and coordination overhead.

These results demonstrate that parallel performance depends on the implementation strategy, workload distribution, synchronization, and communication overhead.
