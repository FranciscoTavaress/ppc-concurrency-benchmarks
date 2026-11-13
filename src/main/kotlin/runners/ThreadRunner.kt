package runners

import workloads.CpuWorkload

object ThreadRunner {

    /** Counts primes across chunks covering [start, end). */
    fun execute(
        start: Int,
        end: Int,
        taskCount: Int
    ): Int {
        require(taskCount > 0)
        require(end >= start)

        val totalNumbers = end - start
        val partialResults = IntArray(taskCount)

        val threads = (0 until taskCount).map { task ->
            Thread {
                val chunkStart = start + (
                        task.toLong() * totalNumbers / taskCount
                        ).toInt()

                val chunkEnd = start + (
                        (task + 1L) * totalNumbers / taskCount
                        ).toInt()

                partialResults[task] =
                    CpuWorkload.countPrimes(chunkStart, chunkEnd)
            }
        }

        threads.forEach { it.start() }
        threads.forEach { it.join() }

        return partialResults.sum()
    }
}
