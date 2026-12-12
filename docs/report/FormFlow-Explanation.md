## What I built, and why

This document is the explanation of my compulsory capstone project for the TechCrush Cloud and DevOps Bootcamp: a three-tier web application called FormFlow, running in Docker containers on one Linux server, built and shipped by a CI/CD (Continuous Integration and Continuous Deployment) pipeline.

FormFlow itself is small. A visitor types a name, an email address and a message, presses Send, and the message is stored in a database and shown back with the time it arrived. I did not want the value of the project to rest on the form being impressive. I wanted it to rest on a question that comes after every single deployment: what exactly is running on that server right now, and how would anybody prove it?

So I built the project around that question. Every build gets a name taken from the Git commit it was built from. That name is baked into the image during the build, so the version string cannot drift away from the code. A deployment only counts as successful when the running application answers with that exact name. If it answers with an older name, or does not answer at all, the deploy has failed and the server goes back to the version that was working.

That gave me four things the project brief asks for, and they are all things I can demonstrate rather than describe:

- a three-tier application, split into three containers, with only one port open to the internet;
- images tagged by commit, published to a registry, and never tagged `latest`;
- a deployment that proves itself, plus a rollback that I performed once on the real server and recorded;
- a pipeline that builds, tests and publishes, and a gate that refuses to run when its configuration is incomplete.

The application is live on a public address, on port 80 only:

```
http://13.62.42.190
```

The whole project, commit history included, is public here:

```
https://github.com/markoluwasola/techcrush-capstone-project
```

I have written this document in the first person, in the order I actually did the work, and I have kept the parts that did not go well. A build log that only contains successes is not a build log; it is an advertisement. The pipeline section records nine failed attempts before the one that worked, and the weaknesses in section 8 are still weaknesses; I would rather write both down than let a marker discover them.

## 1. Overview and architecture

FormFlow is one application made of three parts, each running in its own container, on one rented Linux machine.

- The **frontend** is nginx (a web server) serving one HTML page. It is the only part a visitor can reach.
- The **backend** is a Flask application (a small Python web framework) run by gunicorn (the program that runs Python web applications properly, with more than one worker). It saves and reads the messages.
- The **database** is PostgreSQL 16, which stores everything in a named volume so the data survives a redeploy.

A request travels in one direction only: visitor, then frontend, then backend, then database. Nothing skips a step, and nothing reaches backwards. The database never talks to the visitor, and the backend never talks to the visitor directly either — the frontend forwards `/api` requests to it.

DIAGRAM: formflow-architecture.png - Diagram: the three tiers, the two Docker networks, and the single published port

The diagram above is the whole system. Three details in it are the design, not decoration.

**One published port.** Only the frontend publishes a port to the machine, and it publishes port 80, which is the port a browser uses by default. The backend listens on 5000 inside its own container but publishes nothing, so there is no address on the server that reaches it from outside. The database listens on 5432 and publishes nothing either. The brief asks for the application to be reachable on port 80 only, and this is how I made that true rather than merely intended: there is nothing else to connect to.

**Two Docker networks, one of them sealed.** A Docker network is a private virtual network that containers can join. `frontend_net` joins the frontend to the backend. `backend_net` joins the backend to the database and is marked `internal`, which means Docker gives it no route to the internet at all. The database therefore cannot reach out, and nothing outside can reach in. If somebody made a mistake in the firewall rules tomorrow, the database would still not be exposed, because the firewall is not the only thing standing in the way.

**The database lives in a volume.** A container is disposable; when it is deleted, anything written inside it is gone. The database writes to a named volume called `db_data` instead, which is storage that Docker keeps outside the container's own filesystem. That is why I can replace the application containers on every deploy without losing a single message.

| Tier | Image | Port | Reachable by |
|---|---|---|---|
| frontend | `markouwasola/formflow-frontend:sha-42f69c5` | 80 | anyone, on port 80 |
| backend | `markouwasola/formflow-backend:sha-42f69c5` | 5000, not published | the frontend only |
| db | `postgres:16-alpine` | 5432, not published | the backend only |

The version numbers in that table are the ones live as I write this. I checked them on the running server with `docker compose -f docker-compose.prod.yml ps`, which lists the image tag of every container.

The architecture is written down in two files, and the production one is short enough to read in one sitting: `docker-compose.prod.yml` describes the three services, the two networks and the volume. In a real system this file *is* the architecture diagram, because it is the thing that gets executed. If the diagram and the file ever disagree, the file wins.

## 2. Phase 0 design worksheet

I have to be straight about the timing of this worksheet before I quote it. The file was created on 6 December, in the same commit as the first successful local run, and filled in on 8 December, after that run and after the first pipeline failures. So it is a written record of decisions I had already made and tested, not a document that existed before the first line of code. It is still the design the build rests on, and section 2.4 records where the build departed from it.

### 2.1 Tier boundaries

The request path is fixed: visitor, then frontend, then backend, then database.

It is the same shape as a buka. The waiter is the frontend: the only person the customer ever talks to. The kitchen is the backend: it does the work but never comes to the table. The food store is the database: behind the kitchen, and the customer never walks in there. If a customer could walk into the food store, you would not call that good service, and if the kitchen shouted orders directly at the customer, you would not call that a restaurant either.

| Tier | What belongs here | Who can reach it | Why it is its own container |
|---|---|---|---|
| Frontend | nginx serving the page, plus the proxy rule that forwards `/api` to the backend | Anyone on the internet, on port 80 | It is the only tier exposed to the world. Keeping it separate means the public door can be hardened, replaced or cached without touching the application logic. |
| Backend | The Flask application behind gunicorn, which reads and writes the messages | Only the frontend, over `frontend_net`. It publishes no port. | It has its own runtime, its own dependencies and its own restart cycle. A crash or an upgrade here does not stop the frontend answering, and it cannot be reached from outside even if the firewall is wrong. |
| Database | PostgreSQL 16, with its data in a named volume called `db_data` | Only the backend, over `backend_net`, which is internal | It holds the only data that must survive a deploy. Isolating it means it is never rebuilt to ship a code change, and it has no internet route at all. |

Three containers rather than one was the first decision, and it was not about fashion. A single container running all three parts would have to expose the database to the same network as the website, would have to be rebuilt in full to change one line of the page, and would lose the data every time it was replaced. Splitting them costs a little more configuration and buys a boundary that I can point at.

### 2.2 Versioning and tagging strategy

The tag format is fixed:

```
markouwasola/formflow-backend:sha-65fc048
markouwasola/formflow-frontend:sha-65fc048
```

That is `sha-` plus the first seven characters of the Git commit the image was built from. SHA stands for Secure Hash Algorithm; Git uses it to produce a hexadecimal fingerprint for every commit, and the first seven characters are enough to identify one commit inside a project this size.

The version is passed into the build as a Docker build argument and written into the image there, rather than read from a file when the container starts. That is the part that makes the string trustworthy: the version cannot disagree with the code, because the same build step produced both.

The rules I set for myself:

- One commit produces one tag. The tag is derived from the commit, never chosen by hand.
- A tag is never pushed twice. If the code changes, the commit changes, so the tag changes.
- `latest` is never used. It tells you what is newest, not what is running, and there is nothing specific to roll back to.
- A deployment only counts as successful if the health check sees the exact tag it deployed, not merely "something answered".

I wanted four independent ways to answer "which version is live?", so that no single broken page can hide the truth:

1. The footer of the page shows the frontend version and the backend version side by side.
2. `GET /api/version` answers with the version baked into the backend image.
3. `GET /version.txt` is served by nginx from the file written at build time.
4. `docker compose ps` on the server lists the image tag of every running container.

There is a fifth, for the audit trail: `/opt/formflow/deploy-history.log`, one line per deploy or rollback, written by the script itself.

**The rollback procedure, step by step.** This is the procedure as designed, before I ran it:

1. Before any new container starts, `deploy.sh` copies the tag that is currently live into a file called `previous_tag`.
2. It then points `.env` at the new tag and starts the new containers.
3. It polls `/api/health` and then `/api/version` for up to sixty seconds.
4. If the version it reads is not the tag it deployed, it calls itself again with the action word `ROLLBACK` and the saved tag.
5. `./rollback.sh` does the same thing on demand: given no argument, it reads `previous_tag` and hands it to `deploy.sh`; given a tag, it uses that tag instead.

The important detail is step 1. If the outgoing tag were recorded *after* the new containers had started, a deploy that died halfway through would leave no record of what had been working, which is exactly the moment you need the record most.

### 2.3 Secrets handling plan

A secret is a value that gives access to something: a password, a token, a private key. The plan was to decide, in advance, every place each one would be allowed to exist.

| Secret | On my computer | In GitHub | On the server |
|---|---|---|---|
| Database password | `.env` in the project folder, which is listed in `.gitignore` | Repository secret `DB_PASSWORD` | `/opt/formflow/.env`, written by `env-sync.sh` with permissions 600 |
| Docker Hub access token | Held by Docker Desktop after `docker login` | Repository secret `DOCKERHUB_TOKEN` | Not present. The images are public, so the server pulls without logging in. |
| SSH private key for the server | `~/.ssh/formflow-ec2.pem`, permissions restricted | Repository secret `VM_SSH_PRIVATE_KEY` | Not present. Only the public half sits in `~/.ssh/authorized_keys`. |
| Server address | Not a secret, it is a public IP address | Repository secret `VM_HOST` | It is the machine itself |
| Server host fingerprint | Trusted on first connection, then recorded | Repository secret `VM_HOST_FINGERPRINT` | It is the server's own host key |

Three rules came out of that table.

No secret is hardcoded in a Dockerfile, in a compose file, or anywhere else in the repository. A secret written into a file that is committed is a secret you have published; it does not matter that the repository is small or that nobody looks at it.

The database password exists in exactly three places, and `env-sync.sh` refuses to deploy if the copy in GitHub and the copy on the server disagree. A mismatch therefore fails loudly at the start of a deploy, in one line, instead of quietly breaking the application later when the database refuses the connection.

The server is trusted by fingerprint, not by address. The pipeline will not send a deploy to whatever answers on that address; it compares the host key it finds against the fingerprint stored in `VM_HOST_FINGERPRINT` and stops if they differ. An address can be reused by somebody else after a rebuild, and a key cannot.

### 2.4 Where the build departs from the worksheet

Two decisions changed once I started, and I am recording both rather than letting them look like oversights.

I chose a `t3.small` instance rather than the smallest available size, as a precaution rather than after a failure: three containers, a database and the operating system all share the machine, and I wanted headroom rather than the floor of what works. The server only pulls ready-built images, so the margin is for running the application, not for compiling it. I also chose the x86_64 processor family, because the compose file pins `platform: linux/amd64` — that is the architecture Docker builds for on my Windows laptop — so an ARM machine would have refused to run the images.

The pin itself is there to make the target explicit rather than implied. Without it, Docker builds for whatever the machine happened to be, and an image built on an ARM laptop would be published under a perfectly good tag and then fail on the server with `exec format error`, at the worst possible moment and with an error message that does not mention architecture. One line in the compose file means the build target is a decision I made, not a property of the machine I happened to use.

Port 22 (SSH) is open to `0.0.0.0/0`, meaning any address on the internet, because the pipeline deploys from GitHub's runners and their addresses are not fixed. That is a real weakness rather than a design preference, and it is discussed in section 8.

## 3. Tools and words

I use a lot of short words in this document that mean something specific, so here is what each one means in my own terms. Where a word is an abbreviation, the full name comes first and the plain meaning comes second.

| Word | Full name | What it means here |
|---|---|---|
| API | Application Programming Interface | The set of addresses the backend answers on, such as `/api/version`. It is how one program talks to another. |
| AWS | Amazon Web Services | The cloud provider I rent the server from. |
| AMI | Amazon Machine Image | The starting disk for a virtual machine. It decides which operating system you get. |
| CI/CD | Continuous Integration and Continuous Deployment | Every push is built and tested automatically, and a passing build is shipped to the server without a person copying files. |
| CLI | Command Line Interface | A program you drive by typing commands instead of clicking. `aws` and `git` are CLIs. |
| Container | — | A running process with its own filesystem and network, isolated from everything else on the machine. It shares the host's kernel, which is why it starts in under a second. |
| CPU | Central Processing Unit | The processor. `t3.small` has two virtual CPUs. |
| DNS | Domain Name System | The system that turns a name like `example.com` into an IP address. I do not use a domain name; I use the address directly. |
| Docker Compose | — | A tool that reads one YAML file describing several containers and starts them together, in order, on the right networks. |
| Docker Hub | — | The public registry where my images are stored. |
| EC2 | Elastic Compute Cloud | The AWS service that rents you a virtual machine. It is not a container service, despite the word "elastic". |
| EIP | Elastic IP | A public IP address that stays the same when the machine stops and starts. Without one, every restart hands you a new address. |
| `.env` | environment file | A plain text file of `NAME=value` lines that the containers read at start-up. It is not committed to Git. |
| Fingerprint | — | A short hash of a server's public key. Comparing it is how SSH knows it is talking to the machine it expects. |
| Flask | — | A small Python web framework. It turns a function into a URL. |
| gunicorn | — | The program that runs the Flask application properly, with several workers and a real socket. |
| Health check | — | A request to a known address asking "are you actually working?". Mine asks `/api/health`, which also proves the database connection, and then `/api/version`, which proves *which* build is answering. |
| HTTP | Hypertext Transfer Protocol | The language a browser and a web server speak. Port 80 is its default port. |
| HTTPS | HTTP Secure | The same, encrypted with TLS. Not used here; see section 8. |
| IAM | Identity and Access Management | How access to an AWS account is controlled. I did not create any access keys for this project. |
| Image | — | The frozen, read-only package a container is created from. One image can start many containers, and the image never changes after it is built. |
| IP address | Internet Protocol address | The number that identifies a machine on a network. Mine is `13.62.42.190`. |
| JSON | JavaScript Object Notation | The text format the API answers in, for example `{"version":"sha-dadfa8e"}`. |
| Kernel | — | The core of an operating system. Containers share the host's kernel; virtual machines each have their own. |
| nginx | — | The web server that serves the page and forwards `/api` requests to the backend. |
| Pipeline | — | The automated sequence in GitHub Actions that builds, tests, pushes and deploys. Each group of steps is a *job*, and jobs run on GitHub's temporary machines called *runners*. |
| PostgreSQL | — | The relational database, often shortened to Postgres. Version 16 here. |
| Proxy | — | A server that forwards a request to another server on the client's behalf. nginx proxies `/api` to the backend. |
| RAM | Random Access Memory | Working memory. Three containers and the operating system share it, which is part of why the instance is not the smallest size. |
| Registry | — | A server that stores images and hands them out by name and tag. Docker Hub is the one I use. |
| Rollback | — | Returning to the last version known to work. It is a deployment in the opposite direction, not a repair. |
| Runner | — | The temporary machine GitHub creates to run a job. It is thrown away afterwards. |
| SHA | Secure Hash Algorithm | The algorithm Git uses to fingerprint a commit. `sha-65fc048` means "the commit with this fingerprint". |
| SSH | Secure Shell | The encrypted remote terminal. A *key pair* has a private half that stays on my computer and a public half that sits on the server. |
| SQL | Structured Query Language | The language used to talk to the database. |
| Tag | — | The label after the colon in an image name, for example `formflow-frontend:sha-dadfa8e`. It is how you ask for one specific build rather than whichever is newest. |
| TLS | Transport Layer Security | The encryption behind HTTPS. Not used here; the brief requires port 80 only. |
| URL | Uniform Resource Locator | A web address. |
| VM | Virtual Machine | A whole computer, with its own kernel, running inside a larger physical machine. Mine is rented from AWS. |
| Volume | — | Storage that lives outside a container, so the data survives the container being deleted. The database keeps its files in `db_data`. |
| WSL | Windows Subsystem for Linux | The Windows feature that lets Docker run Linux containers on a Windows laptop. |
| x86_64 / ARM | — | Two processor families. `x86_64` is the one my images are built for; `arm64` (ARM) is the other. |
| YAML | YAML Ain't Markup Language | The indentation-based format used by the compose files and the workflow files. |

Two more words that are not abbreviations but are easy to mix up, so they are worth a line each:

**Repository.** Two things share this name and I use both. In Git, the repository is the folder of code plus its whole history. In Docker, a repository is a named collection of image tags inside a registry, such as `markouwasola/formflow-backend`.

**Idempotent.** Running it twice gives the same result as running it once. `vm-setup.sh` is written to be idempotent on purpose, because a setup script you are afraid to re-run is a setup script you will eventually get wrong.

## 4. Build log

This is the work in the order I did it, with the problems included. Where a screenshot would be needed, it is here. The two failures I did not manage to capture say so in the text rather than being staged for the camera.

### 4.1 Setting up Docker on my laptop

Docker has two halves and both have to be working. One is the Docker Desktop application, which runs the engine that actually starts containers. The other is the `docker` command in a terminal, which is only a remote control for that engine. Almost every confusing Docker error I hit came from one half working and the other half not.

I installed Docker Desktop, then checked the three things that matter, in order of what they prove:

```
docker --version                                   # the command exists
docker info --format '{{.ServerVersion}}'          # the engine is running
docker run hello-world                             # an image can be downloaded and started
```

The first only proves something is on the PATH (the list of folders Windows searches for a command). The second proves the engine is awake and can be talked to. The third is the only one that proves a container can genuinely start.

SCREENSHOT NEEDED: d2-docker-works.png - The terminal showing `docker --version`, the engine version from `docker info`, and the "Hello from Docker!" message

SCREENSHOT NEEDED: d2-docker-desktop.png - Docker Desktop open with the engine running

Getting to those two screenshots took four separate failures: the command not recognised, an installer prerequisite error, a connection error to the Docker engine, and the Windows hypervisor not running. Each one is written up in section 6 with what I checked and what fixed it, because they are the same four problems anybody setting this up on a fresh Windows laptop will meet.

The lesson I took from that afternoon is that doing is how you find out whether you know something. In class I was confident this would be easy. On my own machine it needed a lot of searching, and the errors were not the ones I would have guessed.

### 4.2 Running the three tiers locally

The instructor supplied a starter folder containing the application, so the language and framework choices were made for me and were not something I designed. My job was to get the three parts running together, and to prove that only one of them is reachable.

I copied that folder into my capstone repository so that the code, the build log and the screenshots all lived in one history. Then I created the `.env` file: my Docker Hub username, the database name, the database user, a long random password, and port 80. `.env` is listed in `.gitignore`, so Git never sees it.

```
docker compose up --build -d      # build both images, start three containers in the background
docker compose ps                 # read the health and the published port of each
```

SCREENSHOT NEEDED: s05a-compose-up-build.png - The terminal running `docker compose up -d --build`, showing the images being built and the three containers being created

SCREENSHOT NEEDED: s05b-compose-ps-healthy.png - `docker compose ps` showing db and backend as `healthy`, frontend up on `0.0.0.0:80`, and the backend and database with no host port

Then I opened `http://localhost`, typed a name, an email address and a message, and pressed Send. The message was saved and came back under "Latest messages", and the footer showed `local-dev` for both the frontend and the backend. `local-dev` is simply the tag I used for local builds, so that a local run can never be mistaken for a real deployment.

SCREENSHOT NEEDED: 01-app-running-localhost.png - The FormFlow page at `http://localhost` with a saved message showing under "Latest messages", and the footer showing `local-dev` for both the frontend and the backend

Then the four checks that matter, from the terminal:

```
curl http://localhost/api/health
curl http://localhost/api/version
curl -m 5 http://localhost:5000/api/health
docker compose ps
```

SCREENSHOT NEEDED: 02-health-and-closed-port.png - The terminal showing a 200 from `/api/health` with `"database":"up"`, the `/api/version` reply, and the failure of the request to port 5000

The third command is the interesting one, because it is supposed to fail. On my laptop it failed with a refused connection, which means the operating system actively said no. That is the proof that the backend publishes no port: a refused connection means nothing is listening on that address from outside.

Two things I did not expect, and would not have believed before running it:

`docker compose down` keeps the data. The database writes to the `db_data` volume, so stopping and removing the containers leaves the messages behind. Only `docker compose down -v` deletes the volume, and I have never needed to type that.

The footer is not decoration. It is one of the four ways to answer "which version is running?", and it reads from the same string the image was built with, so it cannot be right about the frontend and wrong about the backend without saying so out loud.

### 4.3 Tagging, building and pushing the images

A tag is the label after the colon in an image name, and mine is never chosen by hand. It comes from the commit:

```
git rev-parse --short=7 HEAD        # prints 42f69c5, so the tag is sha-42f69c5
```

Then the images are built with the tag passed in as a build argument, so the version is written into them at build time:

```
$env:IMAGE_TAG="sha-42f69c5"
docker compose build
docker images
```

SCREENSHOT NEEDED: s06a-docker-images-sha-tags.png - `docker images` listing both FormFlow images under three commit tags — `sha-42f69c5`, `sha-dadfa8e`, `sha-65fc048` — so the tag is visibly baked into the build

I logged in to Docker Hub with an access token rather than my account password, because a token can be revoked on its own without changing anything else, and then pushed both images:

```
docker login --username markouwasola --password-stdin
docker compose push
```

The first push was done with those two commands. Once the pipeline worked, the push moved into job 1, so there is no separate picture of `docker compose push`: the evidence for it is the green push step in `s11b` and the three tags that exist on Docker Hub in `s06c`. Running it by hand again at the end would have risked overwriting a pipeline-built image with a laptop-built one under the same tag, which is the ambiguity the tagging weakness in section 8 is about.

SCREENSHOT NEEDED: s10-github-commit-history.png - The repository's commit history, with the 6 December commit `65fc048` visible below the later documentation commits

The Docker Hub repositories did not exist yet. The first push created them, which is convenient and slightly alarming: a push can create a public repository without asking. I checked afterwards, without logging in, that both tags were readable, because the server pulls them anonymously and a private repository would have failed at deploy time on the server rather than at push time on my laptop.

SCREENSHOT NEEDED: 05-dockerhub-tags.png - The `formflow-frontend` repository on Docker Hub showing the two `sha-` tags that existed when this was taken; the third, `sha-42f69c5`, arrived later with the pipeline and is shown in `s06c`

SCREENSHOT NEEDED: 05b-dockerhub-backend-tags.png - The `formflow-backend` repository on Docker Hub showing the same two `sha-` tags

SCREENSHOT NEEDED: s06c-dockerhub-public-label.png - Both Docker Hub repositories side by side, each listing three `sha-` tags — `sha-42f69c5`, `sha-dadfa8e`, `sha-65fc048` — with the Public view label visible on each

At that point the registry held exactly two versions of each image, and no `latest` at all. By the end it held three, one for every commit that was ever released, and still no `latest`. That matters later: a rollback is only possible if the old image still exists somewhere, and nothing is ever overwritten, so the way back does not depend on the server keeping an old copy.

The one thing that went wrong here is the incident in section 7: I pasted a Docker Hub token into a PowerShell window whose login prompt had already exited. It was on screen, in the scrollback, in the shell history and in a screenshot. I revoked it within minutes. Writing that down as a formal incident rather than a footnote was a deliberate choice, and section 7 explains what I checked afterwards.

### 4.4 The AWS EC2 server and its one-time setup

The brief asks for a Linux virtual machine, reachable on port 80, and does not name a provider. I used AWS EC2 (Elastic Compute Cloud), which is the AWS service that rents you a virtual machine, for three practical reasons.

It gives me a real Ubuntu server with an SSH login and a public IP address, which is exactly what the brief describes and exactly what my scripts assume. It gives me a firewall I control at the provider level (a security group) as well as the container-level boundary, so the "port 80 only" claim can be enforced twice. And it bills by the hour, which means a server I no longer need can be terminated rather than left running quietly.

The machine is `t3.small` with an x86_64 processor, running Ubuntu 24.04. I attached an Elastic IP (EIP) to it, which is an address that survives a stop and start. Without one, every restart would hand me a new address and every bookmark, screenshot and secret would need updating.

SCREENSHOT NEEDED: s07a-ec2-instance-running.png - The EC2 console showing the instance named `formflow-vm`, state `Running`, instance type `t3.small`, with the Elastic IP attached to it

SCREENSHOT NEEDED: s07b-security-group-ports-80-22.png - The `formflow-sg` security group rules, showing port 80 and port 22 inbound, and nothing else

SCREENSHOT NEEDED: s07c-elastic-ip.png - The Elastic IP page showing the address associated with the instance

The one-time setup, run once on the fresh machine:

```
git clone https://github.com/markoluwasola/techcrush-capstone-project.git
cd techcrush-capstone-project
bash deploy/vm-setup.sh
```

`vm-setup.sh` waits for the machine's first-boot tasks to finish, adds Docker's package source, installs Docker Engine and the Compose plugin, adds my login to the `docker` group, and creates `/opt/formflow`. It retries `apt` up to twenty times, because on a brand-new machine the first-boot updates hold the package lock and the first attempt usually fails for a reason that fixes itself in thirty seconds. It is safe to run twice.

SCREENSHOT NEEDED: s07d-vm-setup-output.png - The output of `vm-setup.sh`, showing the five numbered stages and ending with the Docker version and the reminder to log out and back in

After that script, the `docker` group membership exists but does not apply to the session I was already in. That is not a bug, it is how Linux groups work, and the fix is to log out and back in. If you forget, every `docker` command answers "permission denied" and it looks like a broken install.

The last setup step creates the server's `.env` once:

```
cd /opt/formflow
./make-env.sh
```

`make-env.sh` asks for my Docker Hub username and a database password, hides the password as I type it, asks for it twice, and writes `.env` with permissions 600, which means only my user can read it. The same password then goes into GitHub as the `DB_PASSWORD` secret, because the pipeline checks that the two match before it deploys anything.

SCREENSHOT NEEDED: s07e-make-env-prompts.png - `make-env.sh` asking for the Docker ID and the database password with nothing shown as it is typed (no password visible anywhere in the capture)

### 4.5 Deploying and verifying, including checks from outside the server

A deploy is one command on the server, inside `/opt/formflow`:

```
./deploy.sh sha-42f69c5
```

SCREENSHOT NEEDED: s08a-deploy-sh-output.png - A full `./deploy.sh` run: the listing of the deploy folder, the pull of all three images, the container start with db and backend `Healthy`, the health check and the closing `OK: sha-42f69c5 is live.` line with the JSON that confirms it

The output of that run looks like this:

```
== DEPLOY to sha-42f69c5 (current: sha-42f69c5) ==
-- Pulling images
-- Starting containers
-- Health check (up to 60s)
OK: sha-42f69c5 is live.
{"version":"sha-42f69c5"}
```

The two tags being equal is not a mistake: this was a re-run of the version already live, done to produce the evidence after the pipeline had deployed it. The deploy that actually changed the tag — `sha-65fc048` to `sha-dadfa8e` on 7 December — is in section 4.6, with its own capture.

Three things happened underneath those five lines, and they are the whole design in operation. Both images were pulled from Docker Hub by tag. The outgoing tag was written to `previous_tag` — but only when the tag actually changes, which is why a re-run of the same version cannot quietly destroy the way back. And the script refused to call the deploy a success until `/api/version` returned `sha-42f69c5`, which is the only test that can catch a container that started but is running a stale image.

Then the same checks from outside the server, from my own laptop, which is the same thing the pipeline's last step does:

```
curl -s -o NUL -w "%{http_code}`n" http://13.62.42.190/
curl -s http://13.62.42.190/api/version
curl -s http://13.62.42.190/version.txt
curl -s http://13.62.42.190/api/health
curl -s -o NUL --max-time 8 http://13.62.42.190:5000/api/health
```

SCREENSHOT NEEDED: s09-outside-curl-checks.png - The terminal on the laptop showing HTTP 200 for `/`, the same tag from `/api/version` and `/version.txt`, `"database":"up"` from `/api/health`, and the port 5000 request failing with curl exit code 28

The last command must fail, and the exit code tells you how. Exit code 28 means curl gave up waiting: the packets were dropped by the firewall, so nothing answered at all. Exit code 7 would mean the machine answered to say no. Both mean the port is closed to the internet, and on the server I got 28 while on my laptop I had got 7 during local testing, because the AWS firewall drops while Windows refuses. I write the difference down because "the command failed" is not evidence; the reason it failed is the evidence.

SCREENSHOT NEEDED: 04-deploy-proof.png - The four lines of `deploy-history.log` read on the server, together with an `/api/version` reply fetched over the server's own loopback, so the recorded tag and the answering tag can be compared

That capture is the whole claim in one picture. The server says what it deployed, the application says what it is running, and they are the same string. It was taken through an SSH session, so the `curl` inside it runs on the server; the same check from my laptop is the one above.

And the same claim in a browser, from a machine that has never seen the server:

SCREENSHOT NEEDED: 03-public-app-ec2.png - The FormFlow page open at `http://13.62.42.190` with a saved message and the footer showing `sha-dadfa8e` for both the frontend and the backend

The footer is the cheapest possible dashboard. The frontend version comes from the file baked into the nginx image, the backend version comes from a live API call, and if those two ever disagree it is visible in one screenshot without a terminal open.

### 4.6 Rolling back

A rollback that has never been performed is only a paragraph in a document, so I performed one on the real server and kept the record. The sequence was:

1. Confirm the server had one version live and no `previous_tag` file. That is the correct starting state: the first deploy has nothing to go back to.
2. Build and push a second real version, `sha-dadfa8e`, from commit `dadfa8e`, so there were two genuine tags to move between.
3. `./deploy.sh sha-dadfa8e` on the server, which recorded the outgoing tag automatically.
4. Check `/api/version` and confirm the new tag was live.
5. `./rollback.sh` with no argument, which read `previous_tag` and handed it to `deploy.sh` with the action word `ROLLBACK`.
6. Check `/api/version` again from my laptop, to confirm the public address had gone back.
7. `./deploy.sh sha-dadfa8e` once more, so the demo ends in the state the submission should be in.
8. Read `deploy-history.log` and keep the lines.

That sequence moved between the first two versions. On 12 December I repeated the pair against a tag that had arrived from GitHub rather than from my laptop, because a rollback performed on the machine that built the image is not quite the same claim. `./rollback.sh` went back to `sha-dadfa8e`, and `./deploy.sh sha-42f69c5` brought it forward again, with the public check confirming the tag each time. The capture below is that pair in one frame.

SCREENSHOT NEEDED: s08b-rollback-sh-output.png - A rollback and the return in one frame: `Using previous_tag: sha-dadfa8e` and `OK: sha-dadfa8e is live.`, then `== DEPLOY to sha-42f69c5 (current: sha-dadfa8e) ==` and `OK: sha-42f69c5 is live.`, each followed by its own JSON confirmation

SCREENSHOT NEEDED: 07-rollback-proof.png - The `ROLLBACK sha-65fc048 OK` line from `deploy-history.log`, the tag held in `previous_tag`, and the `/api/version` reply after returning forward from it

The four lines taken on 7 December, before the pipeline added a fifth, are the record of the project's hand-run deployments, copied from the server:

```
2026-12-06T22:40:41Z DEPLOY sha-65fc048 OK by=ubuntu run=manual
2026-12-07T23:37:39Z DEPLOY sha-dadfa8e OK by=ubuntu run=manual
2026-12-07T23:37:51Z ROLLBACK sha-65fc048 OK by=ubuntu run=manual
2026-12-07T23:38:02Z DEPLOY sha-dadfa8e OK by=ubuntu run=manual
```

Read them in order: the first version went live on 6 December; a second version went live twenty-five hours later; twelve seconds after that the server went *back* to the first version, which is the rollback; and eleven seconds after that it went forward again. Every line says `OK` because the health check confirmed the exact tag each time. The `run=manual` at the end of each line means a person ran it, and section 4.7 is where that matters.

By the end of the project a fifth line had joined them, and its `run=` field holds a GitHub run id instead of the word `manual`. That field is the cheapest way to tell an automated deploy from a typed one in a single file, and it is the difference the pipeline was built to make.

The proof at the application level, before and after:

```
after ./rollback.sh
$ curl -s http://13.62.42.190/api/version
{"version":"sha-65fc048"}

after ./deploy.sh sha-dadfa8e
$ curl -s http://13.62.42.190/api/version
{"version":"sha-dadfa8e"}
```

Two things about the rollback are worth stating clearly, because they are the two a reviewer should test.

The database is not rolled back. The `db_data` volume is never touched by either script, which is exactly why a code rollback is safe: the data is separate from the image. A schema change would need its own plan and its own backup, because no image tag can undo a dropped column.

The rollback runs the same code path as a deploy. `rollback.sh` is a thin wrapper that reads a tag and calls `deploy.sh` with a different action word, so going backwards exercises exactly the same pull, the same health check and the same log line. One script, one health check, one place where a mistake can live. A separate rollback script that nobody had ever run would be the weakest thing in the system.

### 4.7 The CI/CD pipeline, job by job

There are two workflow files. `ci-cd.yml` runs automatically on a push to `main`, and does the build and deploy. `rollback.yml` is manual, and exists so that going backwards does not depend on me finding a terminal.

**`ci-cd.yml`, job 1: build, test, push.** Eleven steps, in this order, and the order is the argument:

1. **Get the code.** A checkout of the repository at the commit being built.
2. **Check that all seven secrets exist.** A short script that prints the *names* of any missing secrets and stops. Nothing has been built at this point, so a configuration mistake costs three seconds instead of a four-minute build that fails at the end.
3. **Work out the version tag and the test settings.** `TAG="sha-${GITHUB_SHA::7}"`, plus a generated throwaway database password for this run only, masked in the log.
4. **Log in to Docker Hub**, with the token passed on standard input rather than typed at a prompt.
5. **Build both images.**
6. **Start the whole application on the runner**, with the throwaway password, and wait for the health checks.
7. **Smoke tests** against `http://localhost:8080`: health is 200 and the database is up, the backend reports the tag, the frontend reports the tag, an entry can be written and read back, and an empty entry is rejected with 400.
8. **Show the container logs, only if something failed.** A failing step otherwise leaves no evidence of why, and the runner is deleted afterwards.
9. **Remove the throwaway copy**, including its volume, so the next run starts clean.
10. **Push the images to Docker Hub** — and the push only happens after the tests pass, and only on `main`.
11. **Write the summary**, which is where the deployed tag is named in the run's own summary page.

That ordering is why the images on Docker Hub are trustworthy. Nothing reaches the registry that has not already started and answered on the runner.

**`ci-cd.yml`, job 2: deploy.** This job declares `needs: build-test-push`, which is the single most important line in the file: a failed build cannot reach the server, and if job 1 fails, job 2 is *skipped* rather than failed. Its steps are:

1. Get the code.
2. Check that the tag has the right shape (`sha-` plus seven hexadecimal characters), so a malformed version can never be deployed.
3. Open SSH with the host fingerprint compared against `VM_HOST_FINGERPRINT` before anything is sent.
4. Copy the deploy scripts to `/opt/formflow` — never the `.env`.
5. Confirm the `DB_PASSWORD` secret matches the server's `.env`, and stop if it does not.
6. Run `deploy.sh` with the tag, and record the GitHub run id in the log line.
7. Check the public address from outside the server, against that same tag.
8. If that public check failed, run `rollback.sh` on the server. That is the second safety net: the script rolls back when the container is unhealthy, and the pipeline rolls back when the public address does not answer with the new tag.
9. Print the tail of `deploy-history.log` into the run, so the audit trail is visible in GitHub rather than only on the server.
10. Write the summary.

**`rollback.yml`.** Manual, with one optional input: the tag to go back to. Leave it empty and the server uses `previous_tag`. It shares the same concurrency group as the CI/CD workflow, so a rollback can never run at the same time as a deploy, and it ends by checking the public address and printing the history, exactly like the deploy job.

Two smaller decisions in those files are worth pointing at.

The concurrency group is `formflow-deploy` with `cancel-in-progress: false`. That means two pushes queue behind each other instead of racing, and a deploy that has started is never cancelled halfway through by a newer one.

The workflow declares `permissions: contents: read`. The token GitHub hands a job is therefore incapable of writing to the repository, which limits what a mistake inside a step could do.

Now the part I have to be exact about, because it took nine runs and it is where the pipeline stopped being a diagram and became a system. The run history as GitHub reports it:

| Run | Commit | Result | Where it stopped |
|---|---|---|---|
| 1 | `bb67aa1` | failure | step 3, secrets check; deploy skipped |
| 2 | `6452e52` | failure | step 3, secrets check; deploy skipped |
| 3 | `e2f7310` | failure | step 3, secrets check; deploy skipped |
| 4 | `dadfa8e` | failure | step 3, secrets check; deploy skipped |
| 5 | `16ebfb1` | failure | step 3, secrets check; deploy skipped |
| 6 | `e0e27ac` | failure | step 3, secrets check; deploy skipped |
| 7 | `7c9fddd` | failure | step 3, secrets check; deploy skipped |
| 8 | `7c58d8c` | failure | step 3, secrets check; deploy skipped |
| 9, attempt 1 | `42f69c5` | failure | step 3, secrets check; deploy skipped |
| 9, attempt 2 | `42f69c5` | failure | step 4, Docker Hub login: `unauthorized: incorrect username or password` |
| 9, attempt 3 | `42f69c5` | **success** | job 1 in 42 s, job 2 in 45 s, `sha-42f69c5` deployed and checked from outside |
| 9, attempt 4 | `42f69c5` | success | re-run after the rollback test, to put the new tag back |

Three distinct faults, found in that order, and each one only visible once the previous was cleared:

1. **Nine runs died at the gate.** The seven required secrets did not exist on the repository's Secrets page. The gate named all seven, every time, and it was right every time.
2. **With the secrets in place, the login failed.** `docker login` answered `unauthorized: incorrect username or password`: the token stored in `DOCKERHUB_TOKEN` was the one I had revoked after the leak in section 7.1, not its replacement. The gate had done its job and passed the run on to a fault it could not see.
3. **With a live token, the whole thing worked.** Attempt 3 went green: job 1 built, started the application on the runner, ran its smoke tests against `localhost:8080`, and pushed both images; job 2 opened SSH against the pinned fingerprint, checked `DB_PASSWORD` against the server's `.env`, deployed, and then fetched the public address and compared the tag it returned with the tag it had just deployed.

That third run is what makes the earlier nine worth keeping in the table. A gate that has only ever passed is decoration; a gate with nine recorded refusals is a control that has been tested by reality.

Two details in the green run are worth reading correctly rather than assuming. The log line reads `Address checked: http://***` — GitHub masks any string that matches a secret value, and `VM_HOST` holds the address, so the address is redacted in the log while the check itself ran against it. And the run was attempt 3 because it was re-run twice with one value changed between attempts, which is the reason the history above is trustworthy: nothing went green by luck.

The live tag as I write this is `sha-42f69c5`, from commit `42f69c5`. The newest commit is `c060d34`, a comment-only change to `docker-compose.yml`, and it was pushed with `[skip ci]` in its message on purpose, so that the tag every screenshot in this document shows stayed where it was while the wording was corrected. That is a deliberate exception to "every push is built", made once, for the report rather than for the application.

**The rollback workflow, used for real.** `rollback.yml` was triggered once from the Actions page with the tag box left empty, which means "use `previous_tag`". It ran green in 24 seconds: it rolled the server back to `sha-dadfa8e`, read back which tag was live, and checked the public address from outside. Getting back to `sha-42f69c5` was then done by re-running the CI/CD deploy job rather than by typing a command on the server, so both directions of the move went through a workflow and neither depended on me remembering the tag.

SCREENSHOT NEEDED: 06-pipeline-gate.png - A failed run open on the annotation "Missing GitHub Actions secrets", with job 1 stopped at step 3 and job 2 skipped

SCREENSHOT NEEDED: s11b-job1-steps.png - Job 1's full step list on run 9, every step green apart from the conditional log step, which is skipped because nothing failed: the secrets check passing, the tag being derived, the Docker Hub login, both images built, the application started on the runner, the smoke tests and the push

SCREENSHOT NEEDED: s11c-job2-steps.png - Job 2 on the same run, all of its steps green, ending with the public address checked against the tag that was just deployed

SCREENSHOT NEEDED: s11d-secrets-page.png - The repository's Actions secrets page with the seven required secret *names* visible, plus one unrelated name, and no values anywhere on screen

SCREENSHOT NEEDED: s11a-actions-green-run.png - Run 9 as GitHub summarises it: both jobs green, one minute thirty-three seconds, deployed tag named in both job summaries

SCREENSHOT NEEDED: s11e-rollback-workflow-run.png - The Rollback workflow's first run, green in 24 seconds, with the steps that rolled the server back, read the live tag and checked it from outside

### 4.8 The clean-clone check

The last piece of evidence is the one that is easiest to forget: that the repository is complete on its own, without my laptop.

```
cd $env:TEMP
git clone https://github.com/markoluwasola/techcrush-capstone-project.git capstone-clean-check
cd capstone-clean-check
Copy-Item .env.example .env
docker compose config --quiet
docker compose -f docker-compose.prod.yml config --quiet
Get-ChildItem backend\Dockerfile, frontend\Dockerfile, docker-compose.yml, .github\workflows\ci-cd.yml | Select-Object Name
cd ..
Remove-Item -Recurse -Force capstone-clean-check
```

`docker compose config --quiet` prints nothing when the file parses *and* every `${VAR}` reference resolves. Silence is the pass condition. That is a stricter test than opening the file, because it fails on a missing variable, which is the mistake that would otherwise show up as a container that refuses to start on somebody else's machine.

SCREENSHOT NEEDED: s13-clean-clone-pass.png - The clone, the two silent `config --quiet` runs, and the four required files listed, ending with no error

SCREENSHOT NEEDED: d1-folder-structure.png - The project folders and files as created in VS Code, before the application was split into frontend and backend

SCREENSHOT NEEDED: d1-github-repo.png - The same folder structure on GitHub, so the local tree and the published tree can be compared

The value of this check is that it is the only one that does not depend on my machine being right. Everything else I have shown could, in principle, be an accident of my laptop. A fresh clone either builds or it does not.

## 5. Code and configuration

Ten files carry this project. For each one I show the lines that matter, say why they are written that way, link to the whole file on GitHub so nothing looks hand-picked, and leave a slot for the file open in VS Code with line numbers.

### 5.1 backend/Dockerfile

```dockerfile
FROM python:3.12-slim

ARG APP_VERSION=unknown
ENV APP_VERSION=${APP_VERSION} \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .

RUN useradd --create-home appuser
USER appuser
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--preload", "app:app"]
```

Why it is written this way. `ARG APP_VERSION` is the version arriving at build time, and turning it into `ENV` means the running container carries the same string the build started with. That is the mechanism behind every version claim in this document, so it is the first thing I would explain to anybody reading the file.

The order of the layers is deliberate: `requirements.txt` is copied and installed *before* `app.py`, so editing the application code reuses the cached dependency layer and the rebuild takes seconds instead of minutes.

The last two lines are about blast radius. A container that is compromised while running as `root` is a much worse afternoon, so the image creates an ordinary user and switches to it. And gunicorn with `--preload` creates the database table once in the master process rather than once per worker, which is why the table creation in `app.py` can run safely at import.

`backend/Dockerfile` on GitHub: `https://github.com/markoluwasola/techcrush-capstone-project/blob/main/backend/Dockerfile`

SCREENSHOT NEEDED: s12-vscode-backend-dockerfile.png - `backend/Dockerfile` open in VS Code with line numbers visible

### 5.2 frontend/Dockerfile

```dockerfile
FROM nginx:1.27-alpine
ARG APP_VERSION=unknown
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html /usr/share/nginx/html/index.html
RUN echo "${APP_VERSION}" > /usr/share/nginx/html/version.txt
EXPOSE 80
```

Why it is written this way. This is eleven lines in total, and one of them is the reason the whole version story works on the frontend: `RUN echo` writes the build argument into a file inside the image. When the container runs, nginx serves that file at `/version.txt`. The version is therefore a fact about the image, not a variable somebody can forget to set. The base is `nginx:1.27-alpine`, a small Linux distribution, because a web server that only has to serve one page has no reason to carry a large image.

`frontend/Dockerfile` on GitHub: `https://github.com/markoluwasola/techcrush-capstone-project/blob/main/frontend/Dockerfile`

SCREENSHOT NEEDED: s12-vscode-frontend-dockerfile.png - `frontend/Dockerfile` open in VS Code with line numbers visible

### 5.3 docker-compose.yml

```yaml
  frontend:
    image: ${DOCKERHUB_USER}/formflow-frontend:${IMAGE_TAG}
    build:
      context: ./frontend
      args:
        APP_VERSION: ${IMAGE_TAG}
    ports:
      - "${HTTP_PORT:-80}:80"
    depends_on:
      backend:
        condition: service_healthy
    networks:
      - frontend_net

networks:
  frontend_net:
  backend_net:
    internal: true
```

Why it is written this way. This is the local development file, so it builds the images instead of pulling them, and it tags them from `IMAGE_TAG`. The `ports` line is the only published port in the whole system, and it appears exactly once. `depends_on` with `condition: service_healthy` is not decoration either: the frontend waits until the backend is genuinely healthy before it starts, and the backend waits for the database the same way, which is the difference between "it usually works" and "it works in the same order every time". `internal: true` on `backend_net` is what removes the database's route to the internet.

`docker-compose.yml` on GitHub: `https://github.com/markoluwasola/techcrush-capstone-project/blob/main/docker-compose.yml`

SCREENSHOT NEEDED: s12-vscode-docker-compose-yml.png - `docker-compose.yml` open in VS Code with line numbers visible

### 5.4 docker-compose.prod.yml

```yaml
  backend:
    image: ${DOCKERHUB_USER:?DOCKERHUB_USER is not set in .env}/formflow-backend:${IMAGE_TAG:?IMAGE_TAG is not set in .env}
    restart: unless-stopped
    depends_on:
      db:
        condition: service_healthy
    networks:
      - frontend_net
      - backend_net

  frontend:
    ports:
      - "${HTTP_PORT:-80}:80"
```

Why it is written this way. The production file has no `build:` section at all. It runs the exact images that the pipeline published, addressed by tag, which is what makes the server's behaviour reproducible: the server never compiles anything, it only runs a name.

The `${VAR:?message}` syntax is the part I would keep in every compose file I ever write. If a variable is missing, the containers refuse to start and print which one, so a missing password is a startup error in plain English rather than a container that starts with an empty password and fails mysteriously later. The message even says where to look.

`docker-compose.prod.yml` on GitHub: `https://github.com/markoluwasola/techcrush-capstone-project/blob/main/docker-compose.prod.yml`

SCREENSHOT NEEDED: s12-vscode-docker-compose-prod-yml.png - `docker-compose.prod.yml` open in VS Code with line numbers visible

### 5.5 backend/app.py — health and version

```python
APP_VERSION = os.environ.get("APP_VERSION", "unknown")

@app.get("/api/version")
def version():
    return jsonify(version=APP_VERSION)

@app.get("/api/health")
def health():
    """Health check that queries the database."""
    try:
        with closing(get_conn()) as conn, conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        return jsonify(status="ok", database="up", version=APP_VERSION), 200
    except Exception:
        return jsonify(status="error", database="down", version=APP_VERSION), 503
```

Why it is written this way. The health check runs a real query. A check that returns 200 as soon as the process is alive would call a container healthy while its database was unreachable, and then start the frontend against a broken application. `SELECT 1` costs nothing and proves the connection works. Returning 503 instead of 200 when it fails is what lets Docker's own health check and the deploy script agree on the same verdict.

Including `version` in the health reply means one request answers both questions: is it working, and which build is working. That is why `deploy.sh` can be strict without being complicated.

`backend/app.py` on GitHub: `https://github.com/markoluwasola/techcrush-capstone-project/blob/main/backend/app.py`

SCREENSHOT NEEDED: s12-vscode-backend-app-py.png - `backend/app.py` open in VS Code with line numbers visible, with the version and health endpoints on screen

### 5.6 frontend/nginx.conf

```nginx
    resolver 127.0.0.11 valid=10s;

    location /api/ {
        set $backend_upstream http://backend:5000;
        proxy_pass $backend_upstream;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location / {
        try_files $uri $uri/ =404;
    }
```

Why it is written this way. `127.0.0.11` is Docker's own DNS server, and `valid=10s` makes nginx re-check the name every ten seconds. That matters because the backend container is replaced on every deploy and gets a new internal address, so a proxy that resolved the name once at startup would keep pointing at a container that no longer exists. The comment in the file says the same thing in four words: "Docker DNS, re-checked every 10s".

Using a variable in `proxy_pass` is what makes nginx use that resolver at request time rather than at startup. The two `proxy_set_header` lines pass the real client address through, so the backend sees who actually made the request rather than seeing nginx.

`frontend/nginx.conf` on GitHub: `https://github.com/markoluwasola/techcrush-capstone-project/blob/main/frontend/nginx.conf`

SCREENSHOT NEEDED: s12-vscode-frontend-nginx-conf.png - `frontend/nginx.conf` open in VS Code with line numbers visible

### 5.7 .github/workflows/ci-cd.yml

```yaml
concurrency:
  group: formflow-deploy
  cancel-in-progress: false

permissions:
  contents: read

jobs:
  build-test-push:
    ...
      - name: Check that all 7 secrets exist
        run: bash .github/scripts/check-secrets.sh

      - name: Work out the version tag
        id: tag
        run: |
          TAG="sha-${GITHUB_SHA::7}"

  deploy:
    needs: build-test-push
    if: github.ref == 'refs/heads/main'
```

Why it is written this way. `needs: build-test-push` is the most important line in the file, because it means a failed build cannot reach the server. `TAG="sha-${GITHUB_SHA::7}"` is the versioning rule in executable form: no human decides the version, so no human can decide wrongly. The concurrency group means two pushes queue instead of racing, and `cancel-in-progress: false` means a deploy that has started is never cut in half by a newer one. `permissions: contents: read` limits what the job's own token can do, so a mistake inside a step cannot rewrite the repository.

The secrets check runs first, on purpose, and section 7.2 is the whole story of why.

`.github/workflows/ci-cd.yml` on GitHub: `https://github.com/markoluwasola/techcrush-capstone-project/blob/main/.github/workflows/ci-cd.yml`

SCREENSHOT NEEDED: s12-vscode-ci-cd-yml.png - `.github/workflows/ci-cd.yml` open in VS Code with line numbers visible

### 5.8 .github/workflows/rollback.yml

```yaml
on:
  workflow_dispatch:
    inputs:
      tag:
        description: "Version to go back to, like sha-1a2b3c4. Leave empty for the previous version."
        required: false
        default: ""
```

Why it is written this way. A rollback that requires a terminal is a rollback that happens late, so the workflow exists to make going backwards a two-click operation from a phone. Leaving the box empty is the common case and uses `previous_tag`; typing a tag is the deliberate case, for going back further than one step. The tag shape is validated before anything is sent to the server, so a typo fails in GitHub rather than halfway through a deploy.

`.github/workflows/rollback.yml` on GitHub: `https://github.com/markoluwasola/techcrush-capstone-project/blob/main/.github/workflows/rollback.yml`

SCREENSHOT NEEDED: s12-vscode-rollback-yml.png - `.github/workflows/rollback.yml` open in VS Code with line numbers visible

### 5.9 deploy/deploy.sh

```bash
TAG_RE='^sha-[0-9a-f]{7}$'
if ! [[ "$NEW_TAG" =~ $TAG_RE ]]; then
  echo "Refusing: '$NEW_TAG' is not a tag like sha-1a2b3c4 (sha- plus 7 characters). Nothing changed."
  exit 2
fi

if [[ "$CURRENT_TAG" =~ $TAG_RE ]] && [ "$CURRENT_TAG" != "$NEW_TAG" ]; then
  printf '%s\n' "$CURRENT_TAG" > previous_tag
fi

while [ "$(date +%s)" -lt "$deadline" ]; do
  if curl -fsS --max-time 3 "$HEALTH_BASE/api/health" >/dev/null 2>&1 \
     && curl -fsS --max-time 3 "$HEALTH_BASE/api/version" 2>/dev/null | grep -qF "$NEW_TAG"; then
    healthy=true
    break
  fi
  sleep 3
done
```

Why it is written this way. The script validates before it acts: a malformed tag is refused with the words "Nothing changed", and so is a missing `.env`, a missing Docker daemon and an unknown action word. Every refusal happens before anything is pulled, swapped or restarted, so an aborted deploy is a no-op.

The `previous_tag` line is the one I would point at in a review. It runs *before* the containers restart, so if the deploy dies halfway the file already points at the version that was working. And the health loop does not ask "is it up?" — it asks whether `/api/version` returns the exact tag that was just deployed. That is the only test that catches a container which started successfully but is running the old image.

`deploy/deploy.sh` on GitHub: `https://github.com/markoluwasola/techcrush-capstone-project/blob/main/deploy/deploy.sh`

SCREENSHOT NEEDED: s12-vscode-deploy-sh.png - `deploy/deploy.sh` open in VS Code with line numbers visible

### 5.10 deploy/rollback.sh

```bash
TARGET="${1:-}"
if [ -z "$TARGET" ]; then
  if [ -f "$APP_DIR/previous_tag" ]; then
    TARGET="$(cat "$APP_DIR/previous_tag")"
    echo "No tag given. Using previous_tag: $TARGET"
  else
    echo "No tag given and no previous_tag file. Usage: ./rollback.sh sha-1a2b3c4"
    exit 2
  fi
fi

exec "$HERE/deploy.sh" "$TARGET" ROLLBACK"
```

Why it is written this way. This file is deliberately thin. It resolves a tag — from the argument, or from `previous_tag` — and then hands control to the deploy script with the action word `ROLLBACK`. That means a rollback runs the same pull, the same health check and the same log line as a deploy, so there is no second, untested path through the system. The `exec` replaces the process rather than calling it as a child, so the exit code the caller sees is the deploy's own.

`deploy/rollback.sh` on GitHub: `https://github.com/markoluwasola/techcrush-capstone-project/blob/main/deploy/rollback.sh`

SCREENSHOT NEEDED: s12-vscode-rollback-sh.png - `deploy/rollback.sh` open in VS Code with line numbers visible

## 6. Challenges and how I solved them

These are the problems that actually cost me time, in the order they appeared. For each one: the symptom I saw, what I checked, what the cause turned out to be, and what fixed it. Most of the screenshots were taken at the time, which is why some show a laptop still in a broken state. The SSH one is the exception: it reproduces the failure with a deliberately broken copy of the key, and its caption says so.

### 6.1 "docker" is not recognised

**Symptom.** `docker --version` in PowerShell answered `docker : The term 'docker' is not recognized as the name of a cmdlet, function, script file, or operable program.`

**What I checked.** Whether the command existed at all, whether Docker Desktop was installed, and whether the terminal had been opened before the installation. A terminal inherits its PATH when it starts, so a window opened before an install cannot see the new program.

**Cause.** Docker was not installed yet. Nothing was broken; I had simply run the command before doing the work.

**Fix.** Install Docker Desktop, then open a **new** terminal, because the PATH change applies to new windows only.

**What I learned.** When a command "does not exist" on a machine where you are sure you just installed it, close the window first. It is the cheapest possible fix and it is usually the right one.

SCREENSHOT NEEDED: s04a-docker-not-recognized.png - PowerShell showing the exact `docker : The term 'docker' is not recognized...` error, with the command visible above it

### 6.2 The installer said "One prerequisite is not fulfilled"

**Symptom.** The Docker Desktop installer stopped with `One prerequisite is not fulfilled` and would not continue. No explanation of which prerequisite.

**What I checked.** I read the installer's log rather than guessing, and the missing piece was the Virtual Machine Platform, the Windows feature that lets a Linux kernel run under Windows.

**Cause.** A Windows feature Docker needs was switched off. On a fresh Windows 11 machine it is not always enabled, even though the hardware supports it.

**Fix.** In an **administrator** PowerShell: `wsl --install`. Then restart the laptop, then run the installer again, choosing the Per-user option and WSL 2. The order matters — the feature has to exist before the installer checks for it.

There is no picture for this one. The installer was dismissed before I thought to capture it, and a re-created screenshot would prove nothing. What I can show is the failure it produces when left alone, which is section 6.1: the command that exists on disk but is not on the path until the feature and a fresh window are both in place.

### 6.3 "failed to connect to the docker API"

**Symptom.** `docker run hello-world` failed with a message about not being able to connect to the Docker API at a named pipe.

**What I checked.** Whether the Docker Desktop window was actually open, and whether the engine had finished starting. The command was installed and the engine was not running, which is the combination that produces this error.

**Cause.** Docker Desktop was closed. The command is only a remote control; with the engine off there is nothing to control.

**Fix.** Open Docker Desktop, wait for it to report the engine is running, then run the command again.

**What I learned.** The two halves of Docker fail differently, and the error text tells you which half you are missing. "Not recognised" is the command; "cannot connect" is the engine. That one distinction saved me a lot of time afterwards.

SCREENSHOT NEEDED: s04c-docker-api-error.png - The `failed to connect to the docker API` error, and then the same `docker run hello-world` succeeding after Docker Desktop is started

### 6.4 "Windows hypervisor is not running"

**Symptom.** Docker Desktop refused to start, saying the Windows hypervisor was not running.

**What I checked.** Whether virtualization was enabled in the firmware — it was — and then the Windows boot setting that decides whether the hypervisor launches. That setting was `Off`.

**Cause.** Windows was not starting its hypervisor at boot, even though the hardware allowed it. This is a boot configuration value, not an application setting, so nothing in Docker's own settings could fix it.

**Fix.** In an administrator PowerShell: `bcdedit /set hypervisorlaunchtype auto`, then restart. My first restart changed nothing because I had not actually changed the setting yet; I checked the value after the reboot and it was still `Off`, which is how I knew the command had not applied.

**What I learned.** Verify the change, not the command. I typed something that looked right, restarted, and wasted a reboot because I never confirmed the setting had moved.

SCREENSHOT NEEDED: s04d-hypervisor-error.png - The `bcdedit /enum '{current}'` output showing `hypervisorlaunchtype` set to `Auto`, which is the check after the fix; the Docker Desktop error is not in this capture

### 6.5 The SSH key was rejected with "invalid format"

**Symptom.** `ssh -i formflow-ec2.pem ubuntu@13.62.42.190` refused the key with `invalid format`.

**What I checked.** The first line of the file, the number of lines, and the file's permissions. A private key is a text file with a header, a body wrapped across many lines, and a footer; SSH is strict about all three.

**Cause.** The key had been saved as one long line instead of a properly wrapped file, so SSH could not parse it. It was also readable by other users, which SSH refuses on purpose.

**Fix.** Rebuild the file with real line breaks, then restrict it: on Windows, `icacls .\formflow-ec2.pem /inheritance:r /grant:r "$($env:USERNAME):(R)"`; on Linux or macOS, `chmod 400 formflow-ec2.pem`.

**What I learned.** SSH refusing a readable key is not an obstacle, it is the feature. A private key that other accounts can read is not private.

The capture below is a reproduction rather than a photograph of the original failure: the broken key was deleted, so I recreated the condition with a deliberately corrupted copy and kept the real key out of the picture.

SCREENSHOT NEEDED: s04e-ssh-key-invalid-format.png - A deliberately broken copy of the key reproducing `invalid format`, and then the real key succeeding (no key content visible)

### 6.6 The pipeline stopped with "Missing GitHub Actions secrets"

**Symptom.** Run 1 stopped at step 3 after three seconds with `Missing GitHub Actions secrets:` and the names of all seven. Runs 2 to 8 did the same, each on a new commit. Run 9's first attempt did it again. Nine refusals, all identical, all naming the same seven secrets.

**What I checked.** First, the spelling of the seven names the script demands. Then which page the values had actually been saved on. GitHub has four places that look almost the same: repository **Secrets**, repository **Variables**, **Codespace** secrets, and **Environment** secrets. A variable is read as `vars.NAME`; a secret is read as `secrets.NAME`; an environment secret is visible only to a job that declares that environment.

**Cause.** The seven values were not on the repository's Secrets page at all. The page I had been assuming was configured held exactly one secret, and its name was not one of the seven the workflow reads. My belief was not "I used the wrong page"; it was the simpler and more embarrassing "I had already done it", and the page said otherwise.

**Fix.** Save all seven under Settings, Secrets and variables, Actions, on the **Secrets** tab, as **repository** secrets, with the names typed rather than copied so a hidden trailing space cannot slip in. With the seven in place, attempt 2 got past the gate in three seconds — and stopped again, forty seconds later, at `docker login`, because the token among those seven had been revoked during the incident in 7.1. That is a separate fault with a separate fix, and it is the reason the story does not end at this section.

**What I learned.** "I added it" and "the workflow can see it" are two different claims, and only the second one is testable. GitHub never shows a secret value again, not even to the owner, so there is nothing to read back and check. And passing the gate is not the same as the pipeline working: the gate only proves that values exist, not that they are alive. Section 7.2 is the formal write-up.

The page that proves the fix — the seven names listed and no values visible — is the one in section 4.7, next to the failed run it explains.

### 6.7 There was nothing to roll back to at first

**Symptom.** `./rollback.sh` refused, saying there was no tag and no `previous_tag` file.

**What I checked.** The contents of `/opt/formflow`. There was one tag deployed and no history, which is exactly what a first deploy leaves behind.

**Cause.** Not a bug. A first deploy has nothing behind it, so there is nothing to go back to. A rollback procedure cannot be demonstrated with one version in the registry.

**Fix.** Build and push a second real version, `sha-dadfa8e`, deploy it, and only then roll back. That is why the rollback task came after the publishing task and not before it.

**What I learned.** A rollback needs a second version the way a comparison needs two things. The test itself taught me that the procedure had a precondition I had not written down.

### 6.8 The footer said "unavailable" in one browser

**Symptom.** The page loaded, a message saved successfully, and the footer showed `unavailable` for both versions.

**What I checked.** I went to the API first, assuming the application was broken: `curl` returned `sha-dadfa8e` on all four addresses. Then I looked at the nginx access log, and the browser had never requested `/version.txt` or `/api/version` at all. So the server was fine and the request had never been made.

**Cause.** That browser blocked the plain-HTTP request to a bare IP address, and the footer fills itself exactly once, when the page loads. One failed request therefore left the word `unavailable` on screen permanently, with no retry and no error message.

**Fix.** A hard reload (`Ctrl + F5`) filled it in. The real fix is a retry with a visible error, which I have not made.

**What I learned, and did not act on.** A status display that fails once and never retries is a status display that lies. It is a five-line change, and I chose not to make it during the final week because it would have changed the running image and invalidated the screenshots that prove everything else. That is a trade-off I am naming rather than hiding, and it is the first thing on the list in section 8.

I did not capture the fault itself. By the time I went back for a photograph the footer had filled in and the condition would not come back, and a rebuilt "before" picture would have been a picture of something that never happened. What can be shown is the healthy state — both versions named, both agreeing on the same tag — which is what the footer looks like once the request succeeds, and which is also the check section 4.6 relies on.

SCREENSHOT NEEDED: s06f-footer-versions-live.png - The live page with the footer naming the frontend and backend versions, both on the same tag

## 7. Incident report

Two things went wrong that were serious enough to write up formally rather than mention in passing. One exposed a live credential. The other exposed two false beliefs about configuration, and it took three attempts before the pipeline ran green.

### 7.1 A Docker Hub access token on screen

**Symptom.** While preparing the first image push, a Docker Hub personal access token was typed into a PowerShell prompt instead of into the `docker login` password prompt. It appeared in plain text on screen, in the terminal scrollback, in the shell history file, and in a screenshot I had taken. Severity: medium. No service impact, but a live credential was exposed. Status: closed, token revoked, replaced and verified.

**Investigation trail.** I checked three things in order, because the order decides how much panic is warranted.

First, what the token could actually do. It had Read & Write scope on Docker Hub under my account, so a third party holding it could have pushed a modified image over `formflow-backend` or `formflow-frontend`, deleted tags, or read the contents of private repositories. It could not reach the server: the server trusts an SSH key pair, and Docker Hub plays no part in that. This is the part that made it worth writing up properly — the token was not a read-only key to a registry, it was a path to the running application, because the pipeline deploys whatever tag it is told to deploy.

Second, whether it had been used. The registry returned HTTP 200 for both `sha-65fc048` tags and the image digests matched my local builds, so nothing had been overwritten. `deploy-history.log` contained only the expected manual deploy at `2026-12-06T22:40:41Z`. What was live on the server was the tag I had built, and no unexpected login events appeared on the account.

Third, what would have to change so that the same mistake could not cost more next time. That produced the corrective actions at the end of this section.

**Root cause.** A prompt that has stopped listening looks exactly like a prompt that is waiting. `docker login` had already printed `error: password is required` and exited; the window still showed the prompt text, so the next paste went to a dead shell, which tried to run the token as a command and printed `CommandNotFoundException`. Nothing masked it, because nothing was reading it. Two things had to be true at once: the prompt had exited, and a secret was on the clipboard with no confirmation step.

**Fix, with before and after.** Before: the token was visible in the window, in the history file, and in a capture. After: the token was revoked in Docker Hub (Account settings, Personal access tokens, Delete — revocation is immediate and does not affect the account password), the line containing it was removed from `ConsoleHost_history.txt` (496 lines to 495, verified: zero remaining matches), a replacement with the same scope was issued, and I proved the replacement worked by re-pushing an existing tag and confirming the registry accepted it. The first successful deployment of `sha-65fc048` completed at 23:41.

| Corrective action | Status |
|---|---|
| Revoke the exposed token | Done |
| Issue and verify a replacement | Done |
| Remove the token from the shell history | Done |
| Never paste a secret without confirming the prompt is live | Adopted as a working rule |
| Use `--password-stdin` instead of the interactive prompt | Adopted in the pipeline and in scripts |
| Keep the token only in the GitHub secret and the local credential store | Done |
| Never include a terminal containing a secret in a screenshot | Adopted as a working rule |

**Design reflection.** The Phase 0 design made this failure less likely, but not impossible, and it made the consequences recoverable rather than permanent. The secrets plan required the token to exist in only two places and to be revocable instead of a password, so the fix was one click and a two-minute re-push rather than a credential reset across every system that used it. The versioning plan is what turned the incident into a check rather than a guess: because every image carries its commit tag and the server records every action in `deploy-history.log`, I could confirm within a minute that the registry still held the original `sha-65fc048` digests and that `/api/version` still reported that same tag, which is what proved nothing had been overwritten. The weakness the design did not cover was the human step in the middle: the login flow gives no signal that it has stopped listening, and my plan quietly assumed the operator would notice. If I redesigned it, I would remove the interactive prompt entirely and authenticate with `docker login --password-stdin` reading from the credential store, so a token can never be typed into a dead shell at all, and I would scope the token to the two repositories rather than the whole account, so that a leak costs less even when the human step fails.

### 7.2 A second incident: the pipeline that could not see its secrets

This one did not expose anything, and it is the more instructive of the two, because it is a chain of beliefs in which two out of three were false, and each false belief hid the next one.

**Symptom.** Every run of the CI/CD workflow stopped at step 3 in about three seconds with `Missing GitHub Actions secrets:` followed by the names of all seven secrets. That happened nine times: eight runs between 7 and 9 December, and the first attempt of the ninth run on 12 December. Job 2 was skipped every time, so nothing was built, nothing was pushed, and the server was never touched — which is why a week of red runs left the live site serving normally.

**Investigation trail.** I checked, in this order, and each check ruled something out.

*Are the names spelled correctly?* I compared the seven names in `check-secrets.sh` against the names I believed I had saved, character by character, including capital letters. The spellings were right, so this ruled out a typo — but that was as far as the check could go, because the page held one secret and it was not one of the seven. I read the match as confirmation when it was really the first clue.

*Is it a timing problem — did I add them after the run started?* Run 1 failed at the gate, and the second run, three minutes later, failed with the same seven names, including two I had just saved. Two independent runs agreeing on all seven names rules out timing: a late secret fixes itself on the next run.

*Are the secrets arriving but empty?* A secret that exists and is empty is indistinguishable from a missing one in a shell test, so this was the strongest candidate for a while. It is also the least likely, because a value that has been saved at all usually arrives whole; an empty secret is more often one that was never saved.

*Which page did I actually use?* This is where it turned. GitHub has four places that look almost identical: repository **Secrets**, repository **Variables**, **Codespace** secrets, and **Environment** secrets. Only the first is read as `secrets.NAME` by a workflow like mine. An environment secret exists only for a job that declares that environment, and none of mine do. The distinguishing evidence is the page itself, and when I finally looked at it, the answer was simple and unflattering: the repository's Secrets page held **one** secret, and it was not one of the seven. Not a wrong page — an empty one. Nine runs were asking a correctly configured question about a page where nothing had ever been saved.

**Root cause.** In two layers. The first was configuration that existed only in my head: I believed I had saved the seven values, and I had not. The second was hiding underneath it, and could not be seen until the first was fixed. Once the seven existed, attempt 2 passed the gate in three seconds and died forty seconds later at `docker login` with `unauthorized: incorrect username or password`, because the token I had saved was the one revoked after the leak in 7.1, not its replacement. A gate that stops the run at step 3 never reaches step 4, so a dead credential cannot announce itself while the configuration is still missing. Failures of this kind are sequential: the time to green is the sum of every fault on the path, and each one only becomes visible when the one in front of it is cleared.

**Fix, with before and after.** Before: nine attempts red at the gate, then a tenth red at the registry. After: the seven values saved as **repository** secrets on the **Secrets** tab under Settings, Secrets and variables, Actions — the address contains `/settings/secrets/actions`, and the seven names were checked one by one against `check-secrets.sh` — and `DOCKERHUB_TOKEN` replaced with the token that `docker login` on the laptop had just accepted, proved before it was saved rather than assumed afterwards. Attempt 3 then went green end to end in one minute thirty-three seconds: job 1 built, started the application on the runner, smoke-tested it and pushed both images; job 2 checked the host fingerprint, verified `DB_PASSWORD` against the server's `.env`, deployed `sha-42f69c5`, and confirmed the live tag from outside. `deploy-history.log` recorded that deploy with the GitHub run id in the `run=` field instead of `run=manual`, which is the difference the report can point at.

| Corrective action | Status |
|---|---|
| Save the seven values as repository secrets on the Actions Secrets tab | Done — run 9 attempt 3 |
| Replace the revoked Docker Hub token with a live one | Done — proved by `docker login` before saving |
| Fail before building when configuration is incomplete | Done — `check-secrets.sh`, nine recorded refusals |
| Print names, never values, so the log is safe to share | Done |
| Write the correct page address into the README | Done |
| Prove a credential works before saving it, not after | Adopted as a working rule |
| Treat "I added it" as an untested claim until a run passes | Adopted as a working rule |

**Design reflection.** The Phase 0 design made this failure *more likely to be caught* and *less likely to cause damage*, and it did both deliberately. The gate sits at step 1 rather than at the end, so nine incomplete configurations cost nine times three seconds instead of nine times four minutes. `needs:` on the deploy job meant a failed build could not touch a server that was already serving a working demo, which is why nine red runs left the live site alone. And placing the gate before everything else is what made the second fault visible at all: once the names existed, the very next thing the run did was try the credential.

What the design did not cover is that a secret store has no read-back and no validity test. GitHub hides a value permanently after it is saved, so configuration can only be verified by running the thing, and a credential can only be verified by using it. If I redesigned this, I would add one step after the login that proves the token can push before the four-minute build starts, so a dead credential costs seconds rather than the whole job; and I would write the exact settings URL into the worksheet at the moment of creating each secret, because the page address is the only cheap evidence of which of the four lookalike pages I used.

## 8. Known weaknesses and what I would change

A system you cannot criticise is a system you do not understand, so these are written down rather than quietly accepted. They are in the order I would fix them.

**1. The status footer fails once and never retries.** If the browser blocks the first request, the footer says `unavailable` forever. That is a display that can lie, which is worse than no display. The fix is a retry with a visible error message — five lines in `index.html` — and I did not make it because it would have changed the running image and invalidated the screenshots that prove everything else. This is the first thing I would change.

**2. Port 22 is open to `0.0.0.0/0`.** GitHub's runner addresses are not fixed, so the rule is broad. The correct fix is a bastion host, or AWS Systems Manager Session Manager, which removes the public SSH door entirely and authenticates through the AWS control plane instead. I recorded this as a weakness in the worksheet rather than pretending the rule was narrow.

**3. The public list endpoint exposes every sender's name and email.** `GET /api/submissions` returns the last twenty entries with name, email, message and timestamp, and the page renders them. It is the demo working as intended — the page has to show that a message was stored — but it is a privacy limitation, and I want to name it as one. In a real deployment the list would be scoped to the sender, or behind authentication, and the email address would not be returned at all. There is also no rate limiting, so the form can be filled by a script.

**4. `previous_tag` is rewritten by a rollback.** This one I found while writing this document, by reading `deploy.sh` rather than by watching it fail. The file is written whenever the current tag differs from the new one, and a rollback is a deploy with the action word `ROLLBACK`. So if a deploy fails and the script rolls back automatically, `previous_tag` is overwritten with the failed tag. Running `./rollback.sh` with no argument after that would deploy the failed version again, which is the opposite of what the operator intends. The fix is one condition — do not write `previous_tag` when `ACTION` is `ROLLBACK` — and it is a two-line change I have deliberately not made, because `deploy.sh` is the file the evidence was produced with and changing it now would mean the screenshots no longer match the code. It is recorded here so the next person knows before they rely on it.

**5. The tag is not signed.** Anyone with push access to the Docker Hub account could publish an image under a tag name that looks like a commit. The version string proves which commit the image *claims* to come from, not who built it. Building only in the pipeline, with a token that only the pipeline holds, and signing the images, would close this.

**6. There is no TLS and no load balancer.** The brief requires the application on port 80 only, so HTTPS would have meant a domain name and a certificate that the brief does not ask for. The consequence is real: the form is submitted in clear text, and anybody on the network path can read a message in transit.

**7. Brief downtime on every deploy.** The containers restart, so there is a gap of a few seconds during which the site does not answer. That is a limitation of the single-server, single-instance design, and removing it would mean running two copies and switching traffic between them, which is a different design with its own failure modes.

**8. One server, one database, no backup beyond the volume.** If the instance is lost, the data in `db_data` is lost with it. A managed database, or a scheduled dump copied somewhere else, would be the next step. Right now the only copy of the data is on the machine that could disappear.

## 9. Appendix

### 9.1 The repository file tree

Everything below is in the repository at commit `c060d34`, the newest commit. The code that produced the screenshots is the commit before it, `42f69c5`, which is what the live site reports; the difference between the two is one comment in `docker-compose.yml`.

```
.env.example                  placeholder values, safe to commit
.gitignore                    keeps .env and local files out of Git
README.md                     what it is, how to run it, known weaknesses
backend/
  Dockerfile                  python:3.12-slim, non-root, gunicorn
  app.py                      Flask app: submissions, /api/health, /api/version
  requirements.txt            flask, gunicorn, psycopg2-binary
  .dockerignore
frontend/
  Dockerfile                  nginx:1.27-alpine, writes /version.txt at build time
  index.html                  the page, the form and the footer versions
  nginx.conf                  serves the page, proxies /api to the backend
  .dockerignore
deploy/
  vm-setup.sh                 one-time Docker install on a fresh Ubuntu machine
  make-env.sh                 creates /opt/formflow/.env with permissions 600
  env-sync.sh                 checks the GitHub password against the server's
  deploy.sh                   pull, record previous tag, swap, health-check
  rollback.sh                 resolves a tag and calls deploy.sh with ROLLBACK
docker-compose.yml            local development: builds and tags local-dev
docker-compose.prod.yml       production: pulls tagged images, one port
.github/
  workflows/ci-cd.yml         build, test, push, deploy, verify
  workflows/rollback.yml      manual rollback from the Actions page
  scripts/check-secrets.sh    fails in seconds if a secret is missing (names only)
  scripts/smoke-test.sh       health, versions, write and read back, input check
  scripts/push-images.sh      pushes both images, refuses latest, never overwrites
  scripts/public-check.sh     checks the public address against the expected tag
  scripts/ssh-setup.sh        pinned host fingerprint, then a test login
docs/
  design-worksheet.md         the Phase 0 decisions
  daily-log.md                the build log, task by task
  incident-report.md          the token incident in full
  Screenshots/                the evidence
  report/                     this document and its build script
```

### 9.2 Evidence index

Every claim in this document that a stranger might want to check is tied to one of these. If a file is missing from my folder, that claim is unproven, and the placeholder in the text will still be there to say so.

| File | What it proves |
|---|---|
| `d1-folder-structure.png` | The repository was scaffolded before any application code was written |
| `d1-github-repo.png` | The same structure exists on the public repository |
| `d2-docker-works.png` | Docker is installed and can download an image and start a container |
| `d2-docker-desktop.png` | The Docker engine is running |
| `s04a-docker-not-recognized.png` | The "not recognised" failure, and that it was fixed |
| `s04c-docker-api-error.png` | The engine-not-running failure and the fix |
| `s04d-hypervisor-error.png` | The hypervisor boot setting is `Auto` after the fix |
| `s04e-ssh-key-invalid-format.png` | A reproduction of the key format failure, and the real key working |
| `s05a-compose-up-build.png` | All three containers were built and started from one file |
| `s05b-compose-ps-healthy.png` | Two tiers healthy, one published port, no backend host port |
| `01-app-running-localhost.png` | The three tiers work together and data is saved and read back |
| `02-health-and-closed-port.png` | The API answers, and port 5000 is closed from outside |
| `s06a-docker-images-sha-tags.png` | The images carry the commit as their tag |
| `s06c-dockerhub-public-label.png` | Both repositories are public and hold three commit tags each, so the server can pull anonymously |
| `05-dockerhub-tags.png` | The frontend tags exist at the registry, by commit |
| `05b-dockerhub-backend-tags.png` | The backend tags exist at the registry, by the same commits |
| `s10-github-commit-history.png` | The commit the tag names actually exists |
| `s07a-ec2-instance-running.png` | The server exists, is running, and is the size and architecture described |
| `s07b-security-group-ports-80-22.png` | Only port 80 and port 22 are open at the provider firewall |
| `s07c-elastic-ip.png` | The public address is fixed and attached to that instance |
| `s07d-vm-setup-output.png` | Docker was installed on the server by the setup script |
| `s07e-make-env-prompts.png` | The server's `.env` was created with the password hidden |
| `s08a-deploy-sh-output.png` | A deploy succeeded and proved the tag |
| `s08b-rollback-sh-output.png` | A rollback ran through the same path and proved the older tag |
| `s09-outside-curl-checks.png` | The application answers on port 80 from outside, and not on 5000 |
| `03-public-app-ec2.png` | The public address serves the page with matching versions in the footer |
| `04-deploy-proof.png` | The recorded deploy tag and the answering tag are the same string |
| `07-rollback-proof.png` | The rollback happened and the server recorded it |
| `06-pipeline-gate.png` | The pipeline refuses to build without its configuration |
| `s11a-actions-green-run.png` | Run 9 green end to end in one minute thirty-three seconds, both jobs, the deployed tag named in the summaries |
| `s11b-job1-steps.png` | Job 1 on the green run: the secrets check passing, both images built, the app started and tested, the push completed |
| `s11c-job2-steps.png` | Job 2 on the same run: the deploy, the public check against the deployed tag, and the history printed |
| `s11d-secrets-page.png` | The seven required secret names exist on the correct page, with no values on screen |
| `s11e-rollback-workflow-run.png` | The rollback can be triggered from GitHub, not only from a terminal |
| `s12-vscode-*.png` | Each file in section 5 is the file in the repository, with line numbers |
| `s13-clean-clone-pass.png` | The repository is complete without my laptop |
| `s06f-footer-versions-live.png` | The footer names both versions and they agree on the same tag |

## Closing

The part of this project I would defend in a review is not the form. It is the chain of evidence: a commit produces a tag, the tag is baked into the image, the server records which tag it deployed, the application answers with the tag it is running, and one command can take the server back to the previous tag and prove that it did.

That chain is checkable by a stranger with a browser and a terminal, which is the only test of documentation that matters. The pipeline closes the last link in it: a push to `main` now builds, tests, pushes, deploys and checks the result without anyone typing a command on the server, and the run that did it is in the evidence index. What is not automatic, and never will be, is the judgement — the nine red runs behind that green one are in this document on purpose, because a control that has never refused anything proves nothing.
