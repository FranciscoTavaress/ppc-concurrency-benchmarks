# Kotlin Coroutines vs JVM Threads

An empirical study for the Parallel and Concurrent Programming (PPC) course at the Faculty of Sciences, University of Lisbon (FCUL). The project compares JVM execution strategies across CPU, I/O, and mixed workloads and studies the effect of task granularity.

## Workloads

| ID | Work per benchmark iteration |
| --- | --- |
| `CPU` | Count primes in `[0, 1_000_001)`, split into `taskCount` chunks. The expected result is 78,498 primes; varying the number of chunks keeps the total work fixed. |
| `IO` | Send one HTTP GET per task to a local server that waits approximately 100 ms per request. |
| `MIXED` | Each task counts 6-mers across the same deterministic 4-million-base DNA sequence, then sends one HTTP GET. More tasks mean more total work. |

## Execution models

| ID | Execution strategy |
| --- | --- |
| `SEQUENTIAL` | Run all tasks on the calling thread. |
| `THREADS` | Create one JVM platform thread per task and wait for all threads. |
| `POOL` | Execute tasks on a fixed-size `ExecutorService`. |
| `COROUTINES` | Launch coroutines on `Dispatchers.Default.limitedParallelism(workerCount)` and await their results. |

`workerCount` sets the pool size or dispatcher limit; Sequential and Threads ignore it. The pool uses blocking HTTP calls, while coroutines suspend on `sendAsync().await()`. The dispatcher limit caps simultaneous execution, not the number of HTTP requests in flight. Equal `workerCount` values therefore do not guarantee equal I/O concurrency. Measured times include per-iteration setup such as thread or pool creation where applicable.

## Running on Windows

Use JDK 26. The campaign script uses java from PATH and has been tested with Windows PowerShell 5.1. PowerShell 7 is recommended for more robust handling of native command errors. The client measures process memory using JNA and the Windows API.

For `IO` and `MIXED`, run **`ServerMainKt`** as a separate JVM (for example, in an IntelliJ Run configuration), with no arguments. Leave it running during the benchmark. It serves `http://127.0.0.1:8080/work`. The campaign script checks the server but does not start or stop it. `CPU` does not require the server.

Run **`MainKt`** for a single workload and model. Set the program arguments in the IntelliJ Run configuration using this order:

```text
<workload> <model> <tasks> <workers> [warmups] [measurements]
```

The four arguments in angle brackets are required. Use the IDs above, positive task and worker counts, a non-negative warm-up count (default **5**) and a positive measurement count (default **20**). For example, `CPU POOL 16 4` runs 16 CPU chunks with a four-worker pool. `MainKt` prints results to the console; the campaign script writes the CSVs.

## Running a campaign

From the repository root:

```powershell
.\run-benchmarks.ps1 -Workload CPU -TaskCounts 4,8,16 -WorkerCount 4 -Warmups 5 -Measurements 20 -Repetitions 3
```

All script parameters are optional. Defaults: `IO`, task counts `10,50,100`, 4 workers, 5 warm-ups, 20 measured iterations, and 3 repetitions. Each repetition runs all four models for each task count in a random order. **Each configuration in each repetition runs in a fresh JVM.** Its warm-ups and measured iterations share that JVM.

Run the regression tests with `.\gradlew.bat test` in PowerShell.

## Results

Each campaign creates a folder under `results/<kind>/<workload>/<campaignId>/` (`exploratory` by default):

- `timings.csv`: one row per measured iteration, with configuration, repetition, iteration index, and elapsed time (`timeMs`).
- `memory.csv`: one row per client JVM, with its initial working set, historical peak working set through the end of measurement, and their difference, in bytes. The peak can include startup and warm-up; it does not include the separate server process.
- `campaign.json`: the expected configuration grid, campaign kind and protocol ID for new runs. Existing exploratory CSVs remain supported.
- `COMPLETED.txt`: written only after all configurations finish successfully. A directory without this marker may contain partial results.

Join the CSVs using `runId`. It identifies one JVM run: its timing rows are repeated measurements within that JVM, not independent runs.

## Analyzing results

The following commands regenerate derived outputs from existing data; they do not run benchmarks. From the repository root, create a Python environment and install the analysis dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Then run the analysis or tests with that environment:

```powershell
.\.venv\Scripts\python.exe analysis/analyze.py --kind definitive
.\.venv\Scripts\python.exe analysis/compare_workers.py --kind definitive --workers-1 results/definitive/cpu/20261118-122810-63973459 --workers-2 results/definitive/cpu/20261118-122854-d76bd846 --workers-4 results/definitive/cpu/20261118-122929-965e86da --workers-8 results/definitive/cpu/20261118-122958-4c352584
.\.venv\Scripts\python.exe analysis/final_statistics.py --no-plot
.\.venv\Scripts\python.exe -m unittest discover -s analysis -p "test_*.py"
```

For exploratory data, use `analysis/analyze.py --kind exploratory`. Analysis commands rewrite derived summaries and/or graphs under `analysis/output/`; original CSVs and manifests under `results/` are read-only inputs. `final_statistics.py --no-plot` updates its derived CSV while preserving its existing plot.

For final runs, pass `-CampaignKind definitive -ProtocolId PPC-FINAL-V1` to `run-benchmarks.ps1`. Give the same protocol ID only to campaigns using the same code and runtime, hardware, CPU-affinity policy and experimental settings apart from the variable under study. Keep a record of those settings; the ID is a human-supplied label, not an automatic check of the environment.

For worker comparison, supply the four completed CPU campaign directories for 1, 2, 4 and 8 workers explicitly. They must have the same task count, warm-ups, measured iterations, repetition grid and protocol ID (required for definitive runs). Use `--kind exploratory` for exploratory campaigns; do not treat legacy datasets without provenance as definitive.

The analysis gives each JVM one observation, uses the matching Sequential mean for speedup, and labels error whiskers as sample standard deviation across JVMs. Small samples are shown as individual JVMs rather than boxes. Output graphs are grouped by campaign kind.

### Final statistical comparisons

Run `.\.venv\Scripts\python.exe analysis/final_statistics.py` from the repository root. It uses only the three campaign IDs declared in the script and requires protocol `PPC-FINAL-V1`. The output is `analysis/output/final_statistics/comparisons.csv` and `comparisons.png`.

Model B is Coroutines. The signed contrast is `meanBMs - meanAMs`; the percentage is `100 * (meanBMs - meanAMs) / meanAMs`. Negative values favour Coroutines. Each JVM contributes its mean time once. The 95% intervals are percentile bootstrap intervals for the contrasts, calculated using 50,000 independent resamples within each model with seed 42. Repetition numbers are not used to pair JVMs. Intervals are per contrast, not simultaneous intervals. The optional interpretation aid, Cliff's delta, is `P(B > A) - P(B < A)` over cross-model pairs of JVM means, so negative values also favour Coroutines.

The CSV also reports an exact independent two-sided permutation test of the difference in JVM means (`pValue`), enumerating all 12,870 label assignments for eight JVMs per model. Following SciPy's convention, the p-value is twice the smaller inclusive tail, capped at one; exhaustive enumeration needs no random seed. The null assumes exchangeable model labels (identical distributions), not just equal means under arbitrary unequal variances. Fresh JVMs are the independent observations; measurements within a JVM must not be treated as independent samples. Separate JVMs and randomised execution order do not by themselves exclude temporal drift or interference.

`pValueHolm` adjusts the three explicitly selected comparisons together using Holm's step-down procedure (family-wise level 0.05 for interpretation). Bootstrap intervals remain unadjusted, per-contrast intervals, and Cliff's delta remains descriptive. A non-significant result does not establish equivalence. These selected contrasts do not justify inference over all configurations or workloads. Run `.\.venv\Scripts\python.exe analysis/final_statistics.py --no-plot` to update the CSV while preserving the existing figure.

## Rebuilding the paper from existing data

Using the Python environment above, regenerate the three vector figures directly from the original definitive CSVs:

```powershell
.\.venv\Scripts\python.exe analysis/prepare_paper_figures.py
```

The generator selects six explicit `PPC-FINAL-V1` campaigns (four CPU scaling campaigns, I/O, and Mixed), validates their manifests and CSVs, and reuses the existing statistical functions with one mean per JVM. It writes only `paper/figures/cpu-speedup.pdf`, `io-time.pdf`, and `mixed-time.pdf`, as referenced by `paper/main.tex`. It does not require `summary.csv` or temporary external files. The original dimensions, legends, units, I/O logarithmic scale, and time whiskers (±1 sample SD across JVMs) are preserved. Optional `--output-dir <folder>` generates a comparison copy elsewhere. Data paths are resolved from the script location, independently of the current directory.

Install a LaTeX distribution such as MiKTeX or TeX Live, including the packages and fonts required by the supplied `acmart.cls` and the `ACM-Reference-Format` BibTeX style. With `pdflatex` and `bibtex` available on PATH, run from the repository root:

```powershell
Push-Location paper
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
Pop-Location
```

The output is `paper/main.pdf`. Keep `main.tex`, `references.bib`, the official class, and the three figures together. Run the full sequence after changing citations or bibliography; a LaTeX-only build without `main.bbl` leaves citations unresolved. Existing bibliography warnings about missing publisher addresses or undated technical documentation are distinct from undefined citations.

## Re-running the paper experiments (new measurements)

These commands execute new benchmarks and create new campaign directories; they are not required to analyse the supplied data or build the paper. Use Windows and the paper's OpenJDK 26.0.1 runtime; verify `java -version` because the script launches `java` from PATH, independently of the Gradle toolchain. The recorded hardware and runtime are described in the paper; different environments need not reproduce its numerical timings.

For I/O and Mixed, first start the local HTTP server in a separate terminal, from the repository root, and leave it running:

```powershell
.\gradlew.bat writeMemoryClasspath --quiet
$benchmarkClasspath = (Get-Content build\memory-classpath.txt -Raw).Trim()
java --enable-native-access=ALL-UNNAMED -cp $benchmarkClasspath ServerMainKt
```

In another terminal at the repository root, reproduce the seven campaign configurations:

```powershell
.\run-benchmarks.ps1 -Workload CPU -TaskCounts 4,16,32 -WorkerCount 4 -Warmups 5 -Measurements 10 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
foreach ($workers in @(1,2,4,8)) {
    .\run-benchmarks.ps1 -Workload CPU -TaskCounts 32 -WorkerCount $workers -Warmups 5 -Measurements 10 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
}
.\run-benchmarks.ps1 -Workload IO -TaskCounts 10,50,100 -WorkerCount 4 -Warmups 3 -Measurements 5 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
.\run-benchmarks.ps1 -Workload MIXED -TaskCounts 2,4,8 -WorkerCount 4 -Warmups 3 -Measurements 5 -Repetitions 8 -CampaignKind definitive -ProtocolId PPC-FINAL-V1
```

The protocol ID is case-sensitive in the final analysis: use exactly `PPC-FINAL-V1`. New campaign IDs are intentionally not selected automatically by the final-statistics or paper-figure scripts. Analysing a new dataset requires explicitly reviewing and updating their campaign selection. Stop the server with Ctrl+C when finished. Kotlin regression tests remain available with `.\gradlew.bat test`.

## Submission checklist

The course brief requires the Git repository to contain the paper sources and PDF, benchmark code, data, and reproduction scripts. Before submitting, review `git status`: local files that are untracked or uncommitted are not part of a delivery commit. Review and commit the intended files, then mark the delivery commit with the exact tag `submitted` before the course deadline and share the repository through Moodle. Creating/pushing that commit and tag are explicit author actions; analysis and build commands do not perform them.

## Author

**Francisco Tavares** · Master's in Computer Science and Engineering, FCUL

*ChatGPT and OpenAI Codex supported project design, implementation, analysis, debugging, and manuscript preparation. The author remains responsible for the experiments, verification, and conclusions.*
