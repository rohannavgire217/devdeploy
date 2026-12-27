import os
import time

from flask import Flask, g, jsonify, request

app = Flask(__name__)
DATABASE_URL = os.environ.get("DATABASE_URL")
DATABASE_RETRY_ATTEMPTS = 10
DATABASE_RETRY_DELAY_SECONDS = 2


def connect_to_database():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL must be set")
    import psycopg
    from psycopg.rows import dict_row

    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def initialize_database():
    import psycopg

    for attempt in range(1, DATABASE_RETRY_ATTEMPTS + 1):
        try:
            with connect_to_database() as connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS notes (
                        id BIGSERIAL PRIMARY KEY,
                        content TEXT NOT NULL
                    )
                    """
                )
            return
        except psycopg.OperationalError:
            if attempt == DATABASE_RETRY_ATTEMPTS:
                raise
            app.logger.warning(
                "Database is not ready (attempt %s/%s); retrying in %s seconds",
                attempt,
                DATABASE_RETRY_ATTEMPTS,
                DATABASE_RETRY_DELAY_SECONDS,
            )
            time.sleep(DATABASE_RETRY_DELAY_SECONDS)


@app.before_request
def start_request_timer():
    g.request_started_at = time.perf_counter()


@app.after_request
def log_request(response):
    duration_ms = (time.perf_counter() - g.request_started_at) * 1000
    app.logger.info(
        "request method=%s path=%s status=%s duration_ms=%.2f",
        request.method,
        request.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.get("/")
def home():
    return jsonify(message="Welcome to devdeploy")


@app.get("/notes")
def get_notes():
    with connect_to_database() as connection:
        notes = connection.execute(
            "SELECT id, content FROM notes ORDER BY id"
        ).fetchall()
    return jsonify(notes)


@app.post("/notes")
def create_note():
    body = request.get_json(silent=True)
    content = body.get("content") if isinstance(body, dict) else None
    if not isinstance(content, str) or not content.strip():
        return jsonify(error="A non-empty 'content' string is required"), 400

    with connect_to_database() as connection:
        note = connection.execute(
            "INSERT INTO notes (content) VALUES (%s) RETURNING id, content",
            (content.strip(),),
        ).fetchone()
    return jsonify(note), 201


@app.get("/health")
def health():
    try:
        import psycopg
    except ImportError as error:
        app.logger.warning(
            "Database health check failed (%s)", type(error).__name__
        )
        return jsonify(status="error", database="unavailable"), 503

    try:
        with connect_to_database() as connection:
            connection.execute("SELECT 1")
    except (RuntimeError, psycopg.Error) as error:
        app.logger.warning(
            "Database health check failed (%s)", type(error).__name__
        )
        return jsonify(status="error", database="unavailable"), 503
    return jsonify(status="ok")


if __name__ == "__main__":
    initialize_database()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
