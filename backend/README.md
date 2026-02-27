## Dependency management

This project uses [`uv`](https://docs.astral.sh/uv/) (not Poetry).

### Local development

From `backend/`:

```bash
uv sync --all-groups
uv run python django_clerk/manage.py runserver 0.0.0.0:8000
```

When dependencies change:

```bash
uv lock
uv export --frozen --all-groups --format requirements.txt --no-hashes --output-file requirements.txt
```

### Docker image build flow

The Docker build uses `uv.lock` to export `requirements.txt` in the `deps` stage,
then installs those requirements in the runtime image for compatibility.

## Dev Container

The dev container is configured to be Windows-friendly:

- Uses `uv` feature directly.
- Creates a project-local `.venv` at `/app/backend/.venv`.
- Stores virtualenv and uv cache on named Docker volumes for better bind-mount performance.
- Sets `UV_LINK_MODE=copy` to avoid cross-filesystem link issues.

Open the repository in VS Code and run **Dev Containers: Rebuild and Reopen in Container**.
