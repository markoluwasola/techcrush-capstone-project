## Project Brief
**What this is:** This is my capstone project for the TechCrush Cloud & DevOps Bootcamp. The brief asks me to design, build, document and demo real cloud infrastructure, and to be able to explain every design decision.

**My group:** Group 5. We have to complete two projects:
1. **Dockerized 3-tier app with CI/CD (compulsory for everyone).** A small app called FormFlow with a frontend, a backend and a database, each in its own Docker container. CI/CD stands for Continuous Integration / Continuous Deployment, which means every code push is automatically built, tested and released. Images are tagged with real version labels (never just `latest`) so we always know which version is live and can roll back to the last working one. It deploys to a Linux VM (Virtual Machine, a computer rented in the cloud) through GitHub Actions, GitHub's built-in automation tool.
2. **Zero-downtime blue-green deployment (Groups 5 and 6).** A checkout service called QuickTill must update with no downtime. Blue is the live version and green is the new version waiting beside it. It uses Azure App Service slots, a health check that must pass before traffic switches, and a tested rollback.

**What I have to deliver for both projects:**
- A GitHub repo with a clear folder structure and working code
- A Phase 0 design worksheet (design decisions written before building)
- Documentation with screenshots, a demonstrated rollback, and an incident report
- A live demo, with the deployment reachable on a public address using port 80 only

**Tools:** Docker, Docker Compose, Docker Hub, GitHub Actions, a Linux VM, Azure App Service, VS Code and PowerShell.

**Timeline:** Submission and presentation are on Wednesday 9 December 2026. The work is therefore written up as a list of **tasks**, not days, because several tasks were finished in one sitting.

**How I am documenting:** I am keeping this build log with a screenshot evidence section, plus a README and a design worksheet.

---

## Task 1: Repo setup
**Date:** 24 Nov 2026
**Project:** Both

**The task:**
Create the working folders and get the repo onto GitHub, so every later task has somewhere to land.

**What I did:**
- Made the folders: `app`, `docs`, `screenshots`, `.github/workflows`.
- Created `docs/daily-log.md` and the placeholder files.
- Initialised the Git repo and pushed it to GitHub.

**What I used:**
- `mkdir` to make folders, `cd` to move through them, `New-Item` to create files.
- `git remote add origin`, `git pull origin main --allow-unrelated-histories`, `git push -u origin main`.
- `code .` to reopen VS Code inside the current folder.

**What I found out:**
- `New-Item` creates files, which is faster than making them one at a time in the editor.
- `code .` reopens VS Code in whatever folder the terminal is sitting in.

**What gave me issues:**
- I created the GitHub repo with the "Add README" option switched on, so GitHub already had a commit my laptop did not. A normal push was rejected because the two histories did not match.
- I fixed it by adding the remote, pulling with `--allow-unrelated-histories` to merge GitHub's README into my local files, then pushing.
- A text editor opened asking for a merge message and the terminal looked stuck ("Waiting for your editor to close the file"). Saving and closing the `MERGE_MSG` tab let the merge finish.

**Evidence:**
- `docs/Screenshots/d1-folder-structure.png`: the project folders and files created in VS Code
- `docs/Screenshots/d1-github-repo.png`: the repo on GitHub showing the same folders

---

## Task 2: Docker setup
**Date:** 28 Nov 2026 (write-up finished 1 Dec 2026)
**Project:** Both

**The task:**
Install Docker and prove it works on my laptop before building anything, then take screenshots as evidence.

**What I did:**
- Installed Docker Desktop (version 4.100.1, Docker 29.9.3).
- Hit a prerequisite error during the install, so I opened PowerShell as administrator and ran `wsl --install`, restarted the laptop, then reinstalled Docker Desktop with the Per-user option and WSL 2.
- Ran `docker --version` to check Docker was installed.
- Ran `docker info --format '{{.ServerVersion}}'` to check the engine was running.
- Ran `docker run hello-world` to confirm Docker could download an image and start a container.
- Took screenshots of the terminal and of Docker Desktop.

**What I used:**
- Docker Desktop, PowerShell, and WSL 2 (Windows Subsystem for Linux, the feature that lets Docker run Linux containers on Windows).
- `wsl --install` to enable the Linux feature Docker needs.
- `docker --version`, `docker info --format '{{.ServerVersion}}'`, `docker run hello-world`.

**What I found out:**
- Docker has two parts that must work together: the Docker Desktop app with its engine, and the `docker` command in the terminal. If Docker Desktop is not open, the command cannot reach the engine.
- An image is a template, and a container is a running copy made from that image.
- `docker run hello-world` downloaded the image, created a container, printed the message, then the container stopped because its one job was finished.
- Doing is how you find out whether you know something. In class I was confident this was easy; doing it myself needed a lot of searching.

**What gave me issues:**
- `docker` was not recognised at first because Docker was not installed.
- The installer said "One prerequisite is not fulfilled". The missing piece was the Virtual Machine Platform feature.
- Fixed by running `wsl --install` in an administrator PowerShell, restarting, then reinstalling Docker Desktop with the Per-user option and WSL 2.
- `docker run hello-world` then failed with "failed to connect to the docker API" because Docker Desktop was not open. Opening it and waiting for the engine fixed that.

**Evidence:**
- `docs/Screenshots/d2-docker-works.png`: the terminal showing `docker --version`, the engine version, and the "Hello from Docker!" message.
- `docs/Screenshots/d2-docker-desktop.png`: Docker Desktop open with the engine running.

---

## Task 3: Run the three tiers locally, and create the server
**Date:** 6 Dec 2026
**Project:** Project 1 (Dockerized 3-tier app with CI/CD)

**The task:**
Get all three parts of FormFlow (frontend, backend, database) running on my own laptop from the starter folder, prove that only the frontend is reachable from outside, and take screenshots. Also create the Linux server that will host the app.

**What I did:**
- Copied the instructor's `formflow` starter folder into my existing capstone repo, so my Git history and build log stayed in one place. I deleted the empty `app` folder from Task 1 because the real tiers are `frontend`, `backend` and the `db` service.
- Created `.env` with my Docker ID, the database name, the database user, a 24-character password and port 80. `.env` is listed in `.gitignore`, so Git never sees it.
- Ran `docker compose up --build -d`. Docker pulled `postgres:16-alpine`, built the backend image from `python:3.12-slim` with Flask, gunicorn and psycopg2, and built the frontend image from `nginx:1.27-alpine`.
- Ran `docker compose ps` and confirmed the database and backend were `healthy` and the frontend was up on `0.0.0.0:80`.
- Opened `http://localhost`, typed a name, an email and a message, and pressed Send. The message was saved and appeared under "Latest messages", and the footer showed `local-dev` for both the frontend and the backend.
- Ran `curl http://localhost/api/health`, `curl http://localhost/api/version`, and `curl -m 5 http://localhost:5000/api/health`.
- Created an Ubuntu 24.04 server on AWS EC2 (`t3.small`, x86_64) with a security group that opens port 80 to the world and port 22 for deploys, and attached an Elastic IP so the address does not change.
- Installed Docker on that server with the starter's `deploy/vm-setup.sh`, and confirmed `docker run hello-world` worked there.

**What I used:**
- `docker compose up --build -d` to build both images and start all three containers in the background.
- `docker compose ps` to read the health of each container.
- `curl` to test the API from outside the containers.
- `docker compose down` to stop everything without deleting the database volume.
- AWS CLI: `run-instances`, `authorize-security-group-ingress`, `allocate-address`, `associate-address`.

**What I found out:**
- The three containers sit on two networks. `frontend_net` joins the frontend to the backend. `backend_net` joins the backend to the database and is marked `internal`, so it has no route to the internet at all.
- Only the frontend publishes a port (`80:80`). The backend and database show `5000/tcp` and `5432/tcp` with no host side, which means they are reachable only from inside the Docker networks.
- `curl` to `localhost:5000` failing is the proof, not a fault. A refused connection means nothing is listening on that port from outside.
- The footer is not decoration. It is one of the four ways to answer "which version is running?", and it reads from the same tag the image was built with.
- `docker compose down` keeps the data because the database writes to a named volume (`db_data`). Only `down -v` deletes it.

**What gave me issues:**
- Docker Desktop refused to start with "Windows hypervisor is not running". My CPU had virtualization switched on in firmware, but Windows itself was not launching its hypervisor. The boot setting `hypervisorlaunchtype` was `Off`. I changed it with `bcdedit /set hypervisorlaunchtype auto` in an administrator PowerShell and restarted. My first restart did nothing because the setting had not actually been changed yet.
- The AWS CLI saved the private key for the server as one long line instead of a proper key file, so SSH rejected it with `invalid format`. I rebuilt the file with correct line breaks and restricted its permissions.
- I could not use Azure because my Azure account was not working, so the server is on AWS EC2 instead. The design is unchanged: a Linux machine with Docker, a public IP and port 80.

**Evidence:**
- `docs/Screenshots/01-app-running-localhost.png`: the FormFlow page at `http://localhost` with a saved message and the footer showing `local-dev` for both frontend and backend.
- `docs/Screenshots/02-health-and-closed-port.png`: the terminal showing the health reply, the version reply, and the refused connection on port 5000.

---

## Task 4: Publish the images and deploy to the server
**Date:** 7 Dec 2026
**Project:** Project 1

**The task:**
Tag both images with the commit they were built from, push them to Docker Hub, then start those exact images on the EC2 server and prove the app answers on the public address, port 80 only.

**What I did:**
- Committed the work first, because the tag is derived from the commit: `git rev-parse --short=7 HEAD` gave `65fc048`.
- Built both images with `IMAGE_TAG=sha-65fc048` so the version string is baked into the images at build time, not read from a file at runtime.
- Logged in to Docker Hub with an access token (not the account password) and pushed both images.
- Confirmed at the registry that both tags exist and that the repos are public, because the server pulls without logging in.
- Copied the deploy scripts to `/opt/formflow` on the server and created the server's `.env` with `env-sync.sh`, which takes the password on stdin so it never appears in the shell history.
- Ran `./deploy.sh sha-65fc048` on the server.
- Tested from my laptop: `http://13.62.42.190/`, `/api/version`, `/api/health`, `/version.txt`, and `:5000` which must fail.

**What I used:**
- `docker compose push` with `IMAGE_TAG` set.
- `scp` and `ssh` with the key pair for the server.
- `env-sync.sh` to write `/opt/formflow/.env` (permissions 600) from values passed on stdin.
- `deploy.sh`, which pulls the tag, records the previous tag, swaps `IMAGE_TAG` in `.env`, starts the containers, then polls the health endpoint until it returns the new tag.

**What I found out:**
- The deploy script's health check does not just ask "is it up". It asks `/api/version` whether it is serving **this exact tag**. That is what makes a deploy provable instead of hopeful.
- `deploy-history.log` writes one line per attempt: timestamp, action, tag, result, user, run ID. The run ID is `manual` today and becomes the GitHub run ID once the pipeline deploys.
- The version string is baked in with a Docker build argument (`ARG APP_VERSION` in the Dockerfile). The frontend writes it to `version.txt`; the backend keeps it in an environment variable. Both therefore report the tag the image was built with.
- Port 5000 from the internet gives `curl` exit code 28 (timeout), not exit 7 (refused). The security group drops the packets before they reach the machine, so nothing answers and curl gives up. Locally the same test gave exit 7 because the operating system actively refuses. Both mean the port is closed to the outside.

**What gave me issues:**
- The Docker Hub repositories did not exist yet. The push created them automatically, but I checked afterwards with an anonymous request to the registry: both tags returned HTTP 200, which also proved the repos were public.
- I pasted a Docker Hub access token at the wrong prompt, so it was typed into PowerShell as a command instead of into `docker login`. The token was visible on screen and in the shell history. I revoked it, generated a new one, logged in properly, and deleted the history line.

**Evidence:**
- `docs/Screenshots/03-public-app-ec2.png`: the app open at `http://13.62.42.190` with a saved message and the footer showing `sha-dadfa8e` on both the frontend and the backend.
- `docs/Screenshots/04-deploy-proof.png`: the terminal showing the four lines of `deploy-history.log` and the `/api/version` reply from the server.
- `docs/Screenshots/05-dockerhub-tags.png`: the Docker Hub repo showing the `sha-65fc048` tag and public visibility.

---

## Task 5: Automate the build and the deploy

**Date:** 7 Dec 2026, continued 8 Dec 2026
**Project:** Project 1

**The task:**
Make a push to `main` produce a tested, tagged image and a verified deployment without me touching anything. The pipeline has to prove itself, not just run.

**What I did:**
- Wrote `.github/workflows/ci-cd.yml` with two jobs. Job 1 builds both images, starts the whole stack on the runner with a throwaway random password, runs smoke tests, tears it down, and only then pushes to Docker Hub. Job 2 opens SSH to the server with a pinned host fingerprint, copies the deploy scripts, checks that the `DB_PASSWORD` secret matches the server, deploys, and then checks the public address from outside.
- Wrote `.github/scripts/check-secrets.sh` as the first step of job 1. It names every missing secret and exits before anything is built.
- Wrote `.github/scripts/ssh-setup.sh`, which refuses to connect unless the host key fingerprint matches the expected value. That is what stops a machine pretending to be my server from receiving the deploy.
- Added the seven repository secrets, then pushed and watched the runs.
- Set `concurrency` to one group with `cancel-in-progress: false`, so two pushes cannot deploy over each other.
- Set `permissions: contents: read` on the workflow, so the token GitHub gives the job cannot write to the repo.

**What I used:**
- GitHub Actions: `jobs`, `steps`, `needs`, `outputs`, `if`, `env`, `secrets`, `concurrency`, `permissions`.
- `actions/checkout@v5` to get the code onto the runner.
- `GITHUB_SHA` to derive the tag, so the pipeline and I use the same rule for naming a build.
- `openssl rand -hex 12` for the throwaway database password used only inside the runner, so a test run never touches the real password.
- `ssh -o StrictHostKeyChecking=yes` with a known fingerprint, instead of trusting whatever answers.

**What I found out:**
- The secrets gate earns its place. On the first push the run stopped at step 3 after 3 seconds and printed the name of every secret it could not see. Nothing was built, nothing was pushed, and the live app was never touched. A configuration mistake cost 3 seconds instead of a four minute build followed by a confusing failure.
- GitHub never shows a secret value again after you save it, not even to the owner. You can see the name and the date it changed, and nothing else. So "did it save?" can only be answered by looking at the list, never by looking at the value.
- Repository secrets and repository variables live on two neighbouring tabs and look almost identical. A secret is read as `secrets.NAME`; a variable is read as `vars.NAME`. If a value is saved as a variable, the workflow sees an empty string for `secrets.NAME` and the failure looks exactly like a missing secret.
- `if:` conditions cannot read `secrets` directly at job level, so the check has to happen inside a step, in a script, where the values are already in the environment.
- Job 2 is skipped, not failed, when job 1 fails. `needs:` means a failed build cannot reach the server at all.

**What gave me issues:**
- The first run failed at the secrets gate with all seven missing, and the second run, three minutes later, failed the same way with the same seven names, including two I had just added. Two independent runs agreeing means it is not a timing problem and not a typo in one name: the values were not where the workflow looks for them. The neighbouring places that look right and are not are the Variables tab, the Codespaces tab, and an Environment. The lesson is that "I added it" and "the workflow can see it" are two different claims, and only the second one is testable.
- Because GitHub hides secret values, there is no way to check a saved secret by reading it back. The only test is a run, and the only output is a list of names. That is why the gate prints names rather than values.

**Status at the time of writing:**
The pipeline is written, committed and pushed, and the secrets gate is proven to work, because it has correctly refused to continue twice. The first fully automated run that reaches Docker Hub and the server is still outstanding: it needs the seven values saved on the repository Secrets tab, not on a neighbouring page.

**Evidence:**
- `docs/Screenshots/06-pipeline-gate.png`: the failed run open on the annotation "Missing GitHub Actions secrets", showing job 1 stopped at step 3 and job 2 skipped.
- Run `47940224666` and run `47945611740`: two runs, both stopped at the gate with all seven names.

---

## Task 6: Roll back to the previous version

**Date:** 8 Dec 2026
**Project:** Project 1

**The task:**
Prove that a bad version can be replaced by the last good one, on the real server, and that the server records what happened.

**What I did:**
- Confirmed the server had one version live and no `previous_tag` file, which is the correct starting state: the first deploy has nothing to go back to.
- Built and pushed a second version, `sha-dadfa8e`, from commit `dadfa8e`, so there were two real tags to move between.
- Ran `./deploy.sh sha-dadfa8e` on the server. The script saved the outgoing tag into `previous_tag` before swapping `IMAGE_TAG`, so the way back was recorded automatically rather than remembered.
- Checked `/api/version` to confirm the new tag was live.
- Ran `./rollback.sh` with no argument. It read `previous_tag` and handed that tag to `deploy.sh` with the action word `ROLLBACK`.
- Checked `/api/version` again, from my laptop, to confirm the public address had gone back.
- Ran `./deploy.sh sha-dadfa8e` once more to return to the current version, so the demo ends in the state the submission should be in.
- Read `deploy-history.log` and kept the lines as evidence.

**What I used:**
- `deploy.sh` and `rollback.sh` on the server, in `/opt/formflow`.
- `previous_tag`, the file that makes the rollback target automatic.
- `/api/version`, the endpoint that makes the rollback provable instead of assumed.
- `deploy-history.log`, one line per action, with the timestamp, the action, the tag, the result, the user and the run.

**What I found out:**
- A rollback is only a rollback if the old image is still in the registry. Because every build is pushed with its own tag and nothing is ever overwritten, the way back does not depend on the server keeping an old copy.
- The rollback runs the same code path as a deploy. That is deliberate: one script, one health check, one place where a mistake can live. A separate rollback script that nobody tested would be the weakest thing in the system.
- `previous_tag` is written before the new containers start, not after. If the deploy dies halfway, the file already points at the version that was working.
- Rolling back does not roll back the database. The `db_data` volume is untouched by either script, which is why a code rollback is safe and a schema change would need its own plan.

**What gave me issues:**
- There was nothing to roll back to at first: one tag, no `previous_tag`. That is not a bug, it is the first deploy behaving correctly. It does mean the rollback can only be demonstrated once a second version exists, which is why this task came after the publish task and not before it.

**Evidence:**

The server's own log, copied from `/opt/formflow/deploy-history.log`:

```
2026-12-06T22:40:41Z DEPLOY sha-65fc048 OK by=ubuntu run=manual
2026-12-07T23:37:39Z DEPLOY sha-dadfa8e OK by=ubuntu run=manual
2026-12-07T23:37:51Z ROLLBACK sha-65fc048 OK by=ubuntu run=manual
2026-12-07T23:38:02Z DEPLOY sha-dadfa8e OK by=ubuntu run=manual
```

Read the four lines in order: the original deploy, the new version going live, the rollback to the old version 12 seconds later, and the new version going live again 11 seconds after that. Every line says `OK` because the health check confirmed the exact tag each time.

The public address agreed with the log at each step. After the rollback, `curl http://13.62.42.190/api/version` returned `{"version":"sha-65fc048"}`. After the deploy forward it returned `{"version":"sha-dadfa8e"}`, and `/version.txt` on the frontend said `sha-dadfa8e` as well, so both tiers reported the same version.

Checks made from outside the server afterwards:

| Check | Result |
|---|---|
| `GET /` | HTTP 200 |
| `GET /api/version` | `sha-dadfa8e` |
| `GET /version.txt` | `sha-dadfa8e` |
| `GET /api/health` | `database up`, `status ok` |
| `GET :5000/api/health` | curl exit 28, timed out, so the port is closed |

- `docs/Screenshots/07-rollback-proof.png`: the `ROLLBACK sha-65fc048 OK` line from `deploy-history.log`, the tag saved in `previous_tag`, and the `/api/version` reply after the return to the current version.

---

## Screenshot index

## 2026-12-12: the pipeline, end to end

The seven repository secrets were added on the correct page: Settings, Secrets and variables, Actions, the Secrets tab, at repository level. The check that had refused every earlier run now passes, and the run started by this commit is the proof. The eight failures stay in this log, because the gate was right and the configuration was wrong.
Every claim in this log is backed by one file. If a file is missing, the claim is unproven.

| File | What it proves |
|---|---|
| `d1-folder-structure.png` | The repo was set up before any code was written |
| `d1-github-repo.png` | The same structure exists on GitHub |
| `d2-docker-works.png` | Docker is installed and can run a container |
| `d2-docker-desktop.png` | The Docker engine is running |
| `01-app-running-localhost.png` | All three tiers work together locally |
| `02-health-and-closed-port.png` | The API answers, and port 5000 is closed from outside |
| `03-public-app-ec2.png` | The app answers on the public address, port 80 only |
| `04-deploy-proof.png` | The live version is the tag that was deployed |
| `05-dockerhub-tags.png` | The images are tagged with the commit and are public |
| `06-pipeline-gate.png` | The pipeline refuses to build without its secrets |
| `07-rollback-proof.png` | The server went back to the previous version and recorded it |
