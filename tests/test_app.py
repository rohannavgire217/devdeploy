import logging
import sys
from types import ModuleType
from unittest.mock import MagicMock

import pytest

import app as notes_app


class FakeDatabaseError(Exception):
    pass


def install_fake_psycopg(monkeypatch):
    psycopg = ModuleType("psycopg")
    psycopg.Error = FakeDatabaseError
    monkeypatch.setitem(sys.modules, "psycopg", psycopg)


@pytest.fixture
def client():
    return notes_app.app.test_client()


def test_health_returns_ok_when_database_is_available(client, monkeypatch):
    install_fake_psycopg(monkeypatch)
    connection = MagicMock()
    connection.__enter__.return_value = connection
    monkeypatch.setattr(notes_app, "connect_to_database", lambda: connection)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
    connection.execute.assert_called_once_with("SELECT 1")


@pytest.mark.parametrize("error_type", [RuntimeError, FakeDatabaseError])
def test_health_returns_service_unavailable_when_database_is_down(
    client, monkeypatch, caplog, error_type
):
    install_fake_psycopg(monkeypatch)

    def fail_to_connect():
        raise error_type("database unavailable")

    monkeypatch.setattr(notes_app, "connect_to_database", fail_to_connect)

    with caplog.at_level(logging.WARNING, logger=notes_app.app.logger.name):
        response = client.get("/health")

    assert response.status_code == 503
    assert response.get_json() == {
        "status": "error",
        "database": "unavailable",
    }
    assert "database unavailable" not in caplog.text


def test_request_is_logged_with_method_path_status_and_duration(client, caplog):
    with caplog.at_level(logging.INFO, logger=notes_app.app.logger.name):
        response = client.get("/")

    assert response.status_code == 200
    assert any(
        "request method=GET path=/ status=200 duration_ms=" in record.message
        for record in caplog.records
    )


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
