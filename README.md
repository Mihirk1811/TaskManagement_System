# FastAPI Task Project

## Run with Docker Compose

1. Copy `.env.example` to `.env`.
2. Set `database_password`, `secret_key`, and the SMTP settings in `.env`.
3. From the project root, run:

   ```sh
   docker compose up --build
   ```

Compose starts PostgreSQL, Redis, the FastAPI API, the Celery worker, and the
React frontend. Database migrations run before the API starts.

On first startup, the Ollama container downloads `llama3.2` automatically. The
download can take several minutes and is stored in the `ollama_data` Docker
volume, so it only needs to download once:

```sh
docker compose up --build
```

The API waits for Ollama and the model health check before starting. To verify
the model is available:

```sh
docker compose exec ollama ollama list
```

- Frontend: <http://localhost:5173>
- API: <http://localhost:8000>
- API docs: <http://localhost:8000/docs>

## Run locally without Docker

Start PostgreSQL and configure the required database, SMTP, and authentication
settings in `.env`. Then, in one terminal at the project root, run:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade heads
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

To create the local super-admin account, add `TASK_MANAGER_EMAIL` and
`TASK_MANAGER_PASSWORD` to the project-root `.env` file, then run this once:

```powershell
.\.venv\Scripts\python.exe -m app.bootstrap_manager
```

Sign in with that email and password; super-admin accounts are redirected to
`/admin`. The command creates the account if needed, or promotes and resets the
password of an existing account with the same email. Do not run it on every
startup unless you intend to reset that password.

In a second terminal, start the frontend:

```powershell
npm --prefix Frontend run dev
```

Open <http://localhost:5173>. The frontend's local API default uses
`http://127.0.0.1:8000` to avoid `localhost` resolving to IPv6 when the API
only listens on IPv4. Set `VITE_API_URL` if your API runs at a different URL.

## Paginated list endpoints

The task and user list endpoints accept one-based `page` and `page_size`
query parameters. The default page size is 20 and the maximum is 100. Responses
include `items`, `total`, `page`, `page_size`, and `total_pages`. Task list
responses also include overall completed and in-progress counts.

The task list supports `scope=assigned_to_me`, `scope=assigned_by_me`,
`scope=dashboard_mine`, and `scope=dashboard_team`; the default is `scope=all`.
`dashboard_mine` includes personal unassigned tasks owned by the current user
and tasks assigned to that user.

Tasks accept `priority=low`, `priority=medium`, or `priority=high`; omitted
priorities default to `medium`. Apply the Alembic migration before deploying the
updated API. The Docker startup command runs migrations automatically; if a
deployment overrides that command, run `alembic upgrade head` as a pre-deploy
step.

For Render Docker services, leave the Docker Command unset to use the Dockerfile
startup command. It runs migrations before starting the API and binds to
Render's `PORT` (defaulting to 8000 for local Docker).

For a non-local deployment, set `VITE_API_URL` to the API's browser-accessible
URL and `FRONTEND_URL` to the frontend's browser-accessible origin. Vite embeds
`VITE_API_URL` during the frontend image build, so rebuild after changing it:

```sh
docker compose up --build
```

For a public deployment, store `TASK_MANAGER_EMAIL` and
`TASK_MANAGER_PASSWORD` as backend secrets, apply migrations, then run
`python -m app.bootstrap_manager` once in the API environment (for Compose:
`docker compose exec api python -m app.bootstrap_manager`). Never put these
credentials in frontend `VITE_*` variables or distribute them in `.env`.

Stop the services with `docker compose down`. Add `-v` only when you intend to
remove the persisted PostgreSQL data.

## Run tests

Set `TEST_DATABASE_URL` to a PostgreSQL test database URL, then run
`python -m pytest`. Tests create a temporary schema and drop it afterward, so
use a local or dedicated test database, never the production database.
