// Deliberate Layer 4 fixture: actor reentrancy across await modifies balance without re-checking invariant.
actor Account {
    var balance: Int = 100
    func withdraw(_ amount: Int) async -> Bool {
        guard balance >= amount else { return false }
        await Task.yield()
        balance -= amount
        return true
    }
}
