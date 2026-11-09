package benchmark

object BenchmarkRunner {

    fun <T> run(
        model: ModelType,
        workload: WorkloadType,
        config: BenchmarkConfig,
        execute: () -> T
    ) : BenchmarkResult<T> {

        // Warm-up
        repeat(config.warmupIterations) {
            execute()
        }

        val timesMs = mutableListOf<Double>()
        var result: T? = null

        repeat(config.measurementIterations) {
            val startTime = System.nanoTime()

            val currentResult = execute()

            val elapsedMs = (System.nanoTime() - startTime) / 1_000_000.0

            timesMs.add(elapsedMs)

            result = currentResult
        }


        @Suppress("UNCHECKED_CAST")
        return BenchmarkResult(
            model = model,
            workload = workload,
            config = config,
            timesMs = timesMs,
            workloadResult = result as T
        )
    }
}