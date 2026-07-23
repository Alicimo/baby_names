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
        if Person.ALISTAIR not in ratings or Person.SOPHIE not in ratings:
            continue
        alistair = ratings[Person.ALISTAIR]
        sophie = ratings[Person.SOPHIE]
        rankings.append(
            {
                "name": names[name_id].display_name,
                "combined": combined_score(alistair, sophie),
                "alistair": alistair,
                "sophie": sophie,
            }
        )

    rankings.sort(key=lambda item: (-item["combined"], item["name"]))
    return request.app.state.templates.TemplateResponse(
        request,
        "dashboard.html",
        {"rankings": rankings[:10]},
    )
