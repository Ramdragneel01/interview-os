# Deployment

## Local

1. Copy `.env.example` to `.env`.
2. Run:

```bash
docker compose --env-file .env -f docker-compose.yml up --build
```

Backend: `http://localhost:8050`
Frontend: `http://localhost:8130`

## Production Compose

```bash
docker compose --env-file .env -f docker-compose.prod.yml up --build -d
```

## GitHub Actions

- `ci.yml`: backend tests, frontend build, compose checks
- `release.yml`: GHCR image publishing on tags
- `pages.yml`: frontend deployment to GitHub Pages
