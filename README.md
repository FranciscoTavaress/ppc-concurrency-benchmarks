# Kotlin Coroutines vs JVM Threads Across CPU, I/O and Mixed Workloads

An experimental project for Programação Paralela e Concorrente (PPC), FCUL, comparing four execution models across CPU, HTTP I/O, and mixed workloads. Read the included [research paper](paper/main.pdf) for methods, results, and limitations.

**Choose a workflow:** [A: run your own benchmarks](#workflow-a--run-your-own-benchmarks), or [B: reproduce the scientific analysis](#workflow-b--reproduce-the-scientific-analysis) from the seven included datasets. Reanalysis does not require new benchmarks or LaTeX.

## Prerequisites and Quick Start (Windows)

- **Windows 11** (tested), PowerShell 5.1 or 7, and Git. Memory measurement uses JNA/Win32; Linux/macOS support is not provided.
- **JDK 26** is required for compilation and benchmark/server execution. Installing it and selecting it through `JAVA_HOME`/`PATH` is the simplest setup. A compatible bootstrap JDK (Java 22 was tested) can also launch Gradle, whose configured Foojay resolver can provision JDK 26.
- Internet access for initial Gradle/dependency/toolchain downloads; no separate Gradle installation or IDE is needed.
- Optional: **Python 3.12** for analysis. **MiKTeX or TeX Live** is needed only to rebuild the complete paper, not to run benchmarks, Python analysis, or generate PDF figures.

```powershell
git clone https://github.com/FranciscoTavaress/ppc-concurrency-benchmarks.git
Set-Location ppc-concurrency-benchmarks
java -version
.\gradlew.bat build
.\gradlew.bat test
.\run-benchmarks.ps1 -Workload CPU -TaskCounts 4 -WorkerCount 2 -Warmups 1 -Measurements 2 -Repetitions 1
```

**All following commands run from the repository root.**

## Workloads and Models

| Workload | Work per iteration |
| --- | --- |
| `CPU` | Count 78,498 primes in `[0, 1_000_001)`, partitioned into tasks; total work stays fixed. |
| `IO` | One GET per task to `http://127.0.0.1:8080/work`, with approximately 100 ms of simulated server wait. |
| `MIXED` | Each task counts 6-mers over a shared, read-only, four-million-base DNA sequence using its own map, then performs one GET. |

More tasks increase total work for IO/MIXED, but only change granularity for CPU.

| Model | Strategy |
| --- | --- |
| `SEQUENTIAL` | Execute tasks sequentially; ignores `workerCount`. |
| `THREADS` | One platform thread per task, then join; ignores `workerCount`. |
| `POOL` | Fixed pool of `workerCount` workers; HTTP requests block workers. |
| `COROUTINES` | `Dispatchers.Default.limitedParallelism(workerCount)` and asynchronous HTTP via `sendAsync().await()`. |

`limitedParallelism` limits execution, not pending HTTP requests. Equal worker settings do not imply equal concurrency. Timings include runner setup and aggregation, including a new pool per invocation.

## Workflow A — Run Your Own Benchmarks

The Quick Start is a small functional check: all four models run in separate JVMs. Choose workload, tasks, workers, warm-ups, measurements, and independent JVM repetitions through `run-benchmarks.ps1`. New runs default to `results/exploratory/<workload>/<campaignId>/`; unique IDs keep them separate from the original experiments.

| Parameter | Description |
| --- | --- |
| `-Workload` | Select CPU, IO, or MIXED. |
| `-TaskCounts` | Tasks per benchmark configuration; accepts multiple values, such as `4,16,32`. |
| `-WorkerCount` | Pool size for POOL; execution parallelism limit for COROUTINES. Ignored by SEQUENTIAL and THREADS. |
| `-Warmups` | Warm-up iterations per JVM, excluded from measurements. |
| `-Measurements` | Measured iterations per JVM. |
| `-Repetitions` | Independent JVM executions per model/task-count configuration. |

For IO/MIXED, start the separate HTTP server in **terminal 1**:

```powershell
.\start-server.ps1
```

Wait for the server-running message at `127.0.0.1:8080/work`; leave it running and stop it with **Ctrl+C**. In **terminal 2**:

```powershell
.\run-benchmarks.ps1 -Workload IO -TaskCounts 2 -WorkerCount 2 -Warmups 1 -Measurements 2 -Repetitions 1
.\run-benchmarks.ps1 -Workload MIXED -TaskCounts 1 -WorkerCount 2 -Warmups 1 -Measurements 2 -Repetitions 1
```

<details>
<summary>Advanced: manual server or single-configuration execution</summary>

```powershell
.\gradlew.bat writeMemoryClasspath --quiet
$benchmarkClasspath = (Get-Content build\memory-classpath.txt -Raw).Trim()
$benchmarkJava = (Get-Content build\java-executable.txt -Raw).Trim()
& $benchmarkJava --enable-native-access=ALL-UNNAMED -cp $benchmarkClasspath ServerMainKt
# Alternatively, without the server for CPU:
# & $benchmarkJava --enable-native-access=ALL-UNNAMED -cp $benchmarkClasspath MainKt CPU POOL 4 2 1 2
```

`MainKt` arguments: `<workload> <model> <tasks> <workers> [warmups] [measurements]`; optional defaults are 5 and 20. It prints results without creating CSVs.
</details>

## Workflow B — Reproduce the Scientific Analysis

The seven original `PPC-FINAL-V1` campaigns remain under `results/definitive/{cpu,io,mixed}/<campaignId>/`. Each contains `timings.csv` (iterations), `memory.csv` (JVMs), `campaign.json` (settings), and `COMPLETED.txt`. Records correspond through `runId`.

These commands reuse those datasets, without an HTTP server or new benchmark runs:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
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

Derived summaries/plots go to `analysis/output/`, including campaign `summary.csv` and `final_statistics/comparisons.csv`; the three paper figures go to `paper/figures/`. Original data is unchanged. Each **JVM mean** is an independent observation, not each internal iteration. See the paper for SD, 95% CIs, speedup, CPU efficiency, throughput, bootstrap, permutation tests, Holm adjustment, and Cliff's delta.

## Viewing Generated Results

From the repository root, open the generated results directly in Windows:

```powershell
explorer analysis\output
explorer paper\figures
start paper\main.pdf
```

The first command opens analysis summaries and plots; the second opens the paper figures. The third opens the included paper PDF in your default viewer.

## Optional: Repeat the Complete Protocol on New Hardware

**These commands collect new data** and are unnecessary for reanalysis. Keep the HTTP server running for IO/MIXED. Eight independent JVMs are used per model/configuration:

```powershell
.\run-benchmarks.ps1 -Workload CPU -TaskCounts 4,16,32 -WorkerCount 4 -Warmups 5 -Measurements 10 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
foreach ($workers in @(1,2,4,8)) {
    .\run-benchmarks.ps1 -Workload CPU -TaskCounts 32 -WorkerCount $workers -Warmups 5 -Measurements 10 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
}
.\run-benchmarks.ps1 -Workload IO -TaskCounts 10,50,100 -WorkerCount 4 -Warmups 3 -Measurements 5 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
.\run-benchmarks.ps1 -Workload MIXED -TaskCounts 2,4,8 -WorkerCount 4 -Warmups 3 -Measurements 5 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
```

Each configuration/repetition starts a fresh JVM; order is randomised within repetitions. New IDs preserve the original campaigns. Select replacement paths explicitly in worker-comparison arguments and review selectors in `final_statistics.py`/`prepare_paper_figures.py` before analysing new datasets. Preserve the exact protocol ID; timings will vary with hardware, JVM, OS, and runtime conditions.

## Safe Cleanup

Preview first; the other commands request confirmation (`-Confirm:$false` explicitly bypasses it):

```powershell
.\clean-results.ps1 -AllGenerated -WhatIf
.\clean-results.ps1 -Exploratory
.\clean-results.ps1 -Analysis
.\clean-results.ps1 -AllGenerated
```

Only **untracked** files are removed: recognised campaign files (`timings.csv`, `memory.csv`, `campaign.json`, `COMPLETED.txt`) under `results/exploratory/`, and CSV/PNG files under `analysis/output/`. Other files are preserved. Tracked outputs are preserved, even if locally modified; empty subdirectories may be removed. Git is required and reparse points are rejected. Missing directories are harmless. Definitive data and everything under `paper/` are never targets.

## Troubleshooting

`java -version` reports PATH's Java; Gradle itself uses `JAVA_HOME` when set, otherwise PATH. Gradle's **toolchain** selects JDK 26 independently and does not change either environment variable. Both launcher scripts use the Java 26 executable exported by `writeMemoryClasspath`, rather than PATH's Java. A missing/invalid bootstrap Java or failed download must be fixed before Gradle can prepare that runtime.

If PowerShell blocks scripts, review/trust them first, then run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`. This affects only the current PowerShell process, not the system-wide policy.

JNA calls Win32 for client-process memory measurement. `--enable-native-access=ALL-UNNAMED` authorises that access for classpath libraries. Gradle may still emit native-access warnings from its own JVM; warnings alone are not execution failures. Nonzero exits, failed downloads, or server bind errors need attention; do not suppress unrelated diagnostics.

## Rebuilding the Paper (Optional)

Read the included [paper/main.pdf](paper/main.pdf) without LaTeX. To rebuild it, install MiKTeX/TeX Live with the supplied ACM class's packages/fonts, regenerate figures above, then run:

```powershell
Push-Location paper
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
Pop-Location
```

## Submission and AI Usage

Include paper source/PDF, code, data, and reproduction material in the delivery commit; tag it **`submitted`** before the course deadline and share the repository through Moodle. Commit, push, tagging, and submission are manual author actions.

**Francisco Tavares** — Master's in Informatics Engineering, FCUL; [fc68018@alunos.ciencias.ulisboa.pt](mailto:fc68018@alunos.ciencias.ulisboa.pt).

ChatGPT and OpenAI Codex supported project design, implementation, analysis, debugging, and manuscript preparation. The author remains responsible for the experiments, verification, and conclusions.
