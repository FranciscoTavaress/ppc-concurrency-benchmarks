package benchmark

data class BenchmarkResult<T>(
    val model: ModelType,
    val workload: WorkloadType,
    val config: BenchmarkConfig,
    val timesMs: List<Double>,
    val workloadResult: T
) {
    init {
        require(timesMs.isNotEmpty())
        require(timesMs.size == config.measurementIterations)
        require(timesMs.all { it.isFinite() && it >= 0.0 })
    }

    val meanMs: Double
        get() = timesMs.average()

    val medianMs: Double
        get() {
            val sorted = timesMs.sorted()
            val middle = sorted.size / 2

            return if (sorted.size % 2 == 0) {
                (sorted[middle - 1] + sorted[middle]) / 2.0
            } else {
                sorted[middle]
            }
        }


    val stdDevMs: Double
        get() {
            val mean = meanMs

            val variance = timesMs.sumOf { time ->
                (time - mean) * (time - mean)
            } / timesMs.size

            return kotlin.math.sqrt(variance)
        }

}