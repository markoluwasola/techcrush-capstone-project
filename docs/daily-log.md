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

**Timeline:** Exams end on 3 Dec. The project is due about a week after, around 10 Dec. During exams I am doing small daily tasks (design worksheets and setup), and the heavy building starts after exams.

**How I am documenting:** I am keeping a daily log with a screenshot evidence section, and I will write a short README at the end.

---

## Day 1: Repo setup
**Date:** 24 Nov 2026
**Project:** Both

**Today's task:**
Today is day 1 of me working on my TechCrush capstone project. I have about two and a half weeks to complete it. I have decided to use an AI to break the project down into a day-by-day plan, and I'll be starting the first week and a half light because I'm a university student in the middle of exams. When they end, that is when the heavy lifting starts.

For today's task, I made my working directories: a folder for my daily logs, evidence, app, and workflow.

**What I did:**
- Made the folders (app, docs, screenshots and .github/workflows)
- Created the daily-log.md file and the placeholder files
- Initialised the Git repo and pushed it to GitHub

**What gave me issues:**
- I created the GitHub repo with the "Add README" option on before pushing, so GitHub already had a commit my laptop didn't. A normal push would have been rejected because the two histories didn't match.
- I fixed it by connecting the repo with `git remote add origin`, then running `git pull origin main --allow-unrelated-histories` to merge GitHub's README with my local files, and then `git push -u origin main`.
- A text editor opened asking for a merge message and the terminal looked stuck ("Waiting for your editor to close the file"). I saved and closed the `MERGE_MSG` tab and the merge finished.
I used `mkdir` to make the folders, `cd` to move through them, and a command I learnt today, `New-Item`, which is used to make a new item/file.

**What I found out:**
- `New-Item` is a way to create files, which makes it easier to create several files in one command.
- `code .` reopens VS Code inside the folder you are working in/just made.

**What gave me issues:**
- Nothing gave me any issues today (so far).

**Evidence:**
- `docs/Screenshots/d1-folder-structure.png`: the project folders and files created in VS Code
- `docs/Screenshots/d1-github-repo.png`: the repo on GitHub showing the same folders

**Next up (Day 2, Wed 25 Nov, about 20 minutes):**
Set up Docker.
1. Create a free account at hub.docker.com. Docker Hub is the online store where my app's images will be kept.
2. Create an access token (Account Settings, then Personal access tokens, then Generate new token). It is a password-like key for tools and pipelines, and I will keep it private and never put it in the repo.
3. In the VS Code terminal, run `docker --version` to check that Docker is installed, then `docker run hello-world` to confirm it works.
4. Take a screenshot of the "Hello from Docker!" message as `docs/Screenshots/d2-docker-works.png`.

---

## Day 2: Docker setup
**Date:** 28 Nov 2026 (finished the write-up on 1 Dec 2026)
**Project:** Both

**Today's task:**
Today is day 2 of my TechCrush capstone project. My task was to set up Docker and make sure it actually works on my laptop before I start building anything. I also had to take screenshots as evidence.

**What I did:**
- Installed Docker Desktop (version 4.100.1, Docker 29.9.3).
- Hit a prerequisite error during the install, so I opened PowerShell as administrator and ran `wsl --install`, restarted my laptop, then reinstalled Docker Desktop with the Per-user option and WSL 2.
- Ran `docker --version` to check that Docker was installed.
- Ran `docker info --format '{{.ServerVersion}}'` to check that the Docker engine was running.
- Ran `docker run hello-world` to confirm Docker could download an image and start a container.
- Took screenshots of the terminal and Docker Desktop as evidence.

**What I used:**
- Docker Desktop, PowerShell, and WSL 2 (Windows Subsystem for Linux, the feature that lets Docker run Linux containers on Windows).
- `wsl --install` to enable the Linux feature Docker needs.
- `docker --version`, `docker info --format '{{.ServerVersion}}'` and `docker run hello-world` to check each part.

**What I found out:**
- Docker has two parts that have to work together: the Docker Desktop app with its engine, and the `docker` command in the terminal. If Docker Desktop is not open, the command cannot reach the engine.
- An image is like a template, and a container is a running copy made from that image.
- `docker run hello-world` downloaded the image, created a container, printed the message, and then the container stopped because its one job was finished.
- I found out that doing is how you actually know whether you know something or not. In class I was very confident it was easy, but when I tried it myself I had to search up a lot.

**What gave me issues:**
- `docker` was not recognised at first because Docker was not installed on my laptop.
- The Docker installer said “One prerequisite is not fulfilled”. The missing piece was the Virtual Machine Platform feature.
- I fixed that by running `wsl --install` in administrator PowerShell, restarting, and then reinstalling Docker Desktop with the Per-user option and WSL 2.
- `docker run hello-world` then failed with “failed to connect to the docker API” because Docker Desktop was not open. Opening Docker Desktop and waiting for the engine to start fixed it.

**Evidence:**
- `docs/Screenshots/d2-docker-works.png`: the terminal showing `docker --version`, the engine version from `docker info`, and the “Hello from Docker!” message.
- `docs/Screenshots/d2-docker-desktop.png`: Docker Desktop open with the engine running.

**Next up:**
Day 3: Worksheet 2.1 — tier boundaries for FormFlow. Write the app sentence, the three “owns” lines, and the three “must never” lines.
---

## Day 3: FormFlow running locally, and the deployment VM created
**Date:** 6 Dec 2026
**Project:** Project 1 (Dockerized 3-tier app with CI/CD)

**Today's task:**
Get all three parts of FormFlow (frontend, backend, database) running on my own laptop from the starter folder, prove that only the frontend is reachable from outside, and take screenshots. I also created the Linux server that will host the app.

**What I did:**
- Copied the instructor's `formflow` starter folder into my existing capstone repo, so my Git history and daily log stayed in one place. I deleted the empty `app` folder from Day 1 because the real tiers are `frontend`, `backend` and the `db` service.
- Created `.env` with my Docker ID, the database name, the database user, a 24-character password and port 80. `.env` is listed in `.gitignore`, so Git never sees it.
- Ran `docker compose up --build -d`. Docker pulled `postgres:16-alpine`, built my backend image from `python:3.12-slim` with Flask, gunicorn and psycopg2, and built my frontend image from `nginx:1.27-alpine`.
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
- AWS CLI: `run-instances`, `authorize-security-group-ingress`, `allocate-address` and `associate-address`.

**What I found out:**
- The three containers sit on two networks. `frontend_net` joins the frontend to the backend. `backend_net` joins the backend to the database and is marked `internal`, so it has no route to the internet at all.
- Only the frontend publishes a port (`80:80`). The backend and database show `5000/tcp` and `5432/tcp` with no host side, which means they are reachable only from inside the Docker networks.
- `curl` to `localhost:5000` failing is the proof, not a fault. A refused connection means nothing is listening on that port from outside.
- The footer is not decoration. It is one of the four ways to answer "which version is running?", and it reads from the same tag the image was built with.
- `docker compose down` keeps the data because the database writes to a named volume (`db_data`). Only `down -v` deletes it.

**What gave me issues:**
- Docker Desktop refused to start with "Windows hypervisor is not running". My CPU had virtualization switched on in firmware, but Windows itself was not launching its hypervisor. The boot setting `hypervisorlaunchtype` was `Off`. I changed it with `bcdedit /set hypervisorlaunchtype auto` in an administrator PowerShell and restarted the laptop. My first restart did nothing because the setting had not actually been changed yet.
- The AWS CLI saved the private key for the server as one long line instead of a proper key file, so SSH rejected it with `invalid format`. I rebuilt the file with correct line breaks and restricted its permissions.
- I could not use Azure because my Azure account was not working, so the server is on AWS EC2 instead. The design is unchanged: a Linux machine with Docker, a public IP and port 80.

**Evidence:**
- `docs/Screenshots/01-app-running-localhost.png`: the FormFlow page at `http://localhost` with a saved message under "Latest messages" and the footer showing `Frontend version: local-dev | Backend version: local-dev`.
- `docs/Screenshots/02-health-and-closed-port.png`: the terminal showing the health reply, the version reply, and the refused connection on port 5000.

**Next up:**
Day 4: commit, tag the images with `sha-` plus the first 7 characters of the commit, push both images to Docker Hub, then start those exact images on the EC2 server and open the app on port 80 from the public address.
