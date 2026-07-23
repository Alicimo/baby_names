from pathlib import Path

import pytest
from sqlalchemy import text
from sqlmodel import Session, select

from app.config import Settings
from app.database import create_database_engine
from app.initialization import InitializationError, initialize_database
from app.models import Name, NameRating, Person


def make_settings(tmp_path: Path, alistair: str, sophie: str) -> Settings:
    alistair_file = tmp_path / "alistair.txt"
    sophie_file = tmp_path / "sophie.txt"
    alistair_file.write_text(alistair, encoding="utf-8")
    sophie_file.write_text(sophie, encoding="utf-8")
    return Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        alistair_names_file=alistair_file,
        sophie_names_file=sophie_file,
    )


def test_imports_normalizes_and_deduplicates_both_files(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, " oliver\n\nANNA MARIA\n", "OLIVER\nHenry\n")
    engine = create_database_engine(settings.database_url)

    initialize_database(engine, settings)

    with Session(engine) as session:
        names = session.exec(select(Name).order_by(Name.display_name)).all()
        ratings = session.exec(select(NameRating)).all()
    assert [name.display_name for name in names] == ["Anna Maria", "Henry", "Oliver"]
    assert len(ratings) == 6
    assert {rating.person for rating in ratings} == set(Person)
    assert all(rating.rating == 1500 for rating in ratings)
    with engine.connect() as connection:
        stored_people = {
            row[0] for row in connection.execute(text("SELECT person FROM namerating"))
        }
    assert stored_people == {"alistair", "sophie"}


def test_does_not_reimport_when_database_has_names(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, "Oliver", "Henry")
    engine = create_database_engine(settings.database_url)
    initialize_database(engine, settings)
    settings.alistair_names_file.write_text("New Name", encoding="utf-8")

    initialize_database(engine, settings)

    with Session(engine) as session:
        names = session.exec(select(Name)).all()
    assert {name.display_name for name in names} == {"Oliver", "Henry"}


def test_rejects_fewer_than_two_unique_names(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, " oliver ", "OLIVER")
    engine = create_database_engine(settings.database_url)

    with pytest.raises(InitializationError, match="At least two unique names"):
        initialize_database(engine, settings)


def test_reports_missing_file(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, "Oliver", "Henry")
    settings.sophie_names_file.unlink()
    engine = create_database_engine(settings.database_url)

    with pytest.raises(InitializationError, match="Could not read names file"):
        initialize_database(engine, settings)
