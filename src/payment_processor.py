"""Simple payment processing module."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Optional


class Currency(str, Enum):
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class PaymentError(Exception):
    pass


class InsufficientFundsError(PaymentError):
    pass


class InvalidAmountError(PaymentError):
    pass


class RefundError(PaymentError):
    pass


@dataclass
class PaymentRecord:
    id: str
    amount: Decimal
    currency: Currency
    status: PaymentStatus
    user_id: int
    description: str = ""
    refund_amount: Decimal = field(default_factory=lambda: Decimal("0"))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "amount": str(self.amount),
            "currency": self.currency.value,
            "status": self.status.value,
            "user_id": self.user_id,
            "description": self.description,
            "refund_amount": str(self.refund_amount),
        }


# Simulated per-currency processing fees (percentage)
PROCESSING_FEES: dict[Currency, Decimal] = {
    Currency.USD: Decimal("0.029"),
    Currency.EUR: Decimal("0.025"),
    Currency.GBP: Decimal("0.022"),
}

# Maximum single-transaction amount
MAX_TRANSACTION_AMOUNT = Decimal("10000.00")


class PaymentProcessor:
    """Process and track payments for users."""

    def __init__(self) -> None:
        self._records: dict[str, PaymentRecord] = {}

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def charge(
        self,
        user_id: int,
        amount: Decimal,
        currency: Currency = Currency.USD,
        description: str = "",
    ) -> PaymentRecord:
        self._validate_amount(amount)
        fee = self._calculate_fee(amount, currency)
        total = (amount + fee).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        record = PaymentRecord(
            id=str(uuid.uuid4()),
            amount=total,
            currency=currency,
            status=PaymentStatus.COMPLETED,
            user_id=user_id,
            description=description,
        )
        self._records[record.id] = record
        return record

    def refund(self, payment_id: str, amount: Optional[Decimal] = None) -> PaymentRecord:
        record = self._get_record(payment_id)

        if record.status == PaymentStatus.REFUNDED:
            raise RefundError(f"Payment {payment_id} has already been fully refunded.")
        if record.status != PaymentStatus.COMPLETED:
            raise RefundError(
                f"Cannot refund a payment in status {record.status.value!r}."
            )

        refund_amount = amount if amount is not None else record.amount
        self._validate_amount(refund_amount)

        remaining = record.amount - record.refund_amount
        if refund_amount > remaining:
            raise RefundError(
                f"Refund amount {refund_amount} exceeds the remaining refundable "
                f"amount of {remaining}."
            )

        record.refund_amount += refund_amount
        if record.refund_amount >= record.amount:
            record.status = PaymentStatus.REFUNDED
        return record

    # ------------------------------------------------------------------
    # Query helpers
    # ------------------------------------------------------------------

    def get_payment(self, payment_id: str) -> PaymentRecord:
        return self._get_record(payment_id)

    def list_payments(
        self,
        user_id: Optional[int] = None,
        status: Optional[PaymentStatus] = None,
    ) -> list[PaymentRecord]:
        records = list(self._records.values())
        if user_id is not None:
            records = [r for r in records if r.user_id == user_id]
        if status is not None:
            records = [r for r in records if r.status == status]
        return records

    def total_charged(self, user_id: int, currency: Currency = Currency.USD) -> Decimal:
        return sum(
            r.amount
            for r in self._records.values()
            if r.user_id == user_id
            and r.currency == currency
            and r.status == PaymentStatus.COMPLETED
        ) or Decimal("0")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _validate_amount(self, amount: Decimal) -> None:
        if amount <= 0:
            raise InvalidAmountError(f"Amount must be positive, got {amount}.")
        if amount > MAX_TRANSACTION_AMOUNT:
            raise InvalidAmountError(
                f"Amount {amount} exceeds the maximum allowed "
                f"transaction amount of {MAX_TRANSACTION_AMOUNT}."
            )

    def _calculate_fee(self, amount: Decimal, currency: Currency) -> Decimal:
        rate = PROCESSING_FEES.get(currency, Decimal("0.03"))
        return (amount * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _get_record(self, payment_id: str) -> PaymentRecord:
        try:
            return self._records[payment_id]
        except KeyError:
            raise PaymentError(f"Payment record {payment_id!r} not found.")
