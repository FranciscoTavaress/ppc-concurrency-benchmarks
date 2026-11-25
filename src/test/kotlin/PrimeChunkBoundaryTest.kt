import kotlin.test.Test
import kotlin.test.assertEquals
import runners.CoroutineRunner
import runners.PoolRunner
import runners.SequentialRunner
import runners.ThreadRunner

class PrimeChunkBoundaryTest {
    @Test
    fun countsPrimeAtChunkBoundaryOnlyOnce() {
        // Splits [0, 10) into [0, 5) and [5, 10). The primes are 2, 3, 5 and 7.
        assertAllModelsCount(start = 0, end = 10, tasks = 2, expected = 4)
    }

    @Test
    fun excludesPrimeAtEndWithUnevenChunks() {
        // [0, 11) contains four primes, even when the chunks have unequal sizes.
        assertAllModelsCount(start = 0, end = 11, tasks = 3, expected = 4)
    }

    private fun assertAllModelsCount(start: Int, end: Int, tasks: Int, expected: Int) {
        assertEquals(expected, SequentialRunner.executeCpu(start, end, tasks), "sequential")
        assertEquals(expected, ThreadRunner.executeCpu(start, end, tasks), "threads")
        assertEquals(expected, PoolRunner.executeCpu(start, end, tasks, workerCount = 2), "pool")
        assertEquals(expected, CoroutineRunner.executeCpu(start, end, tasks, workerCount = 2), "coroutines")
    }
}
