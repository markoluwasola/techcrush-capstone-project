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
- `screenshots/day01-folder-structure.png`: the project folders and files created in VS Code
- `screenshots/day01-github-repo.png`: the repo on GitHub showing the same folders

**Next up (Day 2, Wed 25 Nov, about 20 minutes):**
Set up Docker.
1. Create a free account at hub.docker.com. Docker Hub is the online store where my app's images will be kept.
2. Create an access token (Account Settings, then Personal access tokens, then Generate new token). It is a password-like key for tools and pipelines, and I will keep it private and never put it in the repo.
3. In the VS Code terminal, run `docker --version` to check that Docker is installed, then `docker run hello-world` to confirm it works.
4. Take a screenshot of the "Hello from Docker!" message as `screenshots/day02-docker-works.png`.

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
- `screenshots/day02-docker-works.png`: the terminal showing `docker --version`, the engine version from `docker info`, and the “Hello from Docker!” message.
- `screenshots/day02-docker-desktop.png`: Docker Desktop open with the engine running.

**Next up:**
Day 3: Worksheet 2.1 — tier boundaries for FormFlow. Write the app sentence, the three “owns” lines, and the three “must never” lines.