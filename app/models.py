from datetime import datetime, date, timezone
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    email: str = Field(unique=True, index=True)
    password_hash: str
    role: str = Field(default="user")  # "user" or "admin"

    bookings: List["Booking"] = Relationship(back_populates="user")


class Station(SQLModel, table=True):
    __tablename__ = "stations"

    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(unique=True, index=True)
    name: str = Field(index=True)
    city: str


class Train(SQLModel, table=True):
    __tablename__ = "trains"

    id: Optional[int] = Field(default=None, primary_key=True)
    train_number: str = Field(unique=True, index=True)
    name: str
    source: str = Field(index=True)
    destination: str = Field(index=True)
    departure_time: str = Field(default="06:00")
    arrival_time: str = Field(default="11:30")
    fare: float = Field(default=500.0)
    total_seats: int
    available_seats: int
    is_active: bool = Field(default=True)

    bookings: List["Booking"] = Relationship(back_populates="train")


class Booking(SQLModel, table=True):
    __tablename__ = "bookings"

    id: Optional[int] = Field(default=None, primary_key=True)
    pnr: str = Field(unique=True, index=True)
    user_id: int = Field(foreign_key="users.id")
    train_id: int = Field(foreign_key="trains.id")
    journey_date: date
    seats_booked: int = Field(default=1)
    total_fare: float
    payment_status: str = Field(default="PAID")       # PAID or REFUNDED
    status: str = Field(default="CONFIRMED")          # CONFIRMED or CANCELLED
    booked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    user: Optional[User] = Relationship(back_populates="bookings")
    train: Optional[Train] = Relationship(back_populates="bookings")


class RevokedToken(SQLModel, table=True):
    __tablename__ = "revoked_tokens"

    id: Optional[int] = Field(default=None, primary_key=True)
    jti: str = Field(unique=True, index=True)
    revoked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PasswordResetToken(SQLModel, table=True):
    __tablename__ = "password_reset_tokens"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    token_hash: str = Field(unique=True, index=True)
    expires_at: datetime
    used: bool = Field(default=False)
