# django_clerk

Django backend service for LCR-related endpoints.

## Quick start (Windows + Dev Container)

### 1) Prerequisites

- Docker Desktop (with WSL2 backend enabled)
- VS Code
- VS Code extension: Dev Containers (`ms-vscode-remote.remote-containers`)

### 2) Clone and open

```bash
git clone https://github.com/DeeeeLAN/django_clerk.git
cd django_clerk
```

Open this folder in VS Code.

### 3) Rebuild in container

Run:

- `Dev Containers: Rebuild and Reopen in Container`

The container uses `uv` and will run dependency sync automatically.

### 4) Start services

From the repo root inside the container:

```bash
docker compose up -d
```

### 5) Run Django migrations

```bash
docker compose exec backend python manage.py migrate
```

### 6) Run the app

```bash
docker compose exec backend python manage.py runserver 0.0.0.0:8000
```

App URL: http://localhost:8780

## Dependency workflow (`uv`)

From `backend/`:

```bash
uv lock
uv export --frozen --all-groups --format requirements.txt --no-hashes --output-file requirements.txt
```

If you only need to refresh the environment:

```bash
uv sync --all-groups
```

## Helpful commands

From repo root:

```bash
make build    # lock + export deps, build image, start compose
make sync     # run sync_from_lcr management command in backend container
```
