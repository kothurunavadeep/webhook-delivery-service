from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import generate_secret, validate_public_url
from app.models import Endpoint, User
from app.schemas import EndpointCreate, EndpointOut, EndpointUpdate

router = APIRouter(prefix="/endpoints", tags=["endpoints"])


def _check_url(url: str) -> None:
    try:
        validate_public_url(url)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


def _owned(db: Session, user: User, endpoint_id: int) -> Endpoint:
    ep = db.get(Endpoint, endpoint_id)
    if not ep or ep.user_id != user.id:
        raise HTTPException(404, "Endpoint not found")
    return ep


@router.get("", response_model=list[EndpointOut])
def list_endpoints(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Endpoint).where(Endpoint.user_id == user.id).order_by(Endpoint.id.desc())).all()


@router.post("", response_model=EndpointOut, status_code=201)
def create_endpoint(body: EndpointCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    url = str(body.url)
    _check_url(url)
    ep = Endpoint(user_id=user.id, url=url, description=body.description,
                  event_types=body.event_types, secret=generate_secret())
    db.add(ep)
    db.commit()
    return ep


@router.get("/{endpoint_id}", response_model=EndpointOut)
def get_endpoint(endpoint_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _owned(db, user, endpoint_id)


@router.patch("/{endpoint_id}", response_model=EndpointOut)
def update_endpoint(endpoint_id: int, body: EndpointUpdate, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    ep = _owned(db, user, endpoint_id)
    data = body.model_dump(exclude_unset=True)
    if data.get("url") is not None:
        data["url"] = str(data["url"])
        _check_url(data["url"])
    for field, value in data.items():
        if value is not None or field == "description":
            setattr(ep, field, value)
    if data.get("is_active") is True:  # manual re-enable resets the failure counter
        ep.consecutive_failures, ep.disabled_reason = 0, None
    db.commit()
    return ep


@router.post("/{endpoint_id}/rotate-secret", response_model=EndpointOut)
def rotate_secret(endpoint_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ep = _owned(db, user, endpoint_id)
    ep.secret = generate_secret()
    db.commit()
    return ep


@router.delete("/{endpoint_id}", status_code=204)
def delete_endpoint(endpoint_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_owned(db, user, endpoint_id))
    db.commit()
