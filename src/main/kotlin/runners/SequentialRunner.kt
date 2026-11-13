package runners

import workloads.CpuWorkload

object SequentialRunner {

    /** Counts primes across chunks covering [start, end). */
    fun execute(
        start: Int,
        end: Int,
        taskCount: Int
    ): Int {
        require(end >= start)
        require(taskCount > 0)

        val totalNumbers = end - start
        var totalPrimes = 0

        (0 until taskCount).forEach { task ->
            val chunkStart = start + (
                    task.toLong() * totalNumbers / taskCount
            ).toInt()

            val chunkEnd = start + (
                    (task + 1L) * totalNumbers / taskCount
            ).toInt()

            totalPrimes += CpuWorkload.countPrimes(
                chunkStart,
                chunkEnd
            )
        }

        return totalPrimes
    }
}