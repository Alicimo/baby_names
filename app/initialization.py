from pathlib import Path

from sqlalchemy import Engine
from sqlmodel import Session, SQLModel, select

from app.config import Settings
from app.models import Name, NameRating, Person


class InitializationError(RuntimeError):
    pass


def _read_names(path: Path) -> list[str]:
    try:
        contents = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise InitializationError(f"Could not read names file '{path}': {exc}") from exc
    return [line.strip().title() for line in contents.splitlines() if line.strip()]


def initialize_database(engine: Engine, settings: Settings) -> None:
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            if session.exec(select(Name.id).limit(1)).first() is not None:
                return

            normalized_names = sorted(
                set(
                    _read_names(settings.person_a_names_file)
                    + _read_names(settings.person_b_names_file)
                )
            )
            if len(normalized_names) < 2:
                raise InitializationError(
                    "At least two unique names are required after normalization"
                )

            for display_name in normalized_names:
                name = Name(display_name=display_name)
                session.add(name)
                session.flush()
                if name.id is None:
                    raise InitializationError(f"Could not persist name '{display_name}'")
                session.add_all(
                    NameRating(
                        name_id=name.id,
                        person=person,
                        rating=settings.initial_elo,
                    )
                    for person in Person
                )
            session.commit()
    except InitializationError:
        raise
    except Exception as exc:
        raise InitializationError(f"Could not initialize database: {exc}") from exc
