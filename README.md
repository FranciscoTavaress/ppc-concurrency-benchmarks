# Kotlin Coroutines vs JVM Threads Across CPU, I/O and Mixed Workloads

An experimental project for Programação Paralela e Concorrente (PPC), FCUL, comparing execution time, CPU scaling, throughput, and process memory across four execution models. The [research paper](paper/main.pdf) describes the methods, definitive results, and limitations.

## Prerequisites

- **Windows 11** (tested), PowerShell 5.1 or 7, and Git. Memory measurement uses JNA/Win32; Linux/macOS support is not provided.
- **JDK 26** selected by both `JAVA_HOME` and `PATH`; the experiments used OpenJDK 26.0.1.
- Internet access for initial dependencies. The Gradle Wrapper requires no separate Gradle installation or IDE.
- Optional: **Python 3.12** for analysis; **MiKTeX or TeX Live**, including ACM packages/fonts, for LaTeX.

## Quick Start (Windows)

```powershell
git clone https://github.com/FranciscoTavaress/ppc-concurrency-benchmarks.git
Set-Location ppc-concurrency-benchmarks
java -version
.\gradlew.bat build
.\gradlew.bat test
.\run-benchmarks.ps1 -Workload CPU -TaskCounts 4 -WorkerCount 2 -Warmups 1 -Measurements 2 -Repetitions 1
```

Check that `java -version` reports JDK 26. This functional check runs all four models in separate JVMs and saves results under `results/exploratory/cpu/<campaignId>/`. It needs no HTTP server and is too small for performance conclusions.

**All following commands run from the repository root.**

## Workloads and Models

| Workload | Work per iteration |
| --- | --- |
| `CPU` | Count 78,498 primes in `[0, 1_000_001)`, partitioned into tasks; total work stays fixed. |
| `IO` | One HTTP GET per task to `http://127.0.0.1:8080/work`, with approximately 100 ms of simulated server wait. |
| `MIXED` | Each task counts 6-mers over a shared, read-only, four-million-base DNA sequence using its own map, then performs one HTTP GET. |

More tasks increase total work for IO/MIXED, but only change granularity for CPU.

| Model | Strategy |
| --- | --- |
| `SEQUENTIAL` | Execute tasks sequentially on the calling thread. |
| `THREADS` | Create one platform thread per task and join all threads. |
| `POOL` | Fixed pool of `workerCount` workers; HTTP requests block workers. |
| `COROUTINES` | `Dispatchers.Default.limitedParallelism(workerCount)` with asynchronous HTTP via `sendAsync().await()`. |

Sequential and Threads ignore `workerCount`. Coroutine suspension frees execution capacity; `limitedParallelism` does not bound pending HTTP requests. Equal worker settings therefore do not imply equal concurrency. Timings include runner setup, execution, and aggregation, including a new pool per invocation.

## Running IO and MIXED

Start the HTTP server in **terminal 1** and leave it running:

```powershell
.\gradlew.bat writeMemoryClasspath --quiet
$benchmarkClasspath = (Get-Content build\memory-classpath.txt -Raw).Trim()
java --enable-native-access=ALL-UNNAMED -cp $benchmarkClasspath ServerMainKt
```

The server runs in a separate JVM at `127.0.0.1:8080/work`; stop it with **Ctrl+C**. In **terminal 2**, run:

```powershell
.\run-benchmarks.ps1 -Workload IO -TaskCounts 2 -WorkerCount 2 -Warmups 1 -Measurements 2 -Repetitions 1
.\run-benchmarks.ps1 -Workload MIXED -TaskCounts 1 -WorkerCount 2 -Warmups 1 -Measurements 2 -Repetitions 1
```

For a single configuration, prepare the classpath as above and run `java --enable-native-access=ALL-UNNAMED -cp $benchmarkClasspath MainKt CPU POOL 4 2 1 2`. Arguments are `<workload> <model> <tasks> <workers> [warmups] [measurements]`; optional defaults are 5 and 20. `MainKt` prints results without creating CSVs.

## Results and Analysis

- Original data: `results/definitive/{cpu,io,mixed}/<campaignId>/`; functional/pilot runs: `results/exploratory/`.
- Each campaign contains `timings.csv` (measured iterations), `memory.csv` (one client JVM per row), `campaign.json` (settings), and `COMPLETED.txt` on success. Records correspond through `runId`.
- Derived summaries and plots: `analysis/output/`; paper and sources: [paper/](paper/), including [main.pdf](paper/main.pdf).

The commands below **reuse existing data** without starting benchmarks or the HTTP server. They regenerate derived outputs, leaving original CSVs and manifests unchanged.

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

Outputs include campaign `summary.csv` files, worker comparisons, `analysis/output/final_statistics/comparisons.csv`, and the three PDF figures in `paper/figures/`.

Each **JVM mean** is an independent observation; internal iterations are not independent samples. Analysis reports between-JVM SD, 95% CIs, matching-Sequential speedup, CPU Pool/Coroutines efficiency, and I/O throughput. Selected contrasts use 50,000 bootstrap resamples, exact permutation tests, Holm adjustment, and descriptive Cliff's delta. See the paper for definitions and assumptions. Process working set is not Java heap or per-thread memory; results depend on hardware, OS, JVM, and concurrency policy.

## Repeating the Full Experimental Protocol

**These commands collect new data** and are unnecessary for a functional check or reanalysis. Keep the HTTP server running for IO/MIXED. The seven `PPC-FINAL-V1` campaigns use eight independent JVMs per model/configuration:

```powershell
.\run-benchmarks.ps1 -Workload CPU -TaskCounts 4,16,32 -WorkerCount 4 -Warmups 5 -Measurements 10 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
foreach ($workers in @(1,2,4,8)) {
    .\run-benchmarks.ps1 -Workload CPU -TaskCounts 32 -WorkerCount $workers -Warmups 5 -Measurements 10 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
}
.\run-benchmarks.ps1 -Workload IO -TaskCounts 10,50,100 -WorkerCount 4 -Warmups 3 -Measurements 5 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
.\run-benchmarks.ps1 -Workload MIXED -TaskCounts 2,4,8 -WorkerCount 4 -Warmups 3 -Measurements 5 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
```

Each task-count/model combination runs in a fresh JVM, with warm-ups followed by measurements; order is randomised within each repetition. Worker campaigns run separately. New campaigns receive new IDs: explicitly select their paths in `compare_workers.py` arguments and review the campaign selectors in `final_statistics.py` and `prepare_paper_figures.py` before analysing replacement data. Preserve the exact protocol ID and verify compatible conditions.

## Rebuilding the Paper

After regenerating figures above, compile LaTeX and BibTeX:

```powershell
Push-Location paper
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
Pop-Location
```

The output is `paper/main.pdf`. Keep `main.tex`, `references.bib`, `acmart.cls`, and the figures together; the full sequence resolves citations.

## Submission and AI Usage

Include the paper source/PDF, code, data, and reproduction material in the delivery commit; tag it **`submitted`** before the course deadline and share the repository through Moodle. Commit, push, tagging, and submission are manual author actions.

**Francisco Tavares** — Master's in Informatics Engineering, FCUL; [fc68018@alunos.ciencias.ulisboa.pt](mailto:fc68018@alunos.ciencias.ulisboa.pt).

ChatGPT and OpenAI Codex supported project design, implementation, analysis, debugging, and manuscript preparation. The author remains responsible for the experiments, verification, and conclusions.
