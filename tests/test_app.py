from unittest.mock import MagicMock

import pytest

import app as notes_app


@pytest.fixture
def client():
    return notes_app.app.test_client()


def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_create_note_returns_created_note(client, monkeypatch):
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.execute.return_value.fetchone.return_value = {
        "id": 1,
        "content": "Test note",
    }
    monkeypatch.setattr(notes_app, "connect_to_database", lambda: connection)

    response = client.post("/notes", json={"content": "  Test note  "})

    assert response.status_code == 201
    assert response.get_json() == {"id": 1, "content": "Test note"}


def test_create_note_rejects_empty_content(client):
    response = client.post("/notes", json={"content": "   "})

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "A non-empty 'content' string is required"
    }


@pytest.mark.parametrize("payload", [None, {}, {"content": 123}])
def test_create_note_rejects_invalid_payload(client, payload):
    response = client.post("/notes", json=payload)

    assert response.status_code == 400
    assert response.get_json() == {
        "error": "A non-empty 'content' string is required"
    }
