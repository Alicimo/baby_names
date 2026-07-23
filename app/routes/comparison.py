from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

from app.elo import updated_ratings
from app.models import Name, NameRating, Person
from app.pairing import PairSelectionError
from app.routes.dependencies import get_request_session

router = APIRouter(prefix="/compare")


def _active_person(request: Request, requested: str | None = None) -> Person:
    value = requested or request.session.get("active_person", Person.ALISTAIR.value)
    try:
        person = Person(value)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid person") from exc
    request.session["active_person"] = person.value
    return person


def _select_pair(request: Request, session: Session, person: Person) -> tuple[Name, Name]:
    ratings = session.exec(select(NameRating).where(NameRating.person == person)).all()
    try:
        first_id, second_id = request.app.state.pair_selector.select(list(ratings), person)
    except PairSelectionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    names = session.exec(select(Name).where(Name.id.in_([first_id, second_id]))).all()
    names_by_id = {name.id: name for name in names}
    if first_id not in names_by_id or second_id not in names_by_id:
        raise HTTPException(status_code=500, detail="Selected names could not be loaded")
    request.session["current_pair"] = [first_id, second_id]
    return names_by_id[first_id], names_by_id[second_id]


def _comparison_response(
    request: Request,
    session: Session,
    person: Person,
) -> HTMLResponse:
    first, second = _select_pair(request, session, person)
    return request.app.state.templates.TemplateResponse(
        request,
        "compare.html",
        {"person": person, "first": first, "second": second},
    )


@router.get("", response_class=HTMLResponse)
def compare(
    request: Request,
    session: Annotated[Session, Depends(get_request_session)],
    person: Annotated[str | None, Query()] = None,
) -> HTMLResponse:
    return _comparison_response(request, session, _active_person(request, person))


@router.post("")
def vote(
    request: Request,
    person: Annotated[str, Form()],
    winner_name_id: Annotated[int, Form()],
    loser_name_id: Annotated[int, Form()],
    session: Annotated[Session, Depends(get_request_session)],
) -> RedirectResponse:
    active_person = _active_person(request, person)
    submitted_pair = {winner_name_id, loser_name_id}
    current_pair = request.session.get("current_pair")
    if (
        winner_name_id == loser_name_id
        or not isinstance(current_pair, list)
        or len(current_pair) != 2
        or submitted_pair != set(current_pair)
    ):
        raise HTTPException(
            status_code=400, detail="Submitted names are not the current comparison"
        )

    ratings = session.exec(
        select(NameRating).where(
            NameRating.person == active_person,
            NameRating.name_id.in_(submitted_pair),
        )
    ).all()
    ratings_by_name = {rating.name_id: rating for rating in ratings}
    if set(ratings_by_name) != submitted_pair:
        raise HTTPException(status_code=400, detail="One or more submitted names do not exist")

    winner = ratings_by_name[winner_name_id]
    loser = ratings_by_name[loser_name_id]
    winner.rating, loser.rating = updated_ratings(
        winner.rating,
        loser.rating,
        request.app.state.settings.k_factor,
    )
    compared_at = datetime.now(UTC)
    winner.comparison_count += 1
    winner.win_count += 1
    winner.last_compared_at = compared_at
    loser.comparison_count += 1
    loser.last_compared_at = compared_at

    try:
        session.add(winner)
        session.add(loser)
        session.commit()
    except SQLAlchemyError as exc:
        session.rollback()
        request.app.state.logger.exception("Could not record comparison")
        raise HTTPException(status_code=500, detail="Could not record comparison") from exc

    request.session.pop("current_pair", None)
    return RedirectResponse(url="/compare", status_code=status.HTTP_303_SEE_OTHER)
