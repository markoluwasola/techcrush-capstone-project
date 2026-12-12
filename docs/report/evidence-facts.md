# Facts, and the exact commands that produced them

Everything below was collected on **12 December 2026**, read-only. Nothing on AWS or on the server was created, changed or deleted, and no `git add`, `commit` or `push` was run.

Each claim in `FormFlow-Explanation.md` should map to a line here. Anything that could not be checked is listed at the end as UNVERIFIED.

---

## 1. Repository

```
cd "C:\Users\Mark S. Adebo\Documents\capstone-formflow-quicktill"
git log --oneline -n 30
git rev-parse --short=7 HEAD
git status --short
```

- HEAD = `7c58d8c` — "Docs: remove unused Azure infra scripts and completed capture checklist"
- Working tree clean at the time of collection.
- Recent history (newest first): `7c58d8c`, `7c9fddd`, `e0e27ac`, `16ebfb1`, `dadfa8e`, `e2f7310`, `6452e52`, `bb67aa1`, `65fc048`, `0226aeb`, `fd0a347`, `fc745d4`, `74b1d06` (merge), `c39088f`, `8832f0c`.
- The two tags in the report come from `65fc048` (commit "Day 3: consolidate all evidence screenshots into docs/Screenshots") and `dadfa8e` ("Docs: CI/CD task, rollback task, screenshot index and capture checklist").

File list confirming the tree in appendix 9.1:

```
git ls-files
```

44 tracked files, including `.github/workflows/ci-cd.yml`, `.github/workflows/rollback.yml`, the five `deploy\*.sh` scripts, both compose files, and 12 PNGs under `docs/Screenshots/`.

---

## 2. The live site, checked from a laptop

```
curl.exe -s -o NUL -w "GET / -> %{http_code}`n" --max-time 15 http://13.62.42.190/
curl.exe -s --max-time 15 http://13.62.42.190/api/version
curl.exe -s --max-time 15 http://13.62.42.190/version.txt
curl.exe -s --max-time 15 http://13.62.42.190/api/health
curl.exe -s -o NUL -w "%{http_code}" --max-time 8 http://13.62.42.190:5000/api/health
"curl exit code: $LASTEXITCODE"
```

Actual results:

| Check | Result |
|---|---|
| `GET /` | HTTP **200** |
| `GET /api/version` | `{"version":"sha-dadfa8e"}` |
| `GET /version.txt` | `sha-dadfa8e` |
| `GET /api/health` | `{"database":"up","status":"ok","version":"sha-dadfa8e"}` |
| `GET :5000/api/health` | HTTP code `000`, **curl exit code 28** (timed out — the firewall dropped the packet) |

`sha-dadfa8e` is therefore the version live as this document was written, and port 5000 does not answer from outside.

---

## 3. The server, four read-only commands

```
ssh -i "$env:USERPROFILE\.ssh\formflow-ec2.pem" ubuntu@13.62.42.190 \
  "cat /opt/formflow/deploy-history.log; echo '--- previous_tag ---'; cat /opt/formflow/previous_tag"
```

Actual output, verbatim:

```
2026-12-06T22:40:41Z DEPLOY sha-65fc048 OK by=ubuntu run=manual
2026-12-07T23:37:39Z DEPLOY sha-dadfa8e OK by=ubuntu run=manual
2026-12-07T23:37:51Z ROLLBACK sha-65fc048 OK by=ubuntu run=manual
2026-12-07T23:38:02Z DEPLOY sha-dadfa8e OK by=ubuntu run=manual
--- previous_tag ---
sha-65fc048
```

```
ssh ... "cd /opt/formflow && docker compose -f docker-compose.prod.yml ps"
```

```
NAME                  IMAGE                                        STATUS                PORTS
formflow-backend-1    markouwasola/formflow-backend:sha-dadfa8e    Up 4 days (healthy)   5000/tcp
formflow-db-1         postgres:16-alpine                           Up 5 days (healthy)   5432/tcp
formflow-frontend-1   markouwasola/formflow-frontend:sha-dadfa8e   Up 4 days             0.0.0.0:80->80/tcp, [::]:80->80/tcp
```

```
ssh ... "curl -s http://localhost/api/version; echo; curl -s http://localhost/api/health"
```

```
{"version":"sha-dadfa8e"}
{"database":"up","status":"ok","version":"sha-dadfa8e"}
```

Confirms four things the document claims: the four log lines and their timestamps; `run=manual` on every line; `previous_tag` currently holds `sha-65fc048`; only the frontend publishes a host port, and it is 80.

---

## 4. Pipeline run history

`gh` is **not installed** on this machine (`gh : The term 'gh' is not recognized`), so the public GitHub API was used read-only instead:

```
GET https://api.github.com/repos/markoluwasola/techcrush-capstone-project/actions/runs?per_page=30
GET <each run's jobs_url>
```

Eight workflow runs, all `name = CI/CD`, all `conclusion = failure`, all `run_attempt = 1`:

| Run | Commit | Created (UTC) | Job 1 | Job 2 |
|---|---|---|---|---|
| 1 | `bb67aa1` | 2026-12-07T23:01:52Z | failure at step 3 ("Check that all 7 secrets exist") | skipped |
| 2 | `6452e52` | 2026-12-07T23:28:34Z | failure at step 3 | skipped |
| 3 | `e2f7310` | 2026-12-07T23:34:06Z | failure at step 3 | skipped |
| 4 | `dadfa8e` | 2026-12-07T23:36:23Z | failure at step 3 | skipped |
| 5 | `16ebfb1` | 2026-12-07T23:38:53Z | failure at step 3 | skipped |
| 6 | `e0e27ac` | 2026-12-08T12:08:22Z | failure at step 3 | skipped |
| 7 | `7c9fddd` | 2026-12-09T17:38:24Z | failure at step 3 | skipped |
| 8 | `7c58d8c` | 2026-12-09T17:45:34Z | failure at step 3 | skipped |

In every run, steps 4–11 of job 1 are `skipped`, and the Deploy job is `skipped`.

**No `Rollback` workflow run exists at all.** The run list contains only `CI/CD`, so `rollback.yml` has never been executed, from GitHub or otherwise.

**There is no successful CI/CD run.** The document says this plainly in 4.7 and 7.2; it is not a hedge.

---

## 5. Registry tags

```
GET https://hub.docker.com/v2/repositories/markouwasola/formflow-frontend/tags?page_size=25
GET https://hub.docker.com/v2/repositories/markouwasola/formflow-backend/tags?page_size=25
```

Read unauthenticated (which is itself the proof that the repositories are public):

| Repository | Tags | Pushed |
|---|---|---|
| `formflow-frontend` | `sha-dadfa8e`, `sha-65fc048` | 2026-12-07T23:37:06Z, 2026-12-06T22:40:01Z |
| `formflow-backend` | `sha-dadfa8e`, `sha-65fc048` | 2026-12-07T23:37:08Z, 2026-12-06T22:39:54Z |

Two tags each, no `latest`, and the push times bracket the deploy at 22:40:41Z on 6 December.

---

## 6. Code claims, checked against the file

- `backend/app.py` line 92–112: `GET /api/submissions` returns `id, name, email, message, created_at` for the last 20 rows, with no authentication. **Section 8's privacy limitation is true as written.**
- `deploy/deploy.sh` lines 50–53: `previous_tag` is written whenever `CURRENT_TAG` is a valid tag and differs from `NEW_TAG`, **regardless of `ACTION`**. A rollback therefore writes the outgoing (failed) tag into `previous_tag`. **Section 8's weakness #4 is true as written.** The file was read, not modified.
- `deploy/deploy.sh` line 87–95: on failure it logs `FAILED`, prints `compose ps`, and calls itself with `ROLLBACK` only when `ACTION = DEPLOY`.
- `deploy/rollback.sh` line 20: `exec "$HERE/deploy.sh" "$TARGET" ROLLBACK` — the same code path, as claimed.
- `docker-compose.prod.yml`: exactly one `ports:` entry (`"${HTTP_PORT:-80}:80"`), `backend_net` has `internal: true`, `db_data` is the only volume.
- `frontend/nginx.conf` line 9: `resolver 127.0.0.11 valid=10s;` with the comment "Docker DNS, re-checked every 10s".
- `backend/Dockerfile`: `ARG APP_VERSION`, `useradd appuser` then `USER appuser`, `--workers 2 --preload`.
- `frontend/Dockerfile`: `RUN echo "${APP_VERSION}" > /usr/share/nginx/html/version.txt`.
- `.github/workflows/ci-cd.yml`: `concurrency.group: formflow-deploy`, `cancel-in-progress: false`, `permissions: contents: read`, `needs: build-test-push`, `TAG="sha-${GITHUB_SHA::7}"` on line 47.
- `.github/scripts/check-secrets.sh`: seven names in `REQUIRED`, prints names only, `exit 1`.
- `.github/scripts/push-images.sh`: refuses a tag that is not `^sha-[0-9a-f]{7}$` and skips an existing tag rather than overwriting it.
- `.github/scripts/ssh-setup.sh`: compares the scanned host key against `VM_HOST_FINGERPRINT` and stops before connecting if they differ.

---

## 7. UNVERIFIED

These are not in the document as stated facts, or they are stated with their source.

1. **Instance type, AMI and disk size.** `aws ec2 describe-instances` could not run: `aws: [ERROR]: Your session has expired. Please reauthenticate using 'aws login'.` The `t3.small` / x86_64 / Ubuntu 24.04 details come from `docs/daily-log.md` (Task 3) and `docs/design-worksheet.md`, and the document attributes them that way rather than to a console check.
2. **Security group rules.** Same cause. Port 80 and port 22 are claimed from `README.md`, `docs/design-worksheet.md` and the fact that the site answers on 80. The `0.0.0.0/0` SSH claim is from the worksheet, not from a live query.
3. **Elastic IP association.** Same cause. `13.62.42.190` answers, and the README's teardown uses it, but the association was not queried.
4. **Image sizes on Docker Hub** (20,962,952 bytes frontend / 49,807,411 backend) were read but are not quoted in the document.
5. **The `s04*`, `s05*`, `s06*`, `s07*`, `s08*`, `s09*`, `s11*`, `s12*`, `s13*` screenshots do not exist yet.** The document shows them as placeholders on purpose. No image was generated or simulated to fill a gap.
6. **`16ebfb1` is one commit ahead of the running image.** The live tag is `sha-dadfa8e`; HEAD is `7c58d8c`, and the commits after `dadfa8e` are documentation only. The document does not claim the running image matches HEAD, and it should not.
7. **Whether the Docker Desktop version is still 4.100.1 / Docker 29.9.3.** Taken from `docs/daily-log.md` Task 2 and not re-queried; the document does not quote version numbers.
