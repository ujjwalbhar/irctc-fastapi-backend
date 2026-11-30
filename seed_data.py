from datetime import date
from sqlmodel import Session, select
from app.database import engine, create_db_and_tables
from app.models import User, Station, Train, Booking
from app.auth import hash_password


def seed_sample_data():
    create_db_and_tables()
    with Session(engine) as session:
        if session.exec(select(Station)).first():
            print("Sample data already exists.")
            return

        # 1. Sample Admin & Passenger Accounts
        admin = User(
            name="RailConnect Admin",
            email="admin@railconnect.com",
            password_hash=hash_password("admin123"),
            role="admin",
        )
        passenger = User(
            name="Ujjwal Bhardwaj",
            email="passenger@railconnect.com",
            password_hash=hash_password("passenger123"),
            role="user",
        )
        session.add_all([admin, passenger])
        session.commit()
        session.refresh(passenger)

        # 2. Fictional / Sample Stations
        stations = [
            Station(code="NDLS", name="New Delhi Railway Station", city="New Delhi"),
            Station(code="CNB", name="Kanpur Central", city="Kanpur"),
            Station(code="LKO", name="Lucknow Charbagh", city="Lucknow"),
            Station(code="BSB", name="Varanasi Junction", city="Varanasi"),
        ]
        session.add_all(stations)

        # 3. Fictional / Sample Trains
        t1 = Train(
            train_number="12034",
            name="Kanpur Shatabdi Express",
            source="New Delhi",
            destination="Kanpur",
            departure_time="06:10",
            arrival_time="11:20",
            fare=850.0,
            total_seats=120,
            available_seats=118,
            is_active=True,
        )
        t2 = Train(
            train_number="22436",
            name="Vande Bharat Express",
            source="New Delhi",
            destination="Varanasi",
            departure_time="06:00",
            arrival_time="14:00",
            fare=1750.0,
            total_seats=100,
            available_seats=100,
            is_active=True,
        )
        session.add_all([t1, t2])
        session.commit()
        session.refresh(t1)

        # 4. Sample Booking
        booking = Booking(
            pnr="8492017465",
            user_id=passenger.id,
            train_id=t1.id,
            journey_date=date(2026, 12, 15),
            seats_booked=2,
            total_fare=1700.0,
            payment_status="PAID",
            status="CONFIRMED",
        )
        session.add(booking)
        session.commit()
        print("Seeded fictional sample railway data successfully!")


if __name__ == "__main__":
    seed_sample_data()
