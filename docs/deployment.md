# Production deployment

The existing FastAPI backend needs a full CPython runtime, PostgreSQL access,
and persistent local storage for uploaded resumes. Deploy it as a Railway
Python service; keep the frontend Worker on Cloudflare and proxy `/api/*` to
Railway. This preserves the existing SQLAlchemy, LangGraph, embedding, OAuth,
and resume-upload code without trying to run native ML packages in Workers.

## 1. Deploy the backend to Railway

1. Create a Railway project from this repository and add a service for the
   repository.
2. Set the service **Root Directory** to `/backend`. In the service's
   Variables, set `RAILPACK_INSTALL_CMD` to
   `python -m pip install -r requirements-deploy.txt`. This uses the complete
   deployment manifest; the existing `requirements.txt` is not complete for
   this app.
   Railway currently does not enable config-as-code for newly created services,
   so enter the start and health-check commands in the service settings:

   - Start command:
     `alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health-check path: `/health`

   The start command applies pending migrations before launching the API.
3. Attach a Railway PostgreSQL service, or use an existing reachable
   PostgreSQL database. For a Railway PostgreSQL service named `Postgres`, set
   the backend service's `DATABASE_URL` to
   `${{Postgres.DATABASE_URL}}`; otherwise use the database connection URL.
   The backend normalizes `postgres://` and `postgresql://` URLs to
   SQLAlchemy's async psycopg dialect.
4. Add the environment variables listed in [`../backend/.env.example`](../backend/.env.example).
   Set `FRONTEND_URL` to the exact public Cloudflare frontend origin, without a
   trailing slash. Set `GOOGLE_REDIRECT_URI` to
   `https://YOUR-FRONTEND-DOMAIN/api/v1/auth/candidate/google/callback` and add
   that exact URL to the Google OAuth client's authorized redirect URIs.
   Generate unique `JWT_SECRET_KEY` and `SESSION_SECRET_KEY` values; do not
   reuse the example values or commit real credentials.
5. Add a Railway volume mounted at `/app/uploads`. Resume files are written to
   this directory; without a persistent volume, uploaded resumes are lost when
   the service is redeployed or restarted.
6. Generate a public domain for the backend service. Deploy and wait for the
   `/health` check to pass. The start command runs `alembic upgrade head`
   before starting the API.

The database migrations enable the PostgreSQL `vector` extension. Ensure the
chosen PostgreSQL provider permits creating that extension.

## 2. Connect the Cloudflare Worker

The existing Worker keeps serving the frontend assets. Its `/api` and `/api/*`
routes now proxy requests to the configured backend origin, including query
strings and authentication headers. Redirects are returned to the browser
instead of being followed inside the Worker, which is required for Google
OAuth.

1. After creating the Railway public domain, configure `API_ORIGIN` on the
   existing Worker. From the repository root, run
   `npx --yes wrangler@latest secret put API_ORIGIN --config wrangler.jsonc`
   and enter the Railway origin when prompted, for example
   `https://skillfit-api-production.up.railway.app` (no trailing slash or path).
   You can instead add it under the Worker's **Settings → Variables and
   Secrets**. This origin is not a backend credential; the secret binding keeps
   it available without placing it in the frontend bundle or Wrangler config.
2. Build the frontend with a same-origin API base and deploy the existing
   Worker configuration:

   ```powershell
   npm --prefix frontend ci
   $env:VITE_API_URL = "/api/v1"
   npm --prefix frontend run build
   npx --yes wrangler@latest deploy --config wrangler.jsonc
   Remove-Item Env:VITE_API_URL
   ```

   `API_ORIGIN` must be configured before deploying the Worker. The existing
   `wrangler.jsonc` still targets the same frontend
   Worker and `frontend/dist`; it is not replaced with a backend Worker.

## 3. Verify

- `https://YOUR-RAILWAY-DOMAIN/health` should return `{"status":"ok"}`.
- `https://YOUR-FRONTEND-DOMAIN/api/v1/auth/admin/signup-availability` should
  return HTTP 200 with the admin signup-availability response.
- Confirm Google OAuth uses the callback URL above and lands back on
  `/auth/google/callback`.
- Upload a test resume, redeploy the backend, and verify the resume remains
  available.

The API requires valid PostgreSQL, Groq, and Google OAuth credentials before
startup. SMTP settings are optional. Keep all secrets in Railway variables,
not in the repository or Cloudflare frontend build variables.
