package workloads

object MixedWorkload {

    fun execute(
        sequence: String,
        k: Int
    ): Int {
        val frequencies = countKmers(sequence, k)

        val response = IoWorkload.executeRequest()

        check(response == "OK") {
            "Unexpected HTTP response: $response"
        }

        return frequencies.values.sum()
    }

    suspend fun executeAsync(
        sequence: String,
        k: Int
    ): Int {
        val frequencies = countKmers(sequence, k)

        val response = IoWorkload.executeRequestAsync()

        check(response == "OK") {
            "Unexpected HTTP response: $response"
        }

        return frequencies.values.sum()
    }

    fun countKmers(
        sequence: String,
        k: Int
    ): Map<String, Int> {
        require(k > 0)
        require(k <= sequence.length)

        val frequencies = HashMap<String, Int>()

        for (i in 0..sequence.length - k) {
            val kmer = sequence.substring(i, i + k)

            frequencies[kmer] =
                frequencies.getOrDefault(kmer, 0) + 1
        }

        return frequencies
    }

    fun generateDnaSequence(length: Int): String {
        require(length > 0)

        val bases = charArrayOf('A', 'C', 'G', 'T')
        val random = java.util.Random(42L)

        return CharArray(length) {
            bases[random.nextInt(bases.size)]
        }.concatToString()
    }

}
