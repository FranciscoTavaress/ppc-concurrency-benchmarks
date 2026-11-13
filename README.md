# Kotlin Coroutines vs JVM Threads

An empirical performance study comparing **Kotlin Coroutines** and traditional **JVM Threads** across CPU-bound, I/O-bound, and mixed workloads.

Developed for the **Parallel and Concurrent Programming (PPC)** course at the Faculty of Sciences, University of Lisbon (FCUL).

## Overview

This project investigates how different JVM concurrency models perform under varying workloads, levels of parallelism, and task granularities.

The study compares four execution models:

- **Sequential:** Single-threaded baseline.
- **Java Threads:** One platform thread per task.
- **Thread Pool:** Fixed-size `ExecutorService`.
- **Kotlin Coroutines:** Coroutine-based execution with configurable parallelism.

## Research Questions

- **RQ1:** Do coroutines outperform JVM threads for many I/O-bound tasks?
- **RQ2:** Do coroutines outperform fixed thread pools for CPU-bound work?
- **RQ3:** How does task granularity affect performance?

## Workloads

| Workload | Description | Status |
|---|---|---|
| CPU-bound | Prime number computation | Implemented |
| I/O-bound | Simulated waiting operations | Planned |
| Mixed | Combination of computation and waiting | Planned |

## Benchmark Framework

The Kotlin benchmark framework supports:

- Configurable task and worker counts.
- JVM warm-up and repeated measurements.
- Interleaved execution with reproducible ordering.
- Result validation and timing with `System.nanoTime()`.
- Mean and median execution times.
- CSV export for subsequent statistical analysis.

## Project Structure

```text
src/main/kotlin/
├── benchmark/    # Benchmark infrastructure
├── runners/      # Concurrency models
├── workloads/    # CPU, I/O and mixed workloads
└── Main.kt

results/           # Experimental measurements (CSV)
```

## Running

**Requirements:** JDK 26 and IntelliJ IDEA.

Open the project in IntelliJ IDEA, synchronize Gradle, and execute `MainKt.main()`.

Run the regression tests with `.\gradlew.bat test` in PowerShell or `./gradlew test` on Linux/macOS.

## CPU Pilot

The benchmark counts the primes from 0 through 1,000,000. Each model must return **78,498**. The runners partition the range into half-open intervals, so no number belongs to two chunks.

The pilot uses **1, 2, 4, 8 and 16 tasks**, with the same value as the worker setting for the thread pool and the coroutine dispatcher. The sequential baseline runs the same chunks on one thread; the direct thread model starts one platform thread per task. For each configuration, the benchmark interleaves the four models in a seeded order, with **5 warm-up runs and 20 measured runs per model**.

Each measurement includes splitting and running the work, then combining the results. Direct threads are created for each run. The thread pool is created for each run and shutdown is requested before the timer stops; the benchmark does not wait for full pool termination. Coroutines use a limited-parallelism view of the shared `Dispatchers.Default`. These measurements compare the current implementations, including those lifecycle differences. Varying tasks and workers together does not isolate the effect of task granularity.

The program writes one CSV per configuration to `results/` (80 measurements per file). **Running it again overwrites those five files.** Copy the CSVs elsewhere before rerunning if you want to keep the old measurements.

Pilot environment: Windows (build 26300), Intel Core i5-12600KF (16 logical processors visible), OpenJDK 26.0.1, Kotlin 2.4.20 and kotlinx.coroutines 1.11.0. The pilot was run under the desktop sandbox; the timings are preliminary.

Median time in milliseconds (lower is better):

| Tasks / worker setting | Sequential | Direct threads | Fixed pool | Coroutines |
|---:|---:|---:|---:|---:|
| 1 | 237.82 | 236.41 | 237.18 | 234.67 |
| 2 | 244.19 | 172.64 | 169.13 | 163.58 |
| 4 | 235.13 | 113.25 | 113.63 | 106.42 |
| 8 | 237.92 | 87.40 | 86.49 | 75.12 |
| 16 | 232.93 | 81.14 | 83.17 | 61.31 |

All four models returned 78,498 for every configuration. With one task, their median times were similar; the parallel models showed lower medians with more tasks and workers. This pilot does not establish that one model will be faster across workloads.

## Next Steps

- Implement I/O-bound and mixed workloads.
- Evaluate task granularity and scalability.
- Analyze experimental data using Python (Pandas, Matplotlib and SciPy).
- Produce the final scientific report in LaTeX.

## Author

**Francisco Tavares**  
Master's in Computer Science and Engineering  
Faculty of Sciences, University of Lisbon (FCUL)

*AI tools, including ChatGPT, were used for technical discussion, implementation assistance, and documentation support.*