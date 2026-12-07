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
- `docs/Screenshots/03-public-app-ec2.png`: the app open at `http://13.62.42.190` with a saved message and the footer showing `sha-65fc048`.
- `docs/Screenshots/04-deploy-proof.png`: the terminal showing `/api/version`, `/api/health`, and the deploy history line on the server.
- `docs/Screenshots/05-dockerhub-tags.png`: the Docker Hub repo showing the `sha-65fc048` tag and public visibility.
