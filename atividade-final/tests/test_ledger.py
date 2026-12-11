from datetime import date
from decimal import Decimal

import pytest

from src.ledger import AccountLedger, MonthlyLimitExceededError
from src.repository import InMemoryAccountRepository
from src.strategy import NoDiscountStrategy, TieredCashbackStrategy


@pytest.fixture
def repository():
    return InMemoryAccountRepository()


@pytest.fixture
def ledger(repository):
    return AccountLedger(repository, monthly_limit=Decimal("2000.00"))


def test_register_expense_within_limit_is_saved(ledger, repository):
    entry = ledger.register_expense(Decimal("150.00"), "Mercado", date(2026, 3, 10))

    assert entry.amount == Decimal("150.00")
    assert repository.list_entries_by_month(2026, 3) == [entry]


@pytest.mark.parametrize("amount", [Decimal("0"), Decimal("-10.00")])
def test_register_expense_blocks_zero_or_negative_amount(ledger, amount):
    with pytest.raises(ValueError):
        ledger.register_expense(amount, "Despesa inválida", date(2026, 3, 10))


def test_expense_exceeding_monthly_limit_is_rejected_and_not_persisted(ledger, repository):
    ledger.register_expense(Decimal("1900.00"), "Aluguel", date(2026, 3, 1))

    with pytest.raises(MonthlyLimitExceededError):
        ledger.register_expense(Decimal("200.00"), "Compra extra", date(2026, 3, 15))

    saved = repository.list_entries_by_month(2026, 3)
    assert len(saved) == 1
    assert saved[0].description == "Aluguel"


def test_expense_exactly_at_remaining_limit_is_accepted(ledger, repository):
    ledger.register_expense(Decimal("1800.00"), "Aluguel", date(2026, 3, 1))
    entry = ledger.register_expense(Decimal("200.00"), "Último gasto do mês", date(2026, 3, 20))

    assert entry.amount == Decimal("200.00")
    assert len(repository.list_entries_by_month(2026, 3)) == 2


def test_limit_is_scoped_per_month(ledger, repository):
    ledger.register_expense(Decimal("1900.00"), "Aluguel de março", date(2026, 3, 1))
    entry = ledger.register_expense(Decimal("1900.00"), "Aluguel de abril", date(2026, 4, 1))

    assert entry.amount == Decimal("1900.00")
    assert len(repository.list_entries_by_month(2026, 3)) == 1
    assert len(repository.list_entries_by_month(2026, 4)) == 1


def test_default_strategy_applies_no_cashback(ledger):
    entry = ledger.register_expense(Decimal("600.00"), "Compra", date(2026, 3, 5))

    assert isinstance(ledger.strategy, NoDiscountStrategy)
    assert entry.cashback == Decimal("0.00")


def test_switching_to_tiered_cashback_strategy_changes_benefit(ledger):
    ledger.set_strategy(TieredCashbackStrategy())
    entry = ledger.register_expense(Decimal("600.00"), "Compra grande", date(2026, 3, 5))

    assert entry.cashback == Decimal("30.00")


@pytest.mark.parametrize(
    "amount, expected_cashback",
    [
        (Decimal("99.99"), Decimal("0.00")),
        (Decimal("100.00"), Decimal("2.00")),
        (Decimal("499.99"), Decimal("10.00")),
        (Decimal("500.00"), Decimal("25.00")),
    ],
)
def test_tiered_cashback_boundary_values(ledger, amount, expected_cashback):
    ledger.set_strategy(TieredCashbackStrategy())
    entry = ledger.register_expense(amount, "Compra na fronteira da faixa", date(2026, 3, 5))

    assert entry.cashback == expected_cashback


def test_strategy_swap_mid_month_only_affects_future_entries(ledger):
    first = ledger.register_expense(Decimal("200.00"), "Antes da troca", date(2026, 3, 1))
    ledger.set_strategy(TieredCashbackStrategy())
    second = ledger.register_expense(Decimal("200.00"), "Depois da troca", date(2026, 3, 2))

    assert first.cashback == Decimal("0.00")
    assert second.cashback == Decimal("4.00")
