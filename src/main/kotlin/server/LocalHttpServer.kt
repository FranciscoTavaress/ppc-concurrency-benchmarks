package server

import com.sun.net.httpserver.HttpServer
import java.net.InetSocketAddress
import java.util.concurrent.Executors

class LocalHttpServer(
    private val port: Int = 8080,
    private val delayMs: Long = 100
) {
    private val executor =
        Executors.newVirtualThreadPerTaskExecutor()

    private val server = HttpServer.create(
        InetSocketAddress("127.0.0.1", port),
        0
    ).apply {
        createContext("/work") { exchange ->
            try {
                Thread.sleep(delayMs)

                val response = "OK".toByteArray()

                exchange.sendResponseHeaders(
                    200,
                    response.size.toLong()
                )

                exchange.responseBody.use {
                    it.write(response)
                }
            } finally {
                exchange.close()
            }
        }
    }

    fun start() {
        server.executor = executor
        server.start()
    }

    fun stop() {
        server.stop(0)
        executor.shutdown()
    }
}
