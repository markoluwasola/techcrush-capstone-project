# Phase 0 Design Worksheet: FormFlow

## 1. What the brief is asking for

The founder wants four things from one system.

First, she wants to ship new features often, without a long release ceremony. Second, she wants to always know which version is live at any moment. Third, if a deploy goes wrong she wants a quick way back to the version that worked. Fourth, she does not want to pay for a second test server just to find out whether a change is safe.

My one-sentence idea: build the app as three containers, give every build a version tag taken from the Git commit, test each build automatically before it is published, and let a script on a single server swap to the new tag and prove it is answering before calling the deploy a success.

## 2.1 Tier boundaries

The path is: visitor, then frontend, then backend, then database. Nothing skips a step, and nothing reaches backwards.

It is the same shape as a buka. The waiter (frontend) is the only person the customer talks to. The kitchen (backend) does the work but never comes to the table. The food store (database) is behind the kitchen and the customer never walks in there.

There are two Docker networks. `frontend_net` joins the frontend to the backend. `backend_net` joins the backend to the database and is marked `internal`, which means it has no route to the internet at all. There is one open door: port 80 on the frontend. That is the only published port in the whole system.

| Tier | What belongs here | Who can reach it | Why it is its own container |
|---|---|---|---|
| Frontend | nginx serving the page, plus the proxy rule that forwards `/api` to the backend | Anyone on the internet, on port 80 | It is the only tier exposed to the world. Keeping it separate means the public door can be hardened, replaced or cached without touching the application logic. |
| Backend | The Flask application behind gunicorn, which reads and writes the messages | Only the frontend, over `frontend_net`. It publishes no port. | It has its own runtime, its own dependencies and its own restart cycle. A crash or an upgrade here does not stop the frontend from answering, and it cannot be reached from outside even if the firewall is wrong. |
| Database | PostgreSQL 16, with its data in a named volume called `db_data` | Only the backend, over `backend_net`, which is internal | It holds the only data that must survive a deploy. Isolating it means it is never rebuilt to ship a code change, and it has no internet route at all. |

## 2.2 Versioning and tagging strategy

**Tag format:**

```
markouwasola/formflow-backend:sha-65fc048
markouwasola/formflow-frontend:sha-65fc048
```

`sha-` plus the first seven characters of the Git commit the image was built from. The version is passed in as a Docker build argument, so it is baked into the image rather than read from a file at run time. That is what makes the string trustworthy: it cannot drift away from the code it came with.

**The rules I follow:**

- One commit produces one tag. The tag is derived from the commit, not chosen by hand.
- A tag is never pushed twice. If the code changes, the commit changes, so the tag changes.
- `latest` is never used. It tells you nothing about what is running.
- The health check must see the exact tag it deployed, not just "something answered".

**Four ways to see which version is live:**

1. The footer of the page, which shows the frontend version and the backend version side by side.
2. `GET /api/version`, which the backend answers with its own baked-in version.
3. `GET /version.txt`, which nginx serves from the file written at build time.
4. `docker compose ps` on the server, which lists the image tag of each running container.

A fifth, for the audit trail: `/opt/formflow/deploy-history.log`, one line per deploy or rollback.

**Rollback, step by step:**

1. Open the repo on GitHub, go to Actions, choose the **Rollback** workflow, then **Run workflow**.
2. Type the tag to return to, or leave the box empty to use the version saved as `previous_tag` on the server.
3. The workflow opens SSH to the server with a pinned host fingerprint and runs `rollback.sh`.
4. The script pulls the older tag, swaps `IMAGE_TAG` in `.env`, restarts the containers, and waits for `/api/version` to report that tag.
5. The workflow then checks the public address from outside, and writes the result to `deploy-history.log` and to the run summary.

## 2.3 Secrets handling plan

| Secret | On my computer | In GitHub | On the VM |
|---|---|---|---|
| Database password | `.env` in the repo folder, which is listed in `.gitignore` | Repository secret `DB_PASSWORD` | `/opt/formflow/.env`, written by `env-sync.sh` with permissions 600 |
| Docker Hub access token | Held by Docker Desktop after `docker login`, in the Windows credential store | Repository secret `DOCKERHUB_TOKEN` | Not present. The images are public, so the server pulls without logging in. |
| SSH private key for the VM | `~/.ssh/formflow-ec2.pem`, permissions restricted | Repository secret `VM_SSH_PRIVATE_KEY` | Not present. Only the public half sits in `~/.ssh/authorized_keys`. |
| VM host address | Not a secret. It is a public IP. | Repository secret `VM_HOST` | It is the machine itself |
| VM host fingerprint | Trusted on first connection and recorded in `known_hosts` | Repository secret `VM_HOST_FINGERPRINT` | It is the server's own host key |

**Statement:** No secret is hardcoded in a Dockerfile, in a compose file or anywhere in the repository. The database password exists in exactly three places, and `env-sync.sh` refuses to deploy if the copy in GitHub and the copy on the server disagree, so a mismatch fails loudly instead of quietly breaking the app.

## Notes where the build differs

- The guide provisions the VM on Azure. I built mine on AWS EC2, because my Azure account was not usable. The VM is still a Linux server with Docker, a public IP and port 80, so every other part of the design is unchanged.
- I used `t3.small` rather than the smallest instance, as a precaution: three containers plus the operating system share the machine, and I wanted headroom rather than the floor of what works. I chose the x86_64 architecture because the compose file pins `platform: linux/amd64`, so an ARM instance would have refused to run the images.
- Port 22 is open to `0.0.0.0/0` so the pipeline can deploy from GitHub's runners, whose addresses are not fixed. That is a real weakness and I am recording it rather than hiding it; the correct fix is a bastion host or AWS Systems Manager Session Manager.
- There is no TLS and no load balancer, because the brief requires the app on port 80 only. Adding HTTPS would mean a domain name and a certificate, which is outside the brief.
- The app is briefly unavailable while the containers restart. That is acceptable here because zero-downtime is the subject of Project 2, not Project 1.
