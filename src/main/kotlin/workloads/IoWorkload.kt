
package workloads

import kotlinx.coroutines.future.await
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.time.Duration

object IoWorkload {

    private val client = HttpClient.newHttpClient()

    private val request = HttpRequest.newBuilder()
        .uri(URI.create("http://127.0.0.1:8080/work"))
        .timeout(Duration.ofSeconds(10))
        .GET()
        .build()

    // Blocking HTTP request (Sequential, Threads, Thread Pool)
    fun executeRequest(): String {
        val response = client.send(
            request,
            HttpResponse.BodyHandlers.ofString()
        )

        check(response.statusCode() == 200) {
            "Unexpected HTTP status: ${response.statusCode()}"
        }

        return response.body()
    }

    // Non-blocking HTTP request (Coroutines)
    suspend fun executeRequestAsync(): String {
        val response = client.sendAsync(
            request,
            HttpResponse.BodyHandlers.ofString()
        ).await()

        check(response.statusCode() == 200) {
            "Unexpected HTTP status: ${response.statusCode()}"
        }

        return response.body()
    }
}
