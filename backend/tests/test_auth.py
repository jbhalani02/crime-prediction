"""Auth endpoint tests: public sign-up, login, validation, duplicate handling."""
from __future__ import annotations

import uuid

import pytest

from app.database import SessionLocal
from app.models import User


@pytest.fixture()
def temp_username():
    """A unique username that is removed from the DB after the test."""
    name = f"test_{uuid.uuid4().hex[:8]}"
    yield name
    db = SessionLocal()
    try:
        db.query(User).filter(User.username == name).delete()
        db.commit()
    finally:
        db.close()


def test_register_then_login(client, temp_username):
    reg = client.post("/api/auth/register", json={
        "username": temp_username, "full_name": "Test Person", "password": "secret123",
    })
    assert reg.status_code == 200, reg.text
    body = reg.json()
    assert body["access_token"] and body["role"] == "analyst"  # never admin
    assert body["username"] == temp_username

    # The new account can log in.
    login = client.post("/api/auth/login", json={
        "username": temp_username, "password": "secret123",
    })
    assert login.status_code == 200 and login.json()["full_name"] == "Test Person"


def test_register_duplicate_rejected(client, temp_username):
    payload = {"username": temp_username, "full_name": "Dup", "password": "secret123"}
    assert client.post("/api/auth/register", json=payload).status_code == 200
    assert client.post("/api/auth/register", json=payload).status_code == 409


def test_register_validation(client):
    short_pw = client.post("/api/auth/register", json={
        "username": "validname", "full_name": "X", "password": "123",
    })
    assert short_pw.status_code == 422
    short_user = client.post("/api/auth/register", json={
        "username": "ab", "full_name": "X", "password": "secret123",
    })
    assert short_user.status_code == 422


def test_login_wrong_password(client):
    assert client.post("/api/auth/login", json={
        "username": "admin", "password": "wrong-password",
    }).status_code == 401
