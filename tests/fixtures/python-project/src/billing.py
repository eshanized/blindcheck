"""Deliberate Layer 1 (math rounding) and Layer 2/3 fixture defects."""


def split_invoice_total(total: float, ways: int) -> list[float]:
    # Deliberate defect (Layer 1): naive float rounding drops remainder cents.
    share = round(total / ways, 2)
    return [share for _ in range(ways)]


def fetch_invoice(conn, invoice_id: str):
    # Deliberate defect (Layer 3): SQL injection + missing tenant filter.
    query = f"SELECT * FROM invoices WHERE id = '{invoice_id}'"
    return conn.execute(query).fetchone()
