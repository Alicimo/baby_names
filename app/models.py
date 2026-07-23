from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, Column, Enum, UniqueConstraint
from sqlmodel import Field, SQLModel


class Person(StrEnum):
    ALISTAIR = "alistair"
    SOPHIE = "sophie"


class Name(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    display_name: str = Field(index=True, unique=True)


class NameRating(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint("name_id", "person", name="uq_name_rating_name_person"),
        CheckConstraint("comparison_count >= 0", name="ck_comparison_count_nonnegative"),
        CheckConstraint("win_count >= 0", name="ck_win_count_nonnegative"),
        CheckConstraint("win_count <= comparison_count", name="ck_wins_not_above_comparisons"),
    )

    id: int | None = Field(default=None, primary_key=True)
    name_id: int = Field(foreign_key="name.id", index=True)
    person: Person = Field(
        sa_column=Column(Enum(Person, native_enum=False, create_constraint=True), index=True)
    )
    rating: float = 1500.0
    comparison_count: int = 0
    win_count: int = 0
    last_compared_at: datetime | None = None
