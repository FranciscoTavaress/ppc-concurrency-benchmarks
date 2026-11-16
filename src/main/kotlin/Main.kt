
import benchmark.*
import runners.*
import server.LocalHttpServer
import workloads.IoWorkload
import java.nio.file.Path


fun main() {
    val server = LocalHttpServer()
    server.start()

    try {
        repeat(5) { iteration ->
            val start = System.nanoTime()

            val completed = CoroutineRunner.executeIo(
                taskCount = 10,
                workerCount = 2
            )

            val elapsedMs =
                (System.nanoTime() - start) / 1_000_000.0

            println(
                "Run ${iteration + 1}: " +
                        "$completed requests in $elapsedMs ms"
            )
        }
    } finally {
        server.stop()
    }
}

/*
fun main() {
    val configurations = listOf(1, 2, 4, 8, 16)

    val start = 0
    val end = 1_000_001 // Exclusive: include 1,000,000 in the input.
    val expectedResult = 78_498

    for (parallelism in configurations) {
        val config = BenchmarkConfig(
            taskCount = parallelism,
            workerCount = parallelism,
            warmupIterations = 5,
            measurementIterations = 20
        )

        val tasks = listOf(
            BenchmarkTask(ModelType.SEQUENTIAL) {
                SequentialRunner.execute(
                    start = start,
                    end = end,
                    taskCount = config.taskCount
                )
            },

            BenchmarkTask(ModelType.THREADS) {
                ThreadRunner.execute(
                    start = start,
                    end = end,
                    taskCount = config.taskCount
                )
            },

            BenchmarkTask(ModelType.POOL) {
                PoolRunner.execute(
                    start = start,
                    end = end,
                    taskCount = config.taskCount,
                    workerCount = config.workerCount
                )
            },

            BenchmarkTask(ModelType.COROUTINES) {
                CoroutineRunner.execute(
                    start = start,
                    end = end,
                    taskCount = config.taskCount,
                    workerCount = config.workerCount
                )
            }
        )

        val results = BenchmarkRunner.run(
            workload = WorkloadType.CPU,
            config = config,
            expectedResult = expectedResult,
            tasks = tasks
        )

        println("=== CPU BENCHMARK ===")
        println("Tasks: ${config.taskCount}")
        println("Workers: ${config.workerCount}")
        println("Warm-up: ${config.warmupIterations}")
        println("Measurements: ${config.measurementIterations}")
        println()

        for (result in results) {
            println(
                "${result.model}: " +
                        "mean = %.3f ms, median = %.3f ms, result = %d".format(
                            result.meanMs,
                            result.medianMs,
                            result.workloadResult
                        )
            )
        }

        val filePath = Path.of(
            "results",
            "cpu-tasks${config.taskCount}-workers${config.workerCount}.csv"
        )

        BenchmarkCsvWriter.write(results, filePath)
    }
}
 */

