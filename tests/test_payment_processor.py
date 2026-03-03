"""Minimal smoke tests for src/payment_processor.py."""

from decimal import Decimal
import pytest
from src.payment_processor import Currency, PaymentProcessor


@pytest.fixture
def processor():
    return PaymentProcessor()


class TestCharge:
    def test_basic_charge_succeeds(self, processor):
        record = processor.charge(user_id=1, amount=Decimal("100.00"))
        assert record.user_id == 1
        # Amount includes processing fee
        assert record.amount > Decimal("100.00")

    # NOTE: missing tests for:
    #   - zero / negative amount raises InvalidAmountError
    #   - amount exceeding MAX_TRANSACTION_AMOUNT raises InvalidAmountError
    #   - fee calculation per currency (USD / EUR / GBP)
    #   - correct currency stored on record
    #   - description stored on record
    #   - record persisted and retrievable via get_payment()
