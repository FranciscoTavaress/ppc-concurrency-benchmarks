package benchmark

import java.nio.file.Files
import java.nio.file.Path

object BenchmarkCsvWriter {

    fun <T> write(
        results: List<BenchmarkResult<T>>,
        filePath: Path
    ) {
        require(results.isNotEmpty())

        Files.createDirectories(
            filePath.toAbsolutePath().parent
        )

        Files.newBufferedWriter(filePath).use { writer ->

            writer.write(
                "model,workload,taskCount,workerCount,iteration,timeMs"
            )
            writer.newLine()

            for (result in results) {
                result.timesMs.forEachIndexed { iteration, timeMs ->

                    writer.write(
                        "${result.model}," +
                                "${result.workload}," +
                                "${result.config.taskCount}," +
                                "${result.config.workerCount}," +
                                "${iteration + 1}," +
                                "$timeMs"
                    )

                    writer.newLine()
                }
            }
        }
    }
}
