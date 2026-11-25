package memory

import com.sun.jna.Library
import com.sun.jna.Native
import com.sun.jna.Structure
import com.sun.jna.platform.win32.Kernel32
import com.sun.jna.platform.win32.WinNT
import com.sun.jna.platform.win32.BaseTSD.SIZE_T

object MemoryMonitor {

    private interface Psapi : Library {
        fun GetProcessMemoryInfo(
            process: WinNT.HANDLE,
            counters: ProcessMemoryCounters,
            size: Int
        ): Boolean
    }

    @Structure.FieldOrder(
        "cb",
        "pageFaultCount",
        "peakWorkingSetSize",
        "workingSetSize",
        "quotaPeakPagedPoolUsage",
        "quotaPagedPoolUsage",
        "quotaPeakNonPagedPoolUsage",
        "quotaNonPagedPoolUsage",
        "pagefileUsage",
        "peakPagefileUsage"
    )
    class ProcessMemoryCounters : Structure() {
        @JvmField var cb: Int = 0
        @JvmField var pageFaultCount: Int = 0

        @JvmField var peakWorkingSetSize = SIZE_T()
        @JvmField var workingSetSize = SIZE_T()

        @JvmField var quotaPeakPagedPoolUsage = SIZE_T()
        @JvmField var quotaPagedPoolUsage = SIZE_T()
        @JvmField var quotaPeakNonPagedPoolUsage = SIZE_T()
        @JvmField var quotaNonPagedPoolUsage = SIZE_T()

        @JvmField var pagefileUsage = SIZE_T()
        @JvmField var peakPagefileUsage = SIZE_T()
    }

    private val psapi: Psapi =
        Native.load("psapi", Psapi::class.java)

    private fun readCounters(): ProcessMemoryCounters {
        val counters = ProcessMemoryCounters()
        counters.cb = counters.size()

        val success = psapi.GetProcessMemoryInfo(
            Kernel32.INSTANCE.GetCurrentProcess(),
            counters,
            counters.size()
        )

        check(success) {
            "Failed to read process memory information"
        }

        return counters
    }

    fun workingSetBytes(): Long {
        return readCounters().workingSetSize.toLong()
    }

    fun peakWorkingSetBytes(): Long {
        return readCounters().peakWorkingSetSize.toLong()
    }

    fun bytesToMiB(bytes: Long): Double {
        return bytes / (1024.0 * 1024.0)
    }
}
