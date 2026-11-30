# Routes de lecture pour le dashboard (GET, JSON ; images en image/jpeg). Paramètres invalides : 422 (FastAPI).
# Toutes exigent une session (auth_required, P5.3) : 401 sans connexion.
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from auth import auth_required
from db.database import db_events, db_image, db_last_measure, db_measures_between
from events import events_board_status
from measures import UtcDatetime, measures_latest
from photo import photo_latest

MAX_PERIOD = timedelta(days=7)
EventType = Literal[
    "out_of_tolerance", "back_in_tolerance", "critical", "smoke_gas", "smoke_gas_end", "surveillance_on",
    "surveillance_off", "presence_detected", "neutralized", "intrusion", "pin_rejected", "connection_lost",
    "connection_restored", "config_changed",
]

router = APIRouter(prefix="/api", dependencies=[Depends(auth_required)])


# Historique : since obligatoire, until = maintenant par défaut, dates UTC, 7 jours au plus.
class MeasuresQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    since: UtcDatetime
    until: UtcDatetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def period_limited(self):
        if self.until <= self.since:
            raise ValueError("since doit preceder until")
        if self.until - self.since > MAX_PERIOD:
            raise ValueError("periode de 7 jours au plus")
        return self


# Derniers événements : type de D7 facultatif, 200 résultats au plus.
class EventsQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: EventType | None = None
    limit: int = Field(default=50, ge=1, le=200)


@router.get("/measures/latest")
def get_latest_measure():
    return measures_latest()


@router.get("/measures")
def get_measures(request: Request, query: Annotated[MeasuresQuery, Query()]):
    return db_measures_between(request.app.state.db, query.since, query.until)


@router.get("/events")
def get_events(request: Request, query: Annotated[EventsQuery, Query()]):
    return db_events(request.app.state.db, None if query.type is None else [query.type], query.limit)


# Dernière mesure reçue : en mémoire, sinon la dernière en base (serveur redémarré).
@router.get("/status")
def get_status(request: Request):
    latest = measures_latest() or db_last_measure(request.app.state.db)
    return {"board": events_board_status(), "last_measure_received_at": None if latest is None else latest["received_at"]}


@router.get("/images/{image_id}")
def get_image(request: Request, image_id: str):
    try:
        object_id = ObjectId(image_id)
    except InvalidId:
        raise HTTPException(400, "identifiant d'image invalide")
    jpeg = db_image(request.app.state.db, object_id)
    if jpeg is None:
        raise HTTPException(404, "image inconnue")
    return Response(content=jpeg, media_type="image/jpeg")


# Dernière photo à la demande (P7.6), en mémoire : 404 si aucune ou effacée à l'activation de la surveillance.
@router.get("/photo/manual")
def get_manual_photo():
    latest = photo_latest()
    if latest is None:
        raise HTTPException(404, "aucune photo")
    return Response(content=latest[0], media_type="image/jpeg")
