from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select

from app.elo import combined_score
from app.models import Name, NameRating, Person
from app.routes.dependencies import get_request_session

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def dashboard(
    request: Request,
    session: Annotated[Session, Depends(get_request_session)],
) -> HTMLResponse:
    names = {name.id: name for name in session.exec(select(Name)).all()}
    ratings_by_name: dict[int, dict[Person, float]] = {}
    for rating in session.exec(select(NameRating)).all():
        ratings_by_name.setdefault(rating.name_id, {})[rating.person] = rating.rating

    rankings = []
    for name_id, ratings in ratings_by_name.items():
        if Person.A not in ratings or Person.B not in ratings:
            continue
        person_a = ratings[Person.A]
        person_b = ratings[Person.B]
        rankings.append(
            {
                "name": names[name_id].display_name,
                "combined": combined_score(person_a, person_b),
                "person_a": person_a,
                "person_b": person_b,
            }
        )

    rankings.sort(key=lambda item: (-item["combined"], item["name"]))
    return request.app.state.templates.TemplateResponse(
        request,
        "dashboard.html",
        {"rankings": rankings[:10]},
    )
