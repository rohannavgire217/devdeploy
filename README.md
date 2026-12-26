# devdeploy

[![CI](https://github.com/rohannavgire217/devdeploy/actions/workflows/ci.yml/badge.svg)](https://github.com/rohannavgire217/devdeploy/actions/workflows/ci.yml)

A tiny Flask notes app backed by PostgreSQL. Run the app and database together with Docker Compose; PostgreSQL stores notes in a named volume so they remain available after containers stop.

## Routes

| Method | Path | Response |
| --- | --- | --- |
| `GET` | `/` | `{"message":"Welcome to devdeploy"}` |
| `GET` | `/notes` | A JSON list of notes, each with an `id` and `content` |
| `POST` | `/notes` | Creates a note from `{"content":"..."}` and returns it with status `201` |
| `GET` | `/health` | `{"status":"ok"}` |

`POST /notes` requires a non-empty string in `content`; invalid or missing content returns `400` with a JSON error.

## Checks

Run the test suite and linter from this directory after installing the development dependencies:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
ruff check .
```

GitHub Actions runs these checks and builds the Docker image on every push and pull request.

## Run with Docker Compose

From this directory, create a local `.env` file from the example and start both services:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

The `app` service builds the Flask image from the `Dockerfile` and connects to the `db` service using its Compose service name. The `db` service runs the official PostgreSQL image, checks readiness with `pg_isready`, and stores its data in the `postgres_data` named volume. The app also retries its database connection during startup.

Create and list notes from another PowerShell window:

```powershell
curl.exe -X POST http://localhost:8000/notes -H "Content-Type: application/json" --data-binary '{"content":"My first note"}'
curl.exe http://localhost:8000/notes
```

Stop the services, then start them again to confirm notes persist:

```powershell
docker compose down
docker compose up --build
```

The `.env` file is gitignored and holds the local PostgreSQL password; commit `.env.example`, not `.env`. `docker compose down` keeps the database volume. Avoid `docker compose down -v` unless you want to delete all saved notes. Use `docker compose logs app` to inspect app startup errors.

To run Flask directly instead, install `requirements.txt` and set `DATABASE_URL` to a reachable PostgreSQL database before starting `python app.py`.

## Git and GitHub

Create a Git repository, commit changes in small steps with clear messages, then create a public repository on GitHub and push it. For an initial push:

```powershell
git init
git add .
git commit -m "Add Flask notes app"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/devdeploy.git
git push -u origin main
```

Replace the remote URL with the public GitHub repository you created. To meet the weekly goal of four meaningful commits, make commits as you complete separate steps rather than splitting one finished change into artificial commits.
