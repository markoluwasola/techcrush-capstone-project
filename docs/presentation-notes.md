# Presentation notes: FormFlow

Everything you need to stand in front of the panel and defend this build.
Read it twice, then practise the demo once out loud. Do not memorise sentences;
memorise the reasons.

---

## 1. The 60-second version

Say this first, in your own words:

> FormFlow is a three-tier app: an nginx frontend, a Flask backend, and PostgreSQL. Each runs in its own container, on two Docker networks, with exactly one published port, port 80 on the frontend.
>
> Every build is tagged with the Git commit it came from, so `sha-65fc048` means commit `65fc048` and nothing else. The tag is baked into the image at build time, so the version cannot drift away from the code.
>
> A GitHub Actions pipeline builds both images, starts the whole stack on the runner, runs smoke tests, and only pushes to Docker Hub if the tests pass. Then it deploys to the server over SSH and checks the public address from outside. If the health check does not come back with the tag it just deployed, it rolls back by itself.
>
> The app is live at http://13.62.42.190.

That is the whole project. Everything below is detail for questions.

---

## 2. What was actually built

| Piece | What it is |
|---|---|
| `frontend` | nginx serving one page, and proxying `/api` to the backend |
| `backend` | Flask app behind gunicorn, two workers, runs as a non-root user |
| `db` | PostgreSQL 16, data in a named volume `db_data` |
| `docker-compose.yml` | local build, tag `local-dev` |
| `docker-compose.prod.yml` | production, pulls tagged images, never builds |
| `deploy/deploy.sh` | pull, swap tag, restart, health-check, auto-rollback |
| `deploy/rollback.sh` | go back to `previous_tag` or a named tag |
| `deploy/env-sync.sh` | writes the server's `.env` from stdin, or verifies the password matches |
| `.github/workflows/ci-cd.yml` | build, test, push, deploy, verify |
| `.github/workflows/rollback.yml` | manual rollback, run from the Actions tab |
| `docs/design-worksheet.md` | the design decisions, written before building |
| `docs/daily-log.md` | the build log, task by task |

---

## 3. Every design decision, and why

**Three containers, not one.**
Each tier has a different runtime (nginx, Python, PostgreSQL), a different
lifecycle, and a different security exposure. Keeping them apart means a code
change rebuilds only the tier that changed, a crash in one does not take the
others down, and the public door is a single small container that can be
hardened on its own. One big container would mean rebuilding the database image
to change a line of HTML.

**Two networks, and the database one is `internal`.**
`frontend_net` carries frontend to backend. `backend_net` carries backend to
database and is marked `internal`, which removes its route to the internet
entirely. So even if someone got a shell in the backend, the database network
still cannot reach out.

**One published port.**
Only the frontend publishes `80:80`. The backend and database show `5000/tcp` and
`5432/tcp` with no host side, which means Docker gives them no host port at all.
That is why `curl` to port 5000 fails: there is nothing listening on the host.

**Tag is `sha-` plus 7 commit characters.**
It is derived, not chosen. A human cannot forget to bump it, and two different
builds cannot accidentally share a tag. `latest` is never used because it
answers "what is newest" instead of "what is running".

**The version is a build argument, not a file read at run time.**
`ARG APP_VERSION` in both Dockerfiles. The frontend writes it into `version.txt`;
the backend keeps it in an environment variable. So the string inside the running
container was fixed at build time and cannot be edited afterwards without
rebuilding. That is what makes `/api/version` evidence rather than decoration.

**`deploy.sh` checks the tag, not just "OK".**
It polls `/api/health` **and** `/api/version`, and only accepts success when the
version equals the tag it just deployed. A container that started but is running
the old image fails this test. That is the difference between "the deploy ran"
and "the deploy worked".

**`previous_tag` and `deploy-history.log`.**
Before swapping, the script saves the current tag to a file. Every attempt
appends one line: timestamp, action, tag, result, user, run ID. So the rollback
target is automatic, and the audit trail is a file you can read, not a memory.

**`env-sync.sh` compares instead of overwriting.**
The database password has to match in three places. The script reads the value
from the pipeline on stdin, compares it with the server's `.env`, and refuses to
continue if they differ. A mismatch therefore fails loudly at the start instead
of surfacing later as a confusing "backend unhealthy".

**Secrets never enter the repo.**
`.env` is git-ignored. The pipeline reads from GitHub repository secrets and
passes values over SSH on stdin, so they do not appear in the shell history.
The Docker Hub token is scoped Read & Write and can be revoked without touching
the account password.

**The pipeline pushes only after the tests pass.**
Job 1 builds, starts the stack on the runner with a throwaway random password,
runs smoke tests, and tears it down. The push step has `if:` on the branch, and it
sits after the tests, so a broken build never reaches Docker Hub.

---

## 4. Demo script, about three minutes

Run it in this order. Every step proves one claim.

1. **Open http://13.62.42.190**, type a message, press Send.
   *Claim: it works, and it stores data.* Point at the footer: the frontend and
   backend both report the same tag.

2. **In Git Bash:**
   ```bash
   curl -s http://13.62.42.190/api/version; echo
   curl -s http://13.62.42.190/version.txt; echo
   ```
   *Claim: two different tiers both confirm the same version.*

3. **Prove the closed port:**
   ```bash
   curl -m 5 http://13.62.42.190:5000/api/health; echo "exit=$?"
   ```
   *Claim: only port 80 is open.* It times out (exit 28) because the security
   group drops the packet before it reaches the machine. Say that out loud: a
   timeout and a refusal both mean closed, for different reasons.

4. **On the server:**
   ```bash
   ssh -i ~/.ssh/formflow-ec2.pem ubuntu@13.62.42.190
   cd /opt/formflow
   docker compose -f docker-compose.prod.yml ps
   tail -n 5 deploy-history.log
   ```
   *Claim: the running images are tagged, and every deploy is recorded.*

5. **GitHub, Actions tab.** Show the green CI/CD run: job 1 built and tested,
   job 2 deployed and verified the public address.

6. **Rollback.** On the server, in `/opt/formflow`:
   ```bash
   ./rollback.sh
   ```
   *Claim: going back is one command and it is verified, not hoped for.* It reads
   `previous_tag` and reuses the same health check as a deploy. Show the new
   `ROLLBACK` line in `deploy-history.log`, then `./deploy.sh <tag>` to return to
   the current version. The same rollback also exists as a workflow
   (Actions, Rollback, Run workflow), for anyone who should not have a shell.

If something fails during the demo, do not apologise. Say what the failure means
and read `deploy-history.log`. A person who can diagnose in front of you is more
convincing than a person whose demo never breaks.

---

## 5. Likely questions

**Why three containers instead of one?**
Different runtimes, different lifecycles, different exposure. A change to the
HTML should not rebuild PostgreSQL, and the public door should be one small
container.

**Why is the database not exposed?**
It does not need to be. Nothing outside the backend talks to it. No published
port means no host port, so there is nothing to attack from outside.

**How do you know which version is live?**
Four ways: the footer, `/api/version`, `/version.txt`, and `docker compose ps`.
Plus `deploy-history.log` for the record of how it got there.

**Why not use `latest`?**
`latest` is a moving pointer. It cannot tell you which commit is running, so it
cannot be rolled back to reliably. A tag that names a commit can.

**What happens if a deploy breaks?**
Two layers. `deploy.sh` will not accept a version whose `/api/version` does not
match, so it rolls back to `previous_tag` by itself. And `rollback.yml` lets a
human return to any tag on purpose. Both write to `deploy-history.log`.

**What happens if a secret is missing?**
The pipeline stops at step 3, in about three seconds, and prints the name of
every secret it cannot see. Nothing is built, nothing is pushed, and the live app
is never touched. That is why the check is the first step and not the last: a
configuration mistake should cost seconds, not a four minute build and a
confusing failure at the end.

**How do you know the workflow can see a secret?**
Only by running it. GitHub never shows a secret value again after you save it, so
"I added it" is not evidence. The gate prints names, and a name absent from that
list is the proof. This is also why the check reports names and never values.

**If you roll back, is the database rolled back too?**
No. The `db_data` volume is not touched by `deploy.sh` or `rollback.sh`. A code
rollback is therefore safe. A change to the database schema would need its own
plan, with its own backup, because that is the one thing a rollback cannot undo.

**Where does the database password live?**
Three places, and nowhere else: `.env` on my laptop (git-ignored), the
`DB_PASSWORD` repository secret, and `/opt/formflow/.env` on the server with
permissions 600. `env-sync.sh` refuses to deploy if the secret and the server
disagree.

**Is any secret in the repository?**
No. No password, token or key is in a Dockerfile, a compose file or any committed
file. `.env.example` shows the shape with placeholder values only.

**Why AWS and not Azure?**
My Azure account was not usable. The design is provider-neutral: a Linux server
with Docker, a public IP and port 80. Only the provisioning script changed. I
used `t3.small` because the smallest instance ran out of memory building the
Python image, and x86_64 because the compose file pins `linux/amd64`.

**What does CI/CD actually automate here?**
Four things: the build, the test, the publish, and the deploy. Before this, a
release meant building by hand, hoping the image was the right one, copying it
across, and finding out from a user whether it worked. Now a push produces a
tested, tagged image and a verified deployment, or nothing.

**How do you know the image on the server is the one you built?**
The tag. It is derived from the commit, baked into the image at build time, and
the deploy only succeeds if the running app reports that exact string.

**The running version is not the newest commit. Why?**
Because the commits after it are documentation only. The image is built from code,
and the code has not changed since that commit. Rebuilding for a change to a
Markdown file would create a version with no code difference, which proves nothing
and makes the history noisier. The tag names the commit the image was built from,
and that statement stays true.

**What is the weakest part of the design?**
Port 22 is open to the whole internet, because GitHub's runner addresses are not
fixed. The right fix is a bastion host or AWS Systems Manager Session Manager so
there is no public SSH at all. I chose the broad rule deliberately and wrote it
down rather than pretending it is fine.

**What would you do with another week?**
Three things: close port 22, add HTTPS with a certificate, and take the database
out of the deploy path entirely so a code release cannot touch it.

**How is this different from blue-green?**
Here, the containers restart, so there is a few seconds of downtime. Blue-green
keeps the old version running beside the new one and switches traffic only after
the new one passes its health check. That is Project 2's subject.

**What is the difference between an image and a container?**
An image is the template. A container is a running copy of it. `docker compose
build` makes images; `docker compose up` makes containers.

**What if Docker Hub is down?**
A deploy fails at the pull step and the script stops before changing anything, so
the old version keeps running. The images already on the server are unaffected.

**Why does the frontend have a `version.txt` as well as the API?**
So the frontend can prove its own version without asking the backend. If the two
disagree, that is a broken deploy, and you can see it in one screenshot.

---

## 6. Numbers worth knowing

| Thing | Value |
|---|---|
| Public address | http://13.62.42.190 |
| Instance | AWS EC2 `t3.small`, Ubuntu 24.04, `eu-north-1` |
| Current version tag | read it from the footer before you start (at the time of writing, `sha-dadfa8e`) |
| Commit behind it | the first 7 characters of the tag |
| Backend port (internal) | 5000 |
| Database port (internal) | 5432 |
| Open ports on the server | 80, 22 |
| GitHub secrets | 7 |
| Pipeline jobs | 2 (build-test-push, deploy) |
| Deploy history location | `/opt/formflow/deploy-history.log` |
| Rollback proven | 8 Dec, DEPLOY then ROLLBACK then DEPLOY, all `OK`, 12 seconds apart |
| Database data location | Docker volume `db_data`, untouched by a rollback |

---

## 7. If you get stuck

Three sentences that are always safe, and always true:

1. "The design is three containers, two networks, one open port."
2. "The version is the commit, baked in at build time, so the tag cannot lie."
3. "A deploy is only successful if the running app reports the tag we deployed."

If you do not know an answer, say: "I did not test that, so I would not claim it.
What I can tell you is what the logs show." That is a better answer than a guess.
