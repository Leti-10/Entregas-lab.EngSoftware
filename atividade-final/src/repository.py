import os
from abc import ABC, abstractmethod
from decimal import Decimal

from sqlalchemy import Column, Date, Numeric, String, create_engine
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import declarative_base, sessionmaker

from src.ledger import Entry

Base = declarative_base()


class EntryModel(Base):
    __tablename__ = "entries"

    id = Column(PG_UUID(as_uuid=True), primary_key=True)
    amount = Column(Numeric(12, 2), nullable=False)
    description = Column(String(255), nullable=False)
    occurred_on = Column(Date, nullable=False)
    cashback = Column(Numeric(12, 2), nullable=False)


class AccountRepository(ABC):
    @abstractmethod
    def save_entry(self, entry: Entry) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_entries_by_month(self, year: int, month: int) -> list[Entry]:
        raise NotImplementedError


class PostgresAccountRepository(AccountRepository):
    def __init__(self, database_url: str = None):
        database_url = database_url or os.environ["DATABASE_URL"]
        self._engine = create_engine(database_url)
        Base.metadata.create_all(self._engine)
        self._Session = sessionmaker(bind=self._engine)

    def save_entry(self, entry: Entry) -> None:
        with self._Session() as session:
            session.add(
                EntryModel(
                    id=entry.id,
                    amount=entry.amount,
                    description=entry.description,
                    occurred_on=entry.occurred_on,
                    cashback=entry.cashback,
                )
            )
            session.commit()

    def list_entries_by_month(self, year: int, month: int) -> list[Entry]:
        with self._Session() as session:
            rows = session.query(EntryModel).all()
            return [
                Entry(
                    amount=Decimal(str(row.amount)),
                    description=row.description,
                    occurred_on=row.occurred_on,
                    cashback=Decimal(str(row.cashback)),
                    id=row.id,
                )
                for row in rows
                if row.occurred_on.year == year and row.occurred_on.month == month
            ]


class InMemoryAccountRepository(AccountRepository):
    def __init__(self):
        self._entries: list[Entry] = []

    def save_entry(self, entry: Entry) -> None:
        self._entries.append(entry)

    def list_entries_by_month(self, year: int, month: int) -> list[Entry]:
        return [
            entry
            for entry in self._entries
            if entry.occurred_on.year == year and entry.occurred_on.month == month
        ]
