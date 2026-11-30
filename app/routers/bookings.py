import random
import threading
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import update
from sqlmodel import Session, select
from ..database import get_session
from ..models import Booking, Train, User
from ..schemas import BookingCreate, BookingOut
from ..auth import get_current_user

router = APIRouter(prefix="/bookings", tags=["Bookings"])
seat_lock = threading.Lock()


def generate_pnr(session: Session) -> str:
    while True:
        pnr = str(random.randint(1000000000, 9999999999))
        if not session.exec(select(Booking).where(Booking.pnr == pnr)).first():
            return pnr


@router.post("/", response_model=BookingOut, status_code=201)
def book_ticket(
    data: BookingCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    with seat_lock:
        train = session.get(Train, data.train_id)
        if not train:
            raise HTTPException(status_code=404, detail="Train not found")
        if not train.is_active:
            raise HTTPException(status_code=400, detail="Train is not active")

        stmt = (
            update(Train)
            .where(Train.id == data.train_id)
            .where(Train.is_active == True)
            .where(Train.available_seats >= data.seats)
            .values(available_seats=Train.available_seats - data.seats)
        )
        result = session.exec(stmt)
        if result.rowcount == 0:
            raise HTTPException(status_code=400, detail="Not enough seats available")

        booking = Booking(
            pnr=generate_pnr(session),
            user_id=current_user.id,
            train_id=train.id,
            journey_date=data.journey_date,
            seats_booked=data.seats,
            total_fare=round(train.fare * data.seats, 2),
            payment_status="PAID",
            status="CONFIRMED",
        )
        session.add(booking)
        session.commit()
        session.refresh(booking)
        session.refresh(train)
        return booking


@router.get("/my", response_model=List[BookingOut])
def my_bookings(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return session.exec(
        select(Booking).where(Booking.user_id == current_user.id)
    ).all()


@router.get("/pnr/{pnr}", response_model=BookingOut)
def check_pnr(
    pnr: str,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    booking = session.exec(select(Booking).where(Booking.pnr == pnr)).first()
    if not booking:
        raise HTTPException(status_code=404, detail="PNR not found")
    if booking.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not allowed to view this booking")
    return booking


@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel_ticket(
    booking_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    with seat_lock:
        booking = session.get(Booking, booking_id)
        if not booking:
            raise HTTPException(status_code=404, detail="Booking not found")
        if booking.user_id != current_user.id and current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Not allowed to cancel this booking")

        stmt = (
            update(Booking)
            .where(Booking.id == booking_id)
            .where(Booking.status == "CONFIRMED")
            .values(status="CANCELLED", payment_status="REFUNDED")
        )
        result = session.exec(stmt)
        if result.rowcount == 0:
            raise HTTPException(status_code=400, detail="Ticket already cancelled")

        session.exec(
            update(Train)
            .where(Train.id == booking.train_id)
            .values(available_seats=Train.available_seats + booking.seats_booked)
        )
        session.commit()
        session.refresh(booking)
        if booking.train:
            session.refresh(booking.train)
        return booking
