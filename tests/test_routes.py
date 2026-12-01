import pytest
from fastapi.routing import APIRoute
from app.main import app
from app.schemas import TransferCreate


def route_paths() -> set[str]:
    return {route.path for route in app.routes if isinstance(route, APIRoute)}


def test_required_route_presence():
    paths = route_paths()
    assert "/api/v1/auth/me" in paths
    assert "/api/v1/wallets/{wallet_id}" in paths
    assert "/api/v1/wallets/{wallet_id}/balance" in paths
    assert "/api/v1/wallets/{wallet_id}/transactions" in paths
    assert "/api/v1/transfers/{transfer_id}" in paths
    assert "/api/v1/admin/users" in paths
    assert "/api/v1/admin/wallets" in paths
    assert "/api/v1/admin/audit-logs" in paths


def test_transfer_requires_positive_amount_and_sender():
    with pytest.raises(ValueError):
        TransferCreate(receiver_wallet_id="00000000-0000-0000-0000-000000000001", amount=0)
    data = TransferCreate(
        sender_wallet_id="00000000-0000-0000-0000-000000000002",
        receiver_wallet_id="00000000-0000-0000-0000-000000000001",
        amount="1.00",
    )
    assert data.currency == "KZT"
