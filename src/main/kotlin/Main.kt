
import benchmark.*
import runners.*

fun main() {

    val config = BenchmarkConfig(
        taskCount = 4,
        workerCount = 4,
        warmupIterations = 5,
        measurementIterations = 20
    )

    val start = 0
    val end = 1_000_000
    val expectedResult = 78_498

    // Sequential
    val sequential = BenchmarkRunner.run(
        model = ModelType.SEQUENTIAL,
        workload = WorkloadType.CPU,
        config = config
    ) {
        SequentialRunner.execute(
            start = start,
            end = end,
            taskCount = config.taskCount
        )
    }

    // Java Threads
    val threads = BenchmarkRunner.run(
        model = ModelType.THREADS,
        workload = WorkloadType.CPU,
        config = config
    ) {
        ThreadRunner.execute(
            start = start,
            end = end,
            taskCount = config.taskCount
        )
    }

    // ExecutorService Thread Pool
    val pool = BenchmarkRunner.run(
        model = ModelType.POOL,
        workload = WorkloadType.CPU,
        config = config
    ) {
        PoolRunner.execute(
            start = start,
            end = end,
            taskCount = config.taskCount,
            workerCount = config.workerCount
        )
    }

    // Kotlin Coroutines
    val coroutines = BenchmarkRunner.run(
        model = ModelType.COROUTINES,
        workload = WorkloadType.CPU,
        config = config
    ) {
        CoroutineRunner.execute(
            start = start,
            end = end,
            taskCount = config.taskCount,
            workerCount = config.workerCount
        )
    }

    val results = listOf(
        sequential,
        threads,
        pool,
        coroutines
    )

    println("=== CPU BENCHMARK ===")
    println("Tasks: ${config.taskCount}")
    println("Workers: ${config.workerCount}")
    println("Warm-up: ${config.warmupIterations}")
    println("Measurements: ${config.measurementIterations}")
    println()

    for (result in results) {
        check(result.workloadResult == expectedResult) {
            "Incorrect result for ${result.model}"
        }

        println(
            "${result.model}: " +
                    "mean = %.3f ms, median = %.3f ms, result = %d".format(
                        result.meanMs,
                        result.medianMs,
                        result.workloadResult
                    )
        )
    }
}
