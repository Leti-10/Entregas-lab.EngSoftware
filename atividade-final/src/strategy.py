from abc import ABC, abstractmethod
from decimal import Decimal


class DiscountStrategy(ABC):
    @abstractmethod
    def apply(self, amount: Decimal) -> Decimal:
        raise NotImplementedError


class NoDiscountStrategy(DiscountStrategy):
    def apply(self, amount: Decimal) -> Decimal:
        return Decimal("0.00")


class TieredCashbackStrategy(DiscountStrategy):
    TIERS = (
        (Decimal("500.00"), Decimal("0.05")),
        (Decimal("100.00"), Decimal("0.02")),
        (Decimal("0.00"), Decimal("0.00")),
    )

    def apply(self, amount: Decimal) -> Decimal:
        for floor, rate in self.TIERS:
            if amount >= floor:
                return (amount * rate).quantize(Decimal("0.01"))
        return Decimal("0.00")
