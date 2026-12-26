from src.billing import split_invoice_total


def test_even_split():
    # Weak builder test: only tests evenly divisible happy path.
    assert split_invoice_total(10.0, 2) == [5.0, 5.0]
