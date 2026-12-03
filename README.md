# Kotlin Coroutines vs JVM Threads Across CPU, I/O and Mixed Workloads

## Introduction

This PPC project at FCUL investigates how execution time, scalability, and memory use vary across **Sequential, Threads, Pool, and Coroutines**. It compares **CPU** prime counting, **IO** HTTP requests to a local server, and **MIXED** DNA processing followed by HTTP requests. CPU work stays fixed as task count increases; IO and MIXED perform more total work.

Read the included [research paper](paper/main.pdf) for the methodology, definitive results, and limitations. You can run custom benchmarks or reproduce the analysis from the included data.

## Prerequisites

- **Windows 11** (tested), **PowerShell 5.1 or 7**, and **Git**. Memory measurement uses Win32; Linux/macOS support is not provided.
- **JDK 26** for benchmarks and the server. Gradle can provision it through its configured toolchain resolver when launched with a compatible Java installation (Java 22 was tested).
- **Python 3.12** and the packages in `requirements.txt` for analysis.
- Internet access for initial dependency/toolchain downloads. The **Gradle Wrapper is included**; no IDE or separate Gradle installation is required.

LaTeX is not needed to run benchmarks, reproduce analysis, generate figures, or read the included PDF. See [Troubleshooting](#troubleshooting) for common setup issues.

## Getting Started

```powershell
git clone https://github.com/FranciscoTavaress/ppc-concurrency-benchmarks.git
Set-Location ppc-concurrency-benchmarks
.\gradlew.bat build
.\gradlew.bat test
```

**Run all subsequent commands from the repository root**, including commands in a second terminal.

## Workflow A — Run Custom Benchmarks

If PowerShell blocks `.ps1` scripts, see [Troubleshooting](#troubleshooting).

Run a small CPU check across all four models; no HTTP server is needed:

```powershell
.\run-benchmarks.ps1 -Workload CPU -TaskCounts 4 -WorkerCount 2 -Warmups 1 -Measurements 2 -Repetitions 1
```

For IO and MIXED, start the HTTP server in **terminal 1**:

```powershell
.\start-server.ps1
```

Wait for the server-running message at `127.0.0.1:8080/work`. Leave it running and execute the clients in **terminal 2**; stop the server with **Ctrl+C** when finished:

```powershell
.\run-benchmarks.ps1 -Workload IO -TaskCounts 2 -WorkerCount 2 -Warmups 1 -Measurements 2 -Repetitions 1
.\run-benchmarks.ps1 -Workload MIXED -TaskCounts 1 -WorkerCount 2 -Warmups 1 -Measurements 2 -Repetitions 1
```

| Parameter | Meaning |
| --- | --- |
| `-Workload` | CPU, IO, or MIXED. |
| `-TaskCounts` | Tasks per configuration; accepts multiple values, e.g. `4,16,32`. |
| `-WorkerCount` | Pool size for POOL; execution parallelism limit for COROUTINES. |
| `-Warmups` | Warm-up iterations per JVM, excluded from measurements. |
| `-Measurements` | Measured iterations per JVM. |
| `-Repetitions` | Independent JVM executions per model/task-count configuration. |

SEQUENTIAL ignores the worker count; THREADS creates one platform thread per task. Coroutine workers limit execution, not pending HTTP requests, so equal worker settings do not imply equal concurrency.

Benchmark measurements are saved in `results/exploratory/`, while generated charts and summaries are saved in `analysis/output/exploratory/`. Both use `<workload>/<campaignId>/` subdirectories; each campaign's unique ID keeps custom runs separate from the original experiments. The small examples above check functionality; they are not sufficient for performance conclusions.

### Analyze Custom Results

Create the Python environment once, install dependencies, then analyze completed exploratory campaigns:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe analysis/analyze.py --kind exploratory
```

## Workflow B — Reproduce the Scientific Analysis

The **seven definitive `PPC-FINAL-V1` campaigns are already included** in `results/definitive/`. No new benchmarks or HTTP server are needed. Use the Python environment above; if it does not exist yet, run the first two commands in [Analyze Custom Results](#analyze-custom-results).

```powershell
.\.venv\Scripts\python.exe analysis/analyze.py --kind definitive
.\.venv\Scripts\python.exe analysis/compare_workers.py --kind definitive `
    --workers-1 results/definitive/cpu/20261118-122810-63973459 `
    --workers-2 results/definitive/cpu/20261118-122854-d76bd846 `
    --workers-4 results/definitive/cpu/20261118-122929-965e86da `
    --workers-8 results/definitive/cpu/20261118-122958-4c352584
.\.venv\Scripts\python.exe analysis/final_statistics.py
.\.venv\Scripts\python.exe analysis/prepare_paper_figures.py
.\.venv\Scripts\python.exe -m unittest discover -s analysis -p "test_*.py"
```

Outputs are regenerated in `analysis/output/definitive/`, `analysis/output/worker_comparison/definitive/`, and `analysis/output/final_statistics/`; the three paper figures are written to `paper/figures/`. **Original measurements and manifests in `results/definitive/` remain unchanged.** Each JVM mean is an independent statistical observation; internal iterations are not independent samples.

Running `prepare_paper_figures.py` may mark the three tracked PDFs in `paper/figures/` as modified in Git, even when their visual content is unchanged.

## Cleanup

Preview first, then choose exploratory campaigns, derived analysis outputs, or both:

```powershell
.\clean-results.ps1 -AllGenerated -WhatIf
.\clean-results.ps1 -Exploratory
.\clean-results.ps1 -Analysis
.\clean-results.ps1 -AllGenerated
```

Deletion asks for confirmation; `-Confirm:$false` explicitly bypasses it. Only recognised, untracked generated files are eligible. **Tracked files, all definitive datasets, and everything under `paper/` are protected.**

## Troubleshooting

- **PowerShell blocks scripts:** review and trust the repository scripts first, then run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`. This affects only the current PowerShell session.
- **Java setup:** check `java -version` and ensure `JAVA_HOME`, if set, points to a valid JDK. Gradle's own JVM and its JDK 26 toolchain can differ. Both launchers use the selected Java 26; provisioning does not change PATH or `JAVA_HOME`. Check internet access if dependency/toolchain downloads fail.
- **Python imports fail:** install dependencies with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and use that same Python executable for analysis.
- **Native-access warnings:** launchers enable native access for JNA/Win32. Gradle may still warn from its own JVM; warnings alone are not execution failures. Investigate nonzero exits or server errors; ensure port 8080 is available before starting the server.

## Submission and AI Usage

Include paper source/PDF, code, data, and reproduction material in the delivery commit; tag it **`submitted`** before the course deadline and share the repository through Moodle. Commit, push, tagging, and submission are manual author actions.

**Francisco Tavares** — Master's in Informatics Engineering, FCUL; [fc68018@alunos.ciencias.ulisboa.pt](mailto:fc68018@alunos.ciencias.ulisboa.pt).

ChatGPT and OpenAI Codex supported project design, implementation, analysis, debugging, and manuscript preparation. The author remains responsible for the experiments, verification, and conclusions.
