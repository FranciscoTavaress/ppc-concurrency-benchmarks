package benchmark

data class BenchmarkConfig(
    val taskCount: Int = 4,
    val workerCount: Int = 4,
    val warmupIterations: Int = 5,
    val measurementIterations: Int = 20
) {
    init {
        require(taskCount > 0)
        require(workerCount > 0)
        require(warmupIterations >= 0)
        require(measurementIterations > 0)
    }


}
