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

For a non-local deployment, set `VITE_API_URL` to the API's browser-accessible
URL and `FRONTEND_URL` to the frontend's browser-accessible origin. Vite embeds
`VITE_API_URL` during the frontend image build, so rebuild after changing it:

```sh
docker compose up --build
```

Stop the services with `docker compose down`. Add `-v` only when you intend to
remove the persisted PostgreSQL data.
