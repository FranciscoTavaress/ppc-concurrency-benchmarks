package runners

import workloads.CpuWorkload
import workloads.IoWorkload
import workloads.MixedWorkload

object SequentialRunner {

    /** Counts primes across chunks covering [start, end). */
    fun executeCpu(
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


    fun executeIo(taskCount: Int): Int {
        require(taskCount > 0)

        var completedRequests = 0

        repeat(taskCount) {
            val response = IoWorkload.executeRequest()

            check(response == "OK") {
                "Unexpected HTTP response: $response"
            }

            completedRequests++
        }

        return completedRequests
    }

    fun executeMixed(
        sequence: String,
        k: Int,
        taskCount: Int
    ): Int {
        require(taskCount > 0)

        var total = 0

        repeat(taskCount) {
            total += MixedWorkload.execute(sequence, k)
        }

        return total
    }
}