# FormFlow

A three-tier form application, containerised and deployed by a CI/CD pipeline.
Capstone Project 1 for the TechCrush Cloud & DevOps Bootcamp, Group 5.

**Live:** http://13.62.42.190 (port 80 only)

---

## What it does

A visitor opens the page, types a name, an email and a message, and presses Send.
The message is stored in PostgreSQL and appears under "Latest messages".
The footer shows which frontend version and which backend version answered the request.

## Architecture

```
visitor
   |
   | port 80 (the only published port)
   v
frontend  (nginx)          frontend_net
   |
   | /api proxy
   v
backend   (Flask + gunicorn)   frontend_net + backend_net
   |
   | 5432, internal only
   v
db        (PostgreSQL 16)   backend_net (internal, no internet route)
```

| Tier | Image | Port | Reachable by |
|---|---|---|---|
| frontend | `markouwasola/formflow-frontend` | 80 | anyone |
| backend | `markouwasola/formflow-backend` | 5000, not published | the frontend only |
| db | `postgres:16-alpine` | 5432, not published | the backend only |

## Files

| Path | What it is |
|---|---|
| `docker-compose.yml` | Local development: builds both images, tags them `local-dev` |
| `docker-compose.prod.yml` | Production: pulls tagged images, no build |
| `backend/` | Flask app, `Dockerfile`, `requirements.txt` |
| `frontend/` | nginx config, `index.html`, `Dockerfile` |
| `deploy/` | `deploy.sh`, `rollback.sh`, `make-env.sh`, `env-sync.sh`, `vm-setup.sh` |
| `.github/workflows/ci-cd.yml` | Build, test, push, deploy, verify |
| `.github/workflows/rollback.yml` | Manual rollback to a chosen tag |
| `docs/design-worksheet.md` | Phase 0 design decisions |
| `docs/daily-log.md` | Build log, task by task |
| `docs/incident-report.md` | Incident write-up and design reflection |
| `docs/Screenshots/` | Evidence |

## Run it locally

```bash
cp .env.example .env     # then fill in DOCKERHUB_USER and DB_PASSWORD
docker compose up --build -d
docker compose ps
```

Open http://localhost. Check the API:

```bash
curl http://localhost/api/health
curl http://localhost/api/version
```

`/api/health` should return `{"database":"up","status":"ok","version":"local-dev"}`.
Port 5000 must **fail** from outside: the backend has no published port.

Stop it without losing data:

```bash
docker compose down          # keeps the db_data volume
docker compose down -v       # deletes the data too
```

## Versioning

Every image is tagged with the commit it was built from:

```
markouwasola/formflow-backend:sha-65fc048
markouwasola/formflow-frontend:sha-65fc048
```

The version is a Docker build argument (`ARG APP_VERSION`), so it is baked into the
image. The frontend writes it to `/version.txt`; the backend keeps it in an
environment variable. `latest` is never used.

Four ways to see which version is live:

1. The footer on the page
2. `GET /api/version`
3. `GET /version.txt`
4. `docker compose ps` on the server

## Deploy

On the server, in `/opt/formflow`:

```bash
./deploy.sh sha-65fc048          # pull, swap the tag, health-check, roll back on failure
./rollback.sh                    # back to previous_tag
./rollback.sh sha-1a2b3c4        # back to a named tag
```

`deploy.sh` only reports success when `/api/version` returns **the tag it just
deployed**. Every attempt is appended to `deploy-history.log`.

## Pipeline

`.github/workflows/ci-cd.yml` runs on every push to `main`:

1. **Build, test, push** — checks the seven secrets exist, derives the tag from the commit, builds both images, starts the whole stack on the runner with a throwaway password, runs smoke tests, tears it down, then pushes to Docker Hub. Push only happens if the tests pass.
2. **Deploy** — opens SSH with a pinned host fingerprint, copies the deploy scripts, verifies the `DB_PASSWORD` secret matches the server's `.env`, deploys, then checks the public address from outside. If the public check fails, it rolls back automatically.

`rollback.yml` is manual: Actions, Rollback, Run workflow, optional tag.

### Required secrets

`DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `VM_HOST`, `VM_USER`,
`VM_SSH_PRIVATE_KEY`, `VM_HOST_FINGERPRINT`, `DB_PASSWORD`.

They must be saved under **Settings > Secrets and variables > Actions**, on the
**Secrets** tab, as **repository** secrets. Three neighbouring pages look almost
identical and the workflow cannot see anything saved there:

| Page | Why the workflow cannot see it |
|---|---|
| Variables tab | read as `vars.NAME`, not `secrets.NAME` |
| Codespaces secrets | belong to Codespaces, not to Actions |
| Environment secrets | only visible to a job that declares that environment |

If a run stops at step 3 with `Missing GitHub Actions secrets`, check the address
of the page you used. It must contain `/settings/secrets/actions`, and the list of
saved names should be visible on that page after you add each one.

## Known weaknesses

These are recorded on purpose, because a system you cannot criticise is a system
you do not understand.

1. **Port 22 is open to `0.0.0.0/0`.** GitHub's runner addresses are not fixed, so the rule is broad. The correct fix is a bastion host or AWS Systems Manager Session Manager.
2. **No TLS and no load balancer.** The brief requires port 80 only. HTTPS would need a domain and a certificate.
3. **Brief downtime on deploy.** The containers restart, so there is a gap of a few seconds. Zero-downtime is Project 2's subject, not Project 1's.
4. **One server, one database, no backup beyond the volume.** If the instance is lost, the data in `db_data` is lost with it.

## Teardown

```bash
aws ec2 terminate-instances --instance-ids i-06f290ebf713401ab
aws ec2 release-address --public-ip 13.62.42.190
aws ec2 delete-security-group --group-name formflow-sg
aws ec2 delete-key-pair --key-name formflow-key
```
