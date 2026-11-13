package workloads

object CpuWorkload {

    fun isPrime(n : Int): Boolean {
        if(n < 2) return false

        var divisor = 2

        while (divisor.toLong() * divisor <= n) {
            if (n % divisor == 0) {
                return false
            }
            divisor++
        }

        return true
    }

    /** Counts primes in [start, end), excluding end. */
    fun countPrimes(start: Int, end: Int): Int {
        var count = 0

        (start until end).forEach { number ->
            if(isPrime(number)) {
                count++
            }
        }

        return count
    }
}