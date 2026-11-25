# PPC final review — 25 November 2026

## A. Changes made

- `paper/main.tex`: made the conclusion's RQ1/RQ2/RQ3 mapping explicit, explained the finite replication budget without claiming statistical power, stated why exact permutation enumeration is appropriate, added the observed throughput trend, and disclosed missing historical code/environment snapshots. Removed completed skeleton comments. Author identification, AI declaration, ACM class options, margins, fonts, and spacing were preserved.
- `paper/references.bib`: removed the obsolete comment about Amdahl pagination; added the explicitly dated 2026 Kotlin guide year and refreshed access dates for the two cited Kotlin documentation pages. No invented publication dates or publisher addresses were added.
- `README.md`: documented the delivery commit/tag checklist and aligned its AI disclosure with the paper. Existing build, analysis, figure, HTTP-server, and campaign commands were inspected.
- `analysis/plots.py`: added the missing one-worker tick to the three strong-scaling analysis plots. Their three PNGs under `analysis/output/worker_comparison/definitive/` were regenerated; numerical data and statistical calculations were not changed.
- `paper/main.pdf`: rebuilt from the final sources. The paper's three vector figures were regenerated into a separate validation directory and their PDF drawing streams matched the existing figures exactly, so the submitted vector figures did not need replacement.

## B. Scientific validation

All seven definitive manifests identify `PPC-FINAL-V1`: 416 distinct client JVM runs and 3,200 internal timing observations. No cross-campaign run-ID duplication was found. Each model/configuration has eight JVM runs. CPU uses five warm-ups and ten timings per JVM; I/O and Mixed use three and five.

The CSV integrity checks validated run-ID equality, metadata correspondence, complete unique iteration indices, positive finite timings, memory consistency, and the manifest grids. Independently computed per-JVM arithmetic means and sample statistics matched every column of all seven summaries, including Student-t mean-time intervals, peak-working-set means/SDs, matching Sequential speedups, and I/O mean per-JVM throughput. Strong-scaling efficiency uses speedup/workers only for Pool and Coroutines.

Bootstrap intervals were recreated using 50,000 independent within-model resamples with seed 42. All 12,870 independent label allocations were separately enumerated without calling SciPy's permutation-test function, and Holm was independently recomputed. Cliff's delta was checked by counting all 64 cross-model pairs.

| Contrast (Coroutines minus comparator) | Difference (%) | 95% bootstrap CI (%) | Raw p | Holm p | Cliff's delta |
| --- | ---: | --- | ---: | ---: | ---: |
| CPU vs Pool, 32 tasks / 4 workers | -0.400937 | [-1.194481, 0.601055] | 0.478943279 | 0.478943279 | -0.50000 |
| I/O vs Threads, 100 tasks / 4 workers | 1.996423 | [-0.856775, 5.098623] | 0.236674437 | 0.473348873 | 0.21875 |
| Mixed vs Pool, 8 tasks / 4 workers | -24.030399 | [-25.043959, -23.062245] | 0.000155400 | 0.000466200 | -1.00000 |

Only the selected Mixed contrast rejects at family-wise 0.05. Non-significance is not equivalence; intervals are per-contrast, not simultaneous. Permutation inference requires exchangeable labels. The independent unit is a JVM mean, not an internal timing iteration. No isolated causal effect of suspension or universal model superiority is claimed.

The CPU partition formula covers the fixed half-open range without overlaps or omissions. Threads creates one platform thread per task; Pool bounds blocking workers; Coroutines bounds simultaneous dispatcher execution while allowing suspended HTTP operations. Mixed shares one deterministic DNA string per JVM but allocates a frequency map per task and repeats the complete DNA workload. Pool/thread setup is inside the measured invocation. Historical client peak working set includes startup/warm-up and excludes the separate server process.

## C. Technical validation

- Python 3.12.6: all 29 available Python tests passed after changes.
- OpenJDK 26.0.1: `gradlew.bat test --no-daemon` passed, with two Kotlin tests, zero failures/errors. The Kotlin sources were not changed in this review.
- Installed Python dependency versions match `requirements.txt` exactly. Gradle 9.6.0, Kotlin 2.4.20, coroutines 1.11.0, and JNA 5.17.0 match the source configuration. The current machine reports i5-12600KF, 10 physical cores / 16 logical processors, 32 GiB installed RAM, Windows 11 Pro.
- All three paper figures regenerated successfully from the original CSVs without rewriting summaries or comparison CSVs. Existing vector drawing content matched.
- LaTeX → BibTeX → LaTeX → LaTeX succeeded. The final five-page PDF was rendered and visually inspected page by page. All figures, the statistical table, author information, AI disclosure, and seven citations resolve; no overfull boxes or missing elements were reported.
- Remaining warnings concern optional publisher addresses, undated `limitedParallelism` documentation, and the template's final-column balancing. No fabricated metadata or formatting overrides were introduced to suppress them.
- Hash checks confirmed that all original CSVs, manifests, statistical outputs, workload/runner sources, and official `acmart.cls` remained unchanged.

## D. Requirements and bibliography

The original local course brief is `C:\Users\franc\Downloads\statement.pdf` (PPC, 2026/2027); the submitted proposal is `PPC_ProjectProposal_FranciscoTavares_fc68018.pdf` in Downloads. Both were inspected. The report retains the proposed topic and documents its final, refined experimental scope rather than claiming to reproduce another study's implementation.

The brief's required sections, explicit RQs, experimental setup, statistical test and rationale, effect size/p-values, limitations, future work, AI disclosure, and minimum six sources are present. The final PDF has five pages total, with references beginning on page five: within five content pages plus up to two reference pages. The supplied ACM class was not changed.

Sources checked against publisher/author material and registered DOI metadata:

- Elizarov et al., 2021, Onward!, pp. 68–84, DOI `10.1145/3486607.3486751`: [official conference page](https://2021.splashcon.org/details/splash-2021-Onward-papers/6/Kotlin-Coroutines-Design-and-Implementation).
- Grabowiec, Wiktor, Smołka, 2024, JCSI 33, pp. 306–312, DOI `10.35784/jcsi.6353`: [publisher article and original PDF](https://ph.pollub.pl/index.php/jcsi/article/view/6353). Its actual I/O scenarios, dispatchers, virtual-thread scope, and reported rankings agree with Related Work.
- Georges, Buytaert, Eeckhout, 2007, OOPSLA, pp. 57–76, DOI `10.1145/1297027.1297033`: [author-hosted paper](https://dri.es/files/oopsla07-georges.pdf).
- Goetz et al., 2006, Addison-Wesley, ISBN `9780321349606`: [publisher sample and copyright/author pages](https://ptgmedia.pearsoncmg.com/images/9780321349606/samplepages/9780321349606.pdf).
- Amdahl, 1967, AFIPS, pp. 483–485, DOI `10.1145/1465482.1465560`: [original paper scan](https://www.cs.cmu.edu/~18742/papers/Amdahl1967.pdf). Crossref records only the first page; the scan and publisher search record support the full range.
- [Official Kotlin coroutines guide](https://kotlinlang.org/docs/coroutines-guide.html), explicitly dated 10 August 2026.
- [Official limitedParallelism documentation](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/-main-coroutine-dispatcher/limited-parallelism.html), including its distinction between parallel execution and concurrent suspended coroutines.

Some ACM article pages returned HTTP 403. Metadata were cross-checked through Crossref DOI records and author/conference/original-paper sources rather than guessed. No unresolved bibliographic discrepancy remains among the cited sources; the undated API documentation remains marked n.d.

## E. Remaining limitations and submission actions

1. Historical campaign manifests do not contain code hashes or complete environment logs. The original JDK version is author-confirmed and consistent with the configured/installed JDK, not independently recoverable from the CSVs. This limitation is now explicit in the article; it cannot be repaired retrospectively without inventing evidence.
2. The working tree already contained extensive local modifications and untracked `paper/`, `analysis/`, `results/`, scripts, and supporting sources. They were preserved. HEAD remains `db94033`; no `submitted` tag exists locally. A fresh clone of the current commit therefore does not yet include the final deliverables. The author must review/commit the intended material, create the required tag, and share the delivery repository via Moodle before the course deadline.
3. No commit, push, submission tag, Moodle action, new benchmark campaign, or historical-data rewrite was performed by this review. The presentation/defence requirements are future author actions, not something this repository audit can certify.

## F. Deliverables and reproduction

- Final paper: `paper/main.pdf`; sources: `paper/main.tex`, `paper/references.bib`, `paper/acmart.cls`, `paper/figures/`.
- Original inputs: `results/definitive/{cpu,io,mixed}/<campaign-id>/`.
- Analysis: `analysis/analyze.py`, `compare_workers.py`, `final_statistics.py`; paper figures: `analysis/prepare_paper_figures.py`.
- Kotlin source: `src/`; runner: `run-benchmarks.ps1`; dependencies: Gradle wrapper/build files and `requirements.txt`.
- Exact existing-data analysis, figure, LaTeX, server, and seven campaign reproduction commands are in `README.md`, with existing-data analysis distinguished from new measurements.

## G. Readiness verdict

The local scientific and technical deliverables passed the checks above, with the stated historical-provenance limitations. The remaining concrete obstacle to repository submission is the author-authorised delivery commit/tag/publication workflow. No additional benchmark campaign is required to correct the verified numerical results.
