package runners

import workloads.CpuWorkload
import workloads.IoWorkload
import workloads.MixedWorkload
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicReference

object ThreadRunner {

    fun executeCpu(
        start: Int,
        end: Int,
        taskCount: Int
    ): Int {
        require(taskCount > 0)
        require(end >= start)

        val totalNumbers = end - start
        val partialResults = IntArray(taskCount)
        val failure = AtomicReference<Throwable?>(null)

        val threads = (0 until taskCount).map { task ->
            Thread {
                try {
                    val chunkStart = start +
                            (task.toLong() * totalNumbers / taskCount).toInt()

                    val chunkEnd = start +
                            ((task + 1L) * totalNumbers / taskCount).toInt()

                    partialResults[task] =
                        CpuWorkload.countPrimes(chunkStart, chunkEnd)
                } catch (t: Throwable) {
                    failure.compareAndSet(null, t)
                }
            }
        }

        threads.forEach { it.start() }
        threads.forEach { it.join() }

        failure.get()?.let { throw it }

        return partialResults.sum()
    }

    fun executeIo(taskCount: Int): Int {
        require(taskCount > 0)

        val completed = AtomicInteger(0)
        val failure = AtomicReference<Throwable?>(null)

        val threads = (0 until taskCount).map {
            Thread {
                try {
                    val response = IoWorkload.executeRequest()

                    check(response == "OK") {
                        "Unexpected HTTP response: $response"
                    }

                    completed.incrementAndGet()
                } catch (t: Throwable) {
                    failure.compareAndSet(null, t)
                }
            }
        }

        threads.forEach { it.start() }
        threads.forEach { it.join() }

        failure.get()?.let { throw IllegalStateException("HTTP request failed", it) }

        check(completed.get() == taskCount)
        return completed.get()
    }


    fun executeMixed(
        sequence: String,
        k: Int,
        taskCount: Int
    ): Int {
        require(taskCount > 0)

        val total = AtomicInteger(0)
        val failure = AtomicReference<Throwable?>(null)

        val threads = (0 until taskCount).map {
            Thread {
                try {
                    val result = MixedWorkload.execute(sequence, k)

                    total.addAndGet(result)
                } catch (t: Throwable) {
                    failure.compareAndSet(null, t)
                }
            }
        }

        threads.forEach { it.start() }
        threads.forEach { it.join() }

        failure.get()?.let {
            throw IllegalStateException("Mixed workload failed", it)
        }

        return total.get()
    }

}
