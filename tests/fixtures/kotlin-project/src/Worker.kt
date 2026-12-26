// Deliberate Layer 4 fixture: swallowing CancellationException breaks coroutine cancellation.
suspend fun runSafely(block: suspend () -> Unit) {
    try {
        block()
    } catch (e: Exception) {
        // Swallows CancellationException along with regular exceptions.
    }
}
