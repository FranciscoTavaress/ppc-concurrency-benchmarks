
package benchmark

import kotlin.random.Random

object BenchmarkRunner {

    fun <T> run(
        workload: WorkloadType,
        config: BenchmarkConfig,
        expectedResult: T,
        tasks: List<BenchmarkTask<T>>
    ): List<BenchmarkResult<T>> {

        require(tasks.isNotEmpty())
        require(tasks.map { it.model }.distinct().size == tasks.size) {
            "Each model must appear only once"
        }

        val times = tasks.associate { task ->
            task.model to mutableListOf<Double>()
        }

        val random = Random(42)

        // Warm-up
        repeat(config.warmupIterations) {
            for (task in tasks.shuffled(random)) {
                val result = task.execute()

                check(result == expectedResult) {
                    "Incorrect warm-up result for ${task.model}"
                }
            }
        }

        // Measurements
        repeat(config.measurementIterations) {
            for (task in tasks.shuffled(random)) {

                val startTime = System.nanoTime()

                val result = task.execute()

                val elapsedMs =
                    (System.nanoTime() - startTime) / 1_000_000.0

                check(result == expectedResult) {
                    "Incorrect result for ${task.model}"
                }

                times.getValue(task.model).add(elapsedMs)
            }
        }

        return tasks.map { task ->
            BenchmarkResult(
                model = task.model,
                workload = workload,
                config = config,
                timesMs = times.getValue(task.model).toList(),
                workloadResult = expectedResult
            )
        }
    }
}
