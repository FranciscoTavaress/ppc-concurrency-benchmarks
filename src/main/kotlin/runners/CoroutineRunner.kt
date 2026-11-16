
package runners

import kotlinx.coroutines.*
import workloads.CpuWorkload
import workloads.IoWorkload

object CoroutineRunner {

    /** Counts primes across chunks covering [start, end). */
    fun execute(
        start: Int,
        end: Int,
        taskCount: Int,
        workerCount: Int
    ): Int = runBlocking {

        require(taskCount > 0)
        require(workerCount > 0)
        require(end >= start)

        val totalNumbers = end - start

        val dispatcher =
            Dispatchers.Default.limitedParallelism(workerCount)

        val tasks = (0 until taskCount).map { task ->
            async(dispatcher) {
                val chunkStart = start + (
                        task.toLong() * totalNumbers / taskCount
                        ).toInt()

                val chunkEnd = start + (
                        (task + 1L) * totalNumbers / taskCount
                        ).toInt()

                CpuWorkload.countPrimes(chunkStart, chunkEnd)
            }
        }

        tasks.awaitAll().sum()
    }



    fun executeIo(
        taskCount: Int,
        workerCount: Int
    ): Int = runBlocking {
        require(taskCount > 0)
        require(workerCount > 0)

        val dispatcher =
            Dispatchers.Default.limitedParallelism(workerCount)

        val tasks = (0 until taskCount).map {
            async(dispatcher) {
                val response = IoWorkload.executeRequestAsync()

                check(response == "OK") {
                    "Unexpected HTTP response: $response"
                }

                1
            }
        }

        tasks.awaitAll().sum()
    }

}
