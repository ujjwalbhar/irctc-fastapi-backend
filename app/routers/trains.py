from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from ..database import get_session
from ..models import Train, Station
from ..schemas import (
    TrainCreate,
    TrainUpdate,
    TrainOut,
    StationCreate,
    StationOut,
)
from ..auth import require_admin

router = APIRouter(prefix="/trains", tags=["Trains"])


@router.post("/stations", response_model=StationOut, status_code=201)
def add_station(
    data: StationCreate,
    session: Session = Depends(get_session),
    admin=Depends(require_admin),
):
    code = data.code.upper().strip()
    if session.exec(select(Station).where(Station.code == code)).first():
        raise HTTPException(status_code=400, detail="Station code already exists")

    station = Station(code=code, name=data.name.strip(), city=data.city.strip())
    session.add(station)
    session.commit()
    session.refresh(station)
    return station


@router.get("/stations", response_model=List[StationOut])
def list_stations(session: Session = Depends(get_session)):
    return session.exec(select(Station)).all()


@router.post("/", response_model=TrainOut, status_code=201)
def add_train(
    train_data: TrainCreate,
    session: Session = Depends(get_session),
    admin=Depends(require_admin),
):
    if train_data.source.strip().lower() == train_data.destination.strip().lower():
        raise HTTPException(status_code=400, detail="Source and destination cannot be same")

    existing = session.exec(
        select(Train).where(Train.train_number == train_data.train_number)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Train number already exists")

    train = Train(
        **train_data.model_dump(),
        available_seats=train_data.total_seats,
        is_active=True,
    )
    session.add(train)
    session.commit()
    session.refresh(train)
    return train


@router.get("/", response_model=List[TrainOut])
def search_trains(
    source: Optional[str] = None,
    destination: Optional[str] = None,
    journey_date: Optional[date] = None,
    session: Session = Depends(get_session),
):
    if source and destination and source.strip().lower() == destination.strip().lower():
        raise HTTPException(status_code=400, detail="Source and destination cannot be same")

    stmt = select(Train).where(Train.is_active == True)
    if source:
        stmt = stmt.where(Train.source.ilike(f"%{source.strip()}%"))
    if destination:
        stmt = stmt.where(Train.destination.ilike(f"%{destination.strip()}%"))

    return session.exec(stmt).all()


@router.get("/{train_id}", response_model=TrainOut)
def get_train(train_id: int, session: Session = Depends(get_session)):
    train = session.get(Train, train_id)
    if not train:
        raise HTTPException(status_code=404, detail="Train not found")
    return train


@router.put("/{train_id}", response_model=TrainOut)
def update_train(
    train_id: int,
    data: TrainUpdate,
    session: Session = Depends(get_session),
    admin=Depends(require_admin),
):
    train = session.get(Train, train_id)
    if not train:
        raise HTTPException(status_code=404, detail="Train not found")

    if data.total_seats is not None:
        booked_seats = train.total_seats - train.available_seats
        if data.total_seats < booked_seats:
            raise HTTPException(status_code=400, detail="Total seats cannot be less than booked seats")
        train.available_seats = data.total_seats - booked_seats
        train.total_seats = data.total_seats

    for field in ["name", "source", "destination", "departure_time", "arrival_time", "fare", "is_active"]:
        val = getattr(data, field)
        if val is not None:
            setattr(train, field, val)

    session.add(train)
    session.commit()
    session.refresh(train)
    return train


@router.patch("/{train_id}/deactivate", response_model=TrainOut)
def deactivate_train(
    train_id: int,
    session: Session = Depends(get_session),
    admin=Depends(require_admin),
):
    train = session.get(Train, train_id)
    if not train:
        raise HTTPException(status_code=404, detail="Train not found")

    train.is_active = False
    session.add(train)
    session.commit()
    session.refresh(train)
    return train


@router.delete("/{train_id}")
def delete_train(
    train_id: int,
    session: Session = Depends(get_session),
    admin=Depends(require_admin),
):
    train = session.get(Train, train_id)
    if not train:
        raise HTTPException(status_code=404, detail="Train not found")

    session.delete(train)
    session.commit()
    return {"message": "Train deleted"}
