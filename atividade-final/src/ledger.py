from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from src.strategy import DiscountStrategy, NoDiscountStrategy

DEFAULT_MONTHLY_LIMIT = Decimal("2000.00")


class MonthlyLimitExceededError(Exception):
    pass


@dataclass(frozen=True)
class Entry:
    amount: Decimal
    description: str
    occurred_on: date = field(default_factory=lambda: datetime.now().date())
    cashback: Decimal = Decimal("0.00")
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self):
        if self.amount <= Decimal("0"):
            raise ValueError("O valor da despesa deve ser maior que zero.")


class AccountLedger:
    def __init__(
        self,
        repository,
        monthly_limit: Decimal = DEFAULT_MONTHLY_LIMIT,
        strategy: DiscountStrategy = None,
    ):
        self._repository = repository
        self.monthly_limit = monthly_limit
        self.strategy = strategy or NoDiscountStrategy()

    def set_strategy(self, strategy: DiscountStrategy) -> None:
        self.strategy = strategy

    def _spent_in_month(self, reference: date) -> Decimal:
        entries = self._repository.list_entries_by_month(reference.year, reference.month)
        return sum((entry.amount for entry in entries), Decimal("0.00"))

    def register_expense(self, amount: Decimal, description: str, occurred_on: date = None) -> Entry:
        occurred_on = occurred_on or datetime.now().date()

        if amount <= Decimal("0"):
            raise ValueError("O valor da despesa deve ser maior que zero.")

        already_spent = self._spent_in_month(occurred_on)
        if already_spent + amount > self.monthly_limit:
            raise MonthlyLimitExceededError(
                f"Despesa de {amount} ultrapassa o limite mensal de {self.monthly_limit} "
                f"(já gasto: {already_spent})."
            )

        cashback = self.strategy.apply(amount)
        entry = Entry(amount=amount, description=description, occurred_on=occurred_on, cashback=cashback)
        self._repository.save_entry(entry)
        return entry
