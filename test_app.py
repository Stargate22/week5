
"""Automated tests for Jungle Chat."""

import json

import pytest
import requests

import app as app_module
import db


class FakeOllamaResponse:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def raise_for_status(self):
        pass

    def iter_lines(self):
        yield json.dumps(
            {"message": {"content": "Hello!"}, "done": True}
        ).encode()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("DB_NAME", raising=False)
    db._memory.clear()
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Jungle Chat" in response.data
    assert b'id="chat-form"' in response.data


def test_subpath(client):
    response = client.get(
        "/", headers={"X-Forwarded-Prefix": "/viikko5"}
    )
    assert b"/viikko5/static/style.css" in response.data
    assert b"/viikko5/static/app.js" in response.data
    assert b'data-base="/viikko5"' in response.data


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.data.decode().strip() == app_module.REVISION


def test_empty_message(client):
    response = client.post(
        "/api/chat",
        json={"session_id": "test-session-1", "message": ""},
    )
    assert response.status_code == 400


def test_invalid_session(client):
    response = client.post(
        "/api/chat",
        json={"session_id": "../invalid", "message": "Hello"},
    )
    assert response.status_code == 400


def test_long_message(client):
    response = client.post(
        "/api/chat",
        json={"session_id": "test-session-1", "message": "x" * 2001},
    )
    assert response.status_code == 400


def test_chat_reply(client, monkeypatch):
    def fake_post(url, **kwargs):
        return FakeOllamaResponse()

    monkeypatch.setattr(app_module.requests, "post", fake_post)

    response = client.post(
        "/api/chat",
        json={"session_id": "test-session-1", "message": "Hello"},
    )

    assert response.status_code == 200
    assert b"Hello!" in response.data

    history = db.get_history("test-session-1")

    assert history == [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hello!"},
    ]


def test_history(client):
    db.save_message("test-session-1", "user", "Hello")

    response = client.get("/api/history/test-session-1")

    assert response.status_code == 200
    assert response.get_json() == [
        {"role": "user", "content": "Hello"}
    ]


def test_separate_sessions(client):
    db.save_message("test-session-1", "user", "Hello")

    response = client.get("/api/history/test-session-2")

    assert response.status_code == 200
    assert response.get_json() == []


def test_ollama_error(client, monkeypatch):
    def fake_post(url, **kwargs):
        raise requests.ConnectionError("Connection failed")

    monkeypatch.setattr(app_module.requests, "post", fake_post)

    response = client.post(
        "/api/chat",
        json={"session_id": "test-session-1", "message": "Hello"},
    )

    assert b"The model did not respond" in response.data


def test_database_error(client, monkeypatch):
    def broken_save(*args, **kwargs):
        raise db.DatabaseError("Database unavailable")

    monkeypatch.setattr(db, "save_message", broken_save)

    response = client.post(
        "/api/chat",
        json={"session_id": "test-session-1", "message": "Hello"},
    )

    assert response.status_code == 503

def test_documentation_page(client):
    response = client.get("/documentation")
    assert response.status_code == 200
    assert b"Project Documentation" in response.data
