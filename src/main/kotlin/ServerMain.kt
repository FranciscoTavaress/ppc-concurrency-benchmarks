import server.LocalHttpServer
import java.util.concurrent.CountDownLatch

fun main() {
    val server = LocalHttpServer(
        port = 8080,
        delayMs = 100
    )

    server.start()

    Runtime.getRuntime().addShutdownHook(
        Thread {
            server.stop()
        }
    )

    println("HTTP server running on port 8080")
    println("Stop the process to shut down the server.")

    CountDownLatch(1).await()
}
