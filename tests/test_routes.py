import re
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.config import Settings
from app.database import create_database_engine
from app.main import create_app
from app.models import Name, NameRating, Person


@pytest.fixture
def app_client(tmp_path: Path) -> Iterator[tuple[TestClient, object]]:
    person_a_file = tmp_path / "person_a.txt"
    person_b_file = tmp_path / "person_b.txt"
    person_a_file.write_text("Oliver\nHenry\nArthur\nTheo", encoding="utf-8")
    person_b_file.write_text("Anna\nSofia\nClara\nOliver", encoding="utf-8")
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'routes.db'}",
        person_a_names_file=person_a_file,
        person_b_names_file=person_b_file,
        secret_key="test-secret",
    )
    engine = create_database_engine(settings.database_url)
    with TestClient(create_app(settings, engine)) as client:
        yield client, engine


def current_pair(html: str) -> tuple[int, int]:
    winners = re.findall(r'name="winner_name_id" value="(\d+)"', html)
    assert len(winners) == 2
    return int(winners[0]), int(winners[1])


def test_dashboard_is_landing_page_with_at_most_ten_ranked_names(app_client) -> None:
    client, _ = app_client

    response = client.get("/")

    assert response.status_code == 200
    assert "Names in the running" in response.text
    assert '<th scope="col">Person A</th>' in response.text
    assert '<th scope="col">Person B</th>' in response.text
    assert response.text.count("<tr>") <= 11
    assert "Start Comparing" in response.text


def test_dashboard_orders_names_by_combined_rating(app_client) -> None:
    client, engine = app_client
    with Session(engine) as session:
        oliver = session.exec(select(Name).where(Name.display_name == "Oliver")).one()
        ratings = session.exec(select(NameRating).where(NameRating.name_id == oliver.id)).all()
        for item in ratings:
            item.rating = 1700
            session.add(item)
        session.commit()

    response = client.get("/")

    first_row = re.search(r"<tbody>.*?<tr>(.*?)</tr>", response.text, re.DOTALL)
    assert first_row is not None
    assert "Oliver" in first_row.group(1)


def test_vote_updates_only_active_person_and_returns_new_pair(app_client) -> None:
    client, engine = app_client
    comparison = client.get("/compare?person=person_b")
    winner_id, loser_id = current_pair(comparison.text)

    response = client.post(
        "/compare",
        data={
            "person": "person_b",
            "winner_name_id": winner_id,
            "loser_name_id": loser_id,
        },
    )

    assert response.status_code == 200
    assert len(current_pair(response.text)) == 2
    with Session(engine) as session:
        person_b = session.exec(
            select(NameRating).where(
                NameRating.name_id.in_([winner_id, loser_id]),
                NameRating.person == Person.B,
            )
        ).all()
        person_a = session.exec(
            select(NameRating).where(
                NameRating.name_id.in_([winner_id, loser_id]),
                NameRating.person == Person.A,
            )
        ).all()
    assert sorted(item.rating for item in person_b) == [1484, 1516]
    assert sorted(item.comparison_count for item in person_b) == [1, 1]
    assert sorted(item.win_count for item in person_b) == [0, 1]
    assert all(item.last_compared_at is not None for item in person_b)
    assert all(item.rating == 1500 and item.comparison_count == 0 for item in person_a)


def test_active_person_persists_in_browser_session(app_client) -> None:
    client, _ = app_client
    initial = client.get("/compare")
    assert "Voting as <strong>Person A</strong>" in initial.text
    assert 'name="person" value="person_a"' in initial.text

    client.get("/compare?person=person_b")
    response = client.get("/compare")

    assert "Voting as <strong>Person B</strong>" in response.text
    assert 'name="person" value="person_b"' in response.text


def test_invalid_or_replayed_vote_does_not_change_ratings(app_client) -> None:
    client, engine = app_client
    comparison = client.get("/compare")
    winner_id, loser_id = current_pair(comparison.text)
    invalid = {
        "person": "person_a",
        "winner_name_id": winner_id,
        "loser_name_id": winner_id,
    }

    response = client.post("/compare", data=invalid)

    assert response.status_code == 400
    with Session(engine) as session:
        ratings = session.exec(select(NameRating)).all()
    assert all(item.rating == 1500 and item.comparison_count == 0 for item in ratings)

    valid = {**invalid, "loser_name_id": loser_id}
    original_cookie = client.cookies.get("session")
    assert original_cookie is not None
    assert client.post("/compare", data=valid, follow_redirects=False).status_code == 303
    client.cookies.set("session", original_cookie)
    assert client.post("/compare", data=valid).status_code == 400


def test_vote_rejects_person_that_does_not_match_displayed_pair(app_client) -> None:
    client, engine = app_client
    comparison = client.get("/compare?person=person_b")
    winner_id, loser_id = current_pair(comparison.text)

    response = client.post(
        "/compare",
        data={
            "person": "person_a",
            "winner_name_id": winner_id,
            "loser_name_id": loser_id,
        },
    )

    assert response.status_code == 400
    with Session(engine) as session:
        ratings = session.exec(select(NameRating)).all()
    assert all(item.rating == 1500 and item.comparison_count == 0 for item in ratings)


def test_simultaneous_submissions_consume_comparison_once(app_client) -> None:
    client, engine = app_client
    comparison = client.get("/compare")
    winner_id, loser_id = current_pair(comparison.text)
    session_cookie = client.cookies.get("session")
    assert session_cookie is not None
    vote = {
        "person": "person_a",
        "winner_name_id": winner_id,
        "loser_name_id": loser_id,
    }

    def submit() -> int:
        concurrent_client = TestClient(client.app)
        concurrent_client.cookies.set("session", session_cookie)
        return concurrent_client.post("/compare", data=vote, follow_redirects=False).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        statuses = sorted(executor.map(lambda _: submit(), range(2)))

    assert statuses == [303, 400]
    with Session(engine) as session:
        ratings = session.exec(
            select(NameRating).where(
                NameRating.person == Person.A,
                NameRating.name_id.in_([winner_id, loser_id]),
            )
        ).all()
    assert sum(item.comparison_count for item in ratings) == 2
    assert sum(item.win_count for item in ratings) == 1


def test_returning_to_dashboard_records_no_vote(app_client) -> None:
    client, engine = app_client
    client.get("/compare")

    response = client.get("/")

    assert response.status_code == 200
    with Session(engine) as session:
        ratings = session.exec(select(NameRating)).all()
    assert all(item.comparison_count == 0 for item in ratings)
