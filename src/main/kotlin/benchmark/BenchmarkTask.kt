package benchmark

data class BenchmarkTask<T>(
    val model: ModelType,
    val execute: () -> T
)
