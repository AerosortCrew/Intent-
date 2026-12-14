# INTENT — Cloudflare deployment (quick prototype)

## Important architecture note

The current repository is a FastAPI + SQLAlchemy + SQLite application. Deploying only `frontend/` to Cloudflare Pages publishes the interface, but it does **not** publish the Python API. Login, projects, workspace generation, chat, and memory need the API.

Cloudflare Workers supports Python Workers and FastAPI, but the current backend also assumes a local SQLite file and uses several Python dependencies. Do not point a Pages deployment at the frontend and call it a fully working deployment.

## Quick visual preview: Cloudflare Pages

1. Open https://dash.cloudflare.com/
2. Go to **Workers & Pages** → **Create** → **Pages** → **Connect to Git**.
3. Select the GitHub repository `AerosortCrew/Intent-`.
4. Use these settings:
   - Production branch: `main`
   - Framework preset: `None`
   - Root directory: `frontend`
   - Build command: leave blank
   - Build output directory: `/`
5. Save and deploy.

This produces a public **frontend preview only**. API-dependent features will not work until a compatible backend is deployed and the frontend API base URL is configured.

## Full application path

Cloudflare's Python Workers support FastAPI. The official guide is:
https://developers.cloudflare.com/workers/languages/python/packages/fastapi/

Before deploying the existing backend as a Worker, migrate persistent storage away from the local SQLite file to a supported managed database (for example, Cloudflare D1 with an appropriate data-access layer), then verify package compatibility and configure secrets in the Cloudflare dashboard. Never commit API keys or secret values to GitHub.

## Current project paths

- Frontend: `frontend/index.html`
- FastAPI app: `backend/main.py`
- SQLAlchemy models: `backend/database/models.py`
- SQLite configuration: `backend/database/database.py`
