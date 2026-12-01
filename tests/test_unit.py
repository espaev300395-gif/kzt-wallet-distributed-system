from decimal import Decimal
from app.schemas import TransferCreate


def test_transfer_amount_validation():
    data = TransferCreate(
        sender_wallet_id="00000000-0000-0000-0000-000000000002",
        receiver_wallet_id="00000000-0000-0000-0000-000000000001",
        amount=Decimal("10.00"),
    )
    assert data.currency == "KZT"


def test_currency_normalization():
    data = TransferCreate(
        sender_wallet_id="00000000-0000-0000-0000-000000000002",
        receiver_wallet_id="00000000-0000-0000-0000-000000000001",
        amount=1,
        currency="kzt",
    )
    assert data.currency == "KZT"
