from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine, select
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import get_session
from app.models import PasswordResetToken, User
from app.auth import hash_token


@pytest.fixture(name="engine")
def engine_fixture():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture(name="client")
def client_fixture(engine):
    def get_session_override():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_session_override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def get_auth_headers(client: TestClient, name: str, email: str, password: str, role: str = "user"):
    client.post(
        "/auth/register",
        json={"name": name, "email": email, "password": password, "role": role},
    )
    res = client.post("/auth/login", data={"username": email, "password": password})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_user_signup_and_login(client: TestClient):
    headers = get_auth_headers(client, "Ujjwal", "ujjwal@example.com", "pass1234")
    res = client.get("/auth/me", headers=headers)
    assert res.status_code == 200
    assert res.json()["email"] == "ujjwal@example.com"


def test_unauthorized_and_forbidden_access(client: TestClient):
    get_auth_headers(client, "User1", "u1@example.com", "pass1234")

    bad_login = client.post("/auth/login", data={"username": "u1@example.com", "password": "wrong"})
    assert bad_login.status_code == 401

    assert client.get("/auth/me").status_code == 401

    user_headers = get_auth_headers(client, "User2", "u2@example.com", "pass1234", role="user")
    res = client.post(
        "/trains/",
        json={
            "train_number": "12034",
            "name": "Kanpur Shatabdi",
            "source": "New Delhi",
            "destination": "Kanpur",
            "fare": 850.0,
            "total_seats": 50,
        },
        headers=user_headers,
    )
    assert res.status_code == 403


def test_logout_revokes_token(client: TestClient):
    headers = get_auth_headers(client, "TestUser", "logout@example.com", "pass1234")
    assert client.get("/auth/me", headers=headers).status_code == 200

    client.post("/auth/logout", headers=headers)
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_forgot_and_reset_password(client: TestClient, engine):
    get_auth_headers(client, "ResetUser", "reset@example.com", "oldpass123")

    assert client.post("/auth/forgot-password", json={"email": "reset@example.com"}).status_code == 200

    res = client.post(
        "/auth/reset-password",
        json={"email": "reset@example.com", "new_password": "newpass456"},
    )
    assert res.status_code == 200

    # reusing same reset token should fail
    reuse = client.post(
        "/auth/reset-password",
        json={"email": "reset@example.com", "new_password": "newpass789"},
    )
    assert reuse.status_code == 400

    # expired token check
    with Session(engine) as session:
        user = session.exec(select(User).where(User.email == "reset@example.com")).first()
        session.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token("old-token"),
                expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
                used=False,
            )
        )
        session.commit()

    expired = client.post(
        "/auth/reset-password",
        json={"reset_code": "old-token", "new_password": "newpass000"},
    )
    assert expired.status_code == 400


def test_admin_train_and_search(client: TestClient):
    admin = get_auth_headers(client, "Admin", "admin@example.com", "admin123", role="admin")

    assert client.post("/trains/stations", json={"code": "NDLS", "name": "New Delhi", "city": "Delhi"}, headers=admin).status_code == 201

    res = client.post(
        "/trains/",
        json={
            "train_number": "12034",
            "name": "Kanpur Shatabdi Express",
            "source": "New Delhi",
            "destination": "Kanpur",
            "departure_time": "06:10",
            "arrival_time": "11:20",
            "fare": 850.0,
            "total_seats": 100,
        },
        headers=admin,
    )
    assert res.status_code == 201
    train_id = res.json()["id"]

    search = client.get("/trains/", params={"source": "New Delhi", "destination": "Kanpur", "journey_date": "2026-12-15"})
    assert len(search.json()) == 1

    assert client.patch(f"/trains/{train_id}/deactivate", headers=admin).json()["is_active"] is False
    assert len(client.get("/trains/", params={"source": "New Delhi", "destination": "Kanpur"}).json()) == 0


def test_booking_and_cancellation(client: TestClient):
    admin = get_auth_headers(client, "Admin", "admin2@example.com", "admin123", role="admin")
    user1 = get_auth_headers(client, "Alice", "alice@example.com", "pass1234")
    user2 = get_auth_headers(client, "Bob", "bob@example.com", "pass1234")

    train_id = client.post(
        "/trains/",
        json={
            "train_number": "12452",
            "name": "Shram Shakti Express",
            "source": "New Delhi",
            "destination": "Kanpur",
            "fare": 600.0,
            "total_seats": 3,
        },
        headers=admin,
    ).json()["id"]

    book = client.post(
        "/bookings/",
        json={"train_id": train_id, "journey_date": "2026-12-20", "seats": 2},
        headers=user1,
    )
    assert book.status_code == 201
    booking_id = book.json()["id"]
    pnr = book.json()["pnr"]

    # overbooking check
    overbook = client.post(
        "/bookings/",
        json={"train_id": train_id, "journey_date": "2026-12-20", "seats": 2},
        headers=user2,
    )
    assert overbook.status_code == 400

    # other user cannot view or cancel
    assert client.get(f"/bookings/pnr/{pnr}", headers=user2).status_code == 403
    assert client.post(f"/bookings/{booking_id}/cancel", headers=user2).status_code == 403

    # cancel ticket and check seat count
    cancel = client.post(f"/bookings/{booking_id}/cancel", headers=user1)
    assert cancel.status_code == 200
    assert cancel.json()["train"]["available_seats"] == 3

    # duplicate cancel should fail
    assert client.post(f"/bookings/{booking_id}/cancel", headers=user1).status_code == 400


def test_concurrent_booking_last_seat(client: TestClient):
    admin = get_auth_headers(client, "Admin3", "admin3@example.com", "admin123", role="admin")
    u1 = get_auth_headers(client, "U1", "c1@example.com", "pass1234")
    u2 = get_auth_headers(client, "U2", "c2@example.com", "pass1234")

    train_id = client.post(
        "/trains/",
        json={
            "train_number": "22436",
            "name": "Vande Bharat",
            "source": "New Delhi",
            "destination": "Kanpur",
            "fare": 1150.0,
            "total_seats": 1,
        },
        headers=admin,
    ).json()["id"]

    def book_seat(headers):
        return client.post(
            "/bookings/",
            json={"train_id": train_id, "journey_date": "2026-12-25", "seats": 1},
            headers=headers,
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(book_seat, u1)
        f2 = pool.submit(book_seat, u2)
        results = sorted([f1.result(), f2.result()])

    assert results == [201, 400]
