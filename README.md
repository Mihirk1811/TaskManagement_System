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

- Frontend: <http://localhost:5173>
- API: <http://localhost:8000>
- API docs: <http://localhost:8000/docs>

## Paginated list endpoints

The task and user list endpoints accept one-based `page` and `page_size`
query parameters. The default page size is 20 and the maximum is 100. Responses
include `items`, `total`, `page`, `page_size`, and `total_pages`. Task list
responses also include overall completed and in-progress counts.

The task list supports `scope=assigned_to_me`, `scope=assigned_by_me`,
`scope=dashboard_mine`, and `scope=dashboard_team`; the default is `scope=all`.

For a non-local deployment, set `VITE_API_URL` to the API's browser-accessible
URL and `FRONTEND_URL` to the frontend's browser-accessible origin. Vite embeds
`VITE_API_URL` during the frontend image build, so rebuild after changing it:

```sh
docker compose up --build
```

Stop the services with `docker compose down`. Add `-v` only when you intend to
remove the persisted PostgreSQL data.

## Run tests

Set `TEST_DATABASE_URL` to a PostgreSQL test database URL, then run
`python -m pytest`. Tests create a temporary schema and drop it afterward, so
use a local or dedicated test database, never the production database.
