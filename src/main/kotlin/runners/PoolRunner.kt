
package runners

import workloads.CpuWorkload
import workloads.IoWorkload
import workloads.MixedWorkload
import java.util.concurrent.Callable
import java.util.concurrent.Executors

object PoolRunner {

    /** Counts primes across chunks covering [start, end). */
    fun executeCpu(
        start: Int,
        end: Int,
        taskCount: Int,
        workerCount: Int
    ): Int {
        require(taskCount > 0)
        require(workerCount > 0)
        require(end >= start)

        val totalNumbers = end - start
        val pool = Executors.newFixedThreadPool(workerCount)

        try {
            val tasks = (0 until taskCount).map { task ->
                Callable {
                    val chunkStart = start + (
                            task.toLong() * totalNumbers / taskCount
                            ).toInt()

                    val chunkEnd = start + (
                            (task + 1L) * totalNumbers / taskCount
                            ).toInt()

                    CpuWorkload.countPrimes(chunkStart, chunkEnd)
                }
            }

            val futures = pool.invokeAll(tasks)

            return futures.sumOf { it.get() }

        } finally {
            pool.shutdown()
        }
    }

    fun executeIo(
        taskCount: Int,
        workerCount: Int
    ): Int {
        require(taskCount > 0)
        require(workerCount > 0)

        val pool = Executors.newFixedThreadPool(workerCount)

        try {
            val tasks = (0 until taskCount).map {
                Callable {
                    val response = IoWorkload.executeRequest()

                    check(response == "OK") {
                        "Unexpected HTTP response: $response"
                    }

                    1
                }
            }

            val futures = pool.invokeAll(tasks)

            return futures.sumOf { it.get() }
        } finally {
            pool.shutdown()
        }
    }


    fun executeMixed(
        sequence: String,
        k: Int,
        taskCount: Int,
        workerCount: Int
    ): Int {
        require(taskCount > 0)
        require(workerCount > 0)

        val pool = Executors.newFixedThreadPool(workerCount)

        try {
            val tasks = (0 until taskCount).map {
                Callable {
                    MixedWorkload.execute(sequence, k)
                }
            }

            val futures = pool.invokeAll(tasks)

            return futures.sumOf { it.get() }
        } finally {
            pool.shutdown()
        }
    }

}

