
import benchmark.*
import memory.MemoryMonitor
import runners.*
import workloads.MixedWorkload

fun main(args: Array<String>) {
    require(args.size in 4..6) {
        "Usage: <workload> <model> <tasks> <workers> [warmups] [measurements]"
    }

    // Command-line arguments
    val workload = WorkloadType.valueOf(args[0].uppercase())
    val model = ModelType.valueOf(args[1].uppercase())
    val taskCount = args[2].toInt()
    val workerCount = args[3].toInt()
    val warmupIterations = args.getOrNull(4)?.toInt() ?: 5
    val measurementIterations = args.getOrNull(5)?.toInt() ?: 20

    require(taskCount > 0)
    require(workerCount > 0)
    require(warmupIterations >= 0)
    require(measurementIterations > 0)

    // overflow protection
    if (workload == WorkloadType.MIXED) {
        require(taskCount <= 536) {
            "MIXED supports at most 536 tasks with Int results"
        }
    }

    // Benchmark configuration
    val config = BenchmarkConfig(
        taskCount = taskCount,
        workerCount = workerCount,
        warmupIterations = warmupIterations,
        measurementIterations = measurementIterations
    )

    // CPU workload configuration
    val start = 0
    val end = 1_000_001

    // Mixed workload configuration
    val k = 6
    val sequence = if (workload == WorkloadType.MIXED) {
        MixedWorkload.generateDnaSequence(4_000_000)
    } else {
        null
    }

    // Create the selected benchmark task
    val task = BenchmarkTask(model) {
        when (workload) {
            WorkloadType.CPU -> when (model) {
                ModelType.SEQUENTIAL ->
                    SequentialRunner.executeCpu(start, end, taskCount)

                ModelType.THREADS ->
                    ThreadRunner.executeCpu(start, end, taskCount)

                ModelType.POOL ->
                    PoolRunner.executeCpu(
                        start, end, taskCount, workerCount
                    )

                ModelType.COROUTINES ->
                    CoroutineRunner.executeCpu(
                        start, end, taskCount, workerCount
                    )
            }

            WorkloadType.IO -> when (model) {
                ModelType.SEQUENTIAL ->
                    SequentialRunner.executeIo(taskCount)

                ModelType.THREADS ->
                    ThreadRunner.executeIo(taskCount)

                ModelType.POOL ->
                    PoolRunner.executeIo(taskCount, workerCount)

                ModelType.COROUTINES ->
                    CoroutineRunner.executeIo(taskCount, workerCount)
            }

            WorkloadType.MIXED -> {
                val dna = requireNotNull(sequence)

                when (model) {
                    ModelType.SEQUENTIAL ->
                        SequentialRunner.executeMixed(dna, k, taskCount)

                    ModelType.THREADS ->
                        ThreadRunner.executeMixed(dna, k, taskCount)

                    ModelType.POOL ->
                        PoolRunner.executeMixed(
                            dna, k, taskCount, workerCount
                        )

                    ModelType.COROUTINES ->
                        CoroutineRunner.executeMixed(
                            dna, k, taskCount, workerCount
                        )
                }
            }
        }
    }

    // Expected result for validation
    val expectedResult = when (workload) {
        WorkloadType.CPU -> 78_498

        WorkloadType.IO -> taskCount

        WorkloadType.MIXED ->
            (requireNotNull(sequence).length - k + 1) * taskCount
    }

    // Working Set before the benchmark
    val initialBytes = MemoryMonitor.workingSetBytes()

    // Execute warm-ups and timed measurements
    val results = BenchmarkRunner.run(
        workload = workload,
        config = config,
        expectedResult = expectedResult,
        tasks = listOf(task)
    )

    val benchmarkResult = results.single()

    // Historical peak Working Set of this JVM
    val peakBytes = MemoryMonitor.peakWorkingSetBytes()

    // Human-readable results
    println("\n=== BENCHMARK RESULTS ===")
    println("Workload: $workload")
    println("Model: $model")
    println("Tasks: $taskCount")
    println("Workers: $workerCount")
    println("Warm-up iterations: $warmupIterations")
    println("Measurement iterations: $measurementIterations")
    println("Result: ${benchmarkResult.workloadResult}")

    println(
        "Mean: %.3f ms".format(benchmarkResult.meanMs)
    )

    println(
        "Median: %.3f ms".format(benchmarkResult.medianMs)
    )

    println(
        "StdDev: %.3f ms".format(benchmarkResult.stdDevMs)
    )

    println(
        "Initial Working Set: %.2f MiB".format(
            MemoryMonitor.bytesToMiB(initialBytes)
        )
    )

    println(
        "Peak Working Set: %.2f MiB".format(
            MemoryMonitor.bytesToMiB(peakBytes)
        )
    )

    println(
        "Peak - Initial: %.2f MiB".format(
            MemoryMonitor.bytesToMiB(peakBytes - initialBytes)
        )
    )

    // Machine-readable output for PowerShell
    // One JVM = one workload, one model, one configuration
    println(
        "BENCHMARK_DATA," +
                "$workload," +
                "$model," +
                "$taskCount," +
                "$workerCount," +
                "$warmupIterations," +
                "$measurementIterations," +
                "$initialBytes," +
                "$peakBytes," +
                benchmarkResult.timesMs.joinToString(";")
    )
}
