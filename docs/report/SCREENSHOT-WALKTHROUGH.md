# Screenshot walkthrough: 36 captures, six batches

Six batches, grouped by **where you have to be** so you never change tools mid-batch. Batch sizes are 6, 5, 6, 5, 4 and 10 — that is every remaining capture, no more and no fewer.

## Before batch 1: the one rule about saving

1. Make the folder visible once: `C:\Users\Mark S. Adebo\Documents\capstone-formflow-quicktill\docs\Screenshots`
2. Save each capture **with the exact file name printed in bold below**, as **PNG**, nothing else added.
3. Capture with `Win + Shift + S` (region) or `Alt + PrtSc` (active window), then paste into Paint and `Ctrl + S`, choosing **PNG** and typing the exact name.
4. Wrong name = the orange placeholder stays in the document. The build only looks for the file name.

Then, once per batch:

```
cd "C:\Users\Mark S. Adebo\Documents\capstone-formflow-quicktill\docs\report"
python build_report.py
```

It prints `screenshots: N images placed, M still needed`. The number placed should climb by the size of the batch you just finished. Open `FormFlow-Explanation.pdf` and check the page named beside each file below.

Font size first: in Windows Terminal or PowerShell press `Ctrl` and scroll up until the text is comfortably large. A screenshot that cannot be read on a printed A4 page is wasted.

---

# Batch 1 — GitHub, in the browser (6)

Sign in as `markoluwasola`. One window, maximised, bookmarks bar hidden (`Ctrl + Shift + B`).

### 1. `s10-github-commit-history.png` — section 4.3
Go to: `https://github.com/markoluwasola/techcrush-capstone-project/commits/main`
Must show: the commit list with **`65fc048`** visible and its date.
Hide: other tabs and the bookmarks bar. Crop the browser chrome off if it carries your email.

### 2. `s11b-job1-steps.png` — section 4.7
Go to: **Actions** → **CI/CD pipeline** → the most recent run → job **1. Build, test, push**.
Must show: step 3 (**Check that all 7 secrets exist**) red, and steps 4 onwards greyed as *skipped*.
Hide: nothing. Secret values are never displayed by GitHub.

### 3. `s11c-job2-steps.png` — section 4.7
Same run page, this time job **2. Deploy to the VM**.
Must show: the job marked **skipped** and the note that it needs the first job.
Hide: nothing.

### 4. `s11d-secrets-page.png` — sections 4.7 and 6.6
Go to: `https://github.com/markoluwasola/techcrush-capstone-project/settings/secrets/actions`
Must show: the **seven names** in the list, and the address bar containing `/settings/secrets/actions`. That address is the point of the picture.
Hide: do not click **Update** on any row. GitHub never reveals a value, but the edit dialog is not a picture you want in a submission.

### 5. `s11e-rollback-workflow-run.png` — section 4.7
Go to: **Actions** → **Rollback** → **Run workflow**, leave the tag box **empty**, run it.
Must show: the Rollback workflow in the run list with its result, and the summary line saying which tag is live now.
Then put the site back, because this really did move it:

```
ssh -i $env:USERPROFILE\.ssh\formflow-ec2.pem ubuntu@13.62.42.190 "cd /opt/formflow && ./deploy.sh sha-dadfa8e"
```

Expect it to fail at the SSH step if the workflow cannot see the secrets — capture that failure anyway. It proves the workflow exists and is wired, which is what section 4.7 claims.

### 6. `s11a-actions-green-run.png` — section 4.7
Only exists if a run is actually green, both jobs, deploy included.
If there is no green run: **do not capture anything, do nothing**. Leave the orange box in the document — that is the honest state and section 4.7 already says so.

---

# Batch 2 — The consoles, still in the browser (5)

AWS console is at `https://console.aws.amazon.com`, region **eu-north-1 (Stockholm)**. Your CLI session has expired, so use the browser; do not run `aws` commands for these.

For all three AWS pages: **crop the top-right header off** — it carries your account ID and project name.

### 7. `s07a-ec2-instance-running.png` — section 4.4
Go to: **EC2** → **Instances** → the instance named `formflow`.
Must show: Name `formflow`, **Instance state: Running**, **Instance type: t3.small**, and the architecture (`x86_64`) — the Details tab shows it if the column is hidden.
Hide: the header. Also close the "Resources" side panel if it lists other services.

### 8. `s07b-security-group-ports-80-22.png` — section 4.4
Go to: **EC2** → **Security Groups** → `formflow-sg` → **Inbound rules**.
Must show: exactly **two** rules, 80 (HTTP) and 22 (SSH), and nothing else.
Hide: the header. Leave the SSH source as it is, even if it says `0.0.0.0/0` — section 8 admits that weakness, so an honest picture is better than a tidy one.

### 9. `s07c-elastic-ip.png` — section 4.4
Go to: **EC2** → **Elastic IPs**.
Must show: the address `13.62.42.190` and the instance it is attached to.
Hide: the allocation ID is fine to show; the header is not.

### 10. `s06c-dockerhub-public-label.png` — section 4.3
Go to: `https://hub.docker.com/repository/docker/markouwasola/formflow-frontend/general` and the `formflow-backend` equivalent.
Must show: both repositories with the **Public** label. Two windows side by side, or one window plus a second capture stitched vertically in Paint.
Hide: the account menu if it shows your email — crop it.

### 11. `s06d-footer-unavailable.png` — section 6.8
Go to: `http://13.62.42.190` in the browser that showed the fault, and press `Ctrl + F5`.
Must show: `unavailable` in the footer **and** the footer filled in after the reload. If the fault will not come back, leave the placeholder and say so — a rebuilt "before" picture would be a fake.

---

# Batch 3 — The laptop terminal, the local stack (6)

Open PowerShell in the repo:

```
cd "C:\Users\Mark S. Adebo\Documents\capstone-formflow-quicktill"
docker compose down
$env:IMAGE_TAG = "local-dev"
```

`docker compose down` only stops the local copy. It does not touch the server.

### 12. `s05a-compose-up-build.png` — section 4.2
Run: `docker compose up -d --build`
Must show: the command, the build output for both images, and the three `Created` / `Started` lines.
Hide: any line containing `DB_PASSWORD` (the compose file reads it from `.env`, so it should not print — check before you keep the shot).
Tip: `docker compose up -d --build --progress=plain` gives readable layer lines.

### 13. `s05b-compose-ps-healthy.png` — section 4.2
Run: `docker compose ps`
Must show: `db` **healthy**, `backend` **healthy**, `frontend` **Up** with `0.0.0.0:80->80/tcp`, and `backend`/`db` with **no** host port on the left of the arrow.
This single image is the "one published port" claim, so make sure the PORTS column is fully visible.

### 14. `s06a-docker-images-sha-tags.png` — section 4.3
Run:
```
docker images --format "table {{.Repository}}\t{{.Tag}}\t{{.ID}}\t{{.CreatedSince}}" | Select-String formflow
```
Must show: `formflow-backend` and `formflow-frontend`, both tagged `sha-65fc048`.

### 15. `s06b-compose-push.png` — section 4.3
Run:
```
$env:IMAGE_TAG = "sha-65fc048"
docker compose push
```
Must show: both images pushed, each ending in `digest: sha256:... size: ...`.
Hide: check no earlier `docker login` line is still in the same window. Scroll down first.

### 16. `s09-outside-curl-checks.png` — section 4.5
Run these six lines in one window, on the laptop, not the server:
```
curl.exe -s -o NUL -w "root %{http_code}`n" http://13.62.42.190/
curl.exe -s http://13.62.42.190/api/version
curl.exe -s http://13.62.42.190/version.txt
curl.exe -s http://13.62.42.190/api/health
curl.exe -s -o NUL --max-time 8 http://13.62.42.190:5000/api/health
"exit code: $LASTEXITCODE"
```
Must show: `root 200`, the tag `sha-dadfa8e` twice, `"database":"up"`, and **`exit code: 28`** for port 5000. That last number is the proof the backend has no public port.

### 17. `s13-clean-clone-pass.png` — section 4.8
Run the block from section 4.8 of the document, in a fresh PowerShell, from a folder that is not the repo. It clones into `capstone-clean-check`, runs `docker compose config --quiet` twice, lists four files, then deletes the clone.
Must show: the clone output, both `config` runs producing **no output at all**, the four file names, and no error at the end.
Hide: nothing, the repository is public.

---

# Batch 4 — The laptop terminal, the five historical errors (5)

Three of these are easy to reproduce; two may not be reproducible at all. Read the note before starting.

### 18. `s04a-docker-not-recognized.png` — section 6.1
Run `docker --version` in a shell where Docker is not on the PATH.
Reality: Docker is installed on your laptop, so this cannot be recreated by uninstalling it — that would cost you an hour and break batch 3. **If you have the original capture from 28 November, use it.** Otherwise leave the placeholder; section 6.1 reads correctly without it.

### 19. `s04b-installer-prerequisite-error.png` — section 6.2
The `One prerequisite is not fulfilled` screen from the installer, plus `wsl --install` run in an **administrator** PowerShell.
Reality: same story — WSL is installed now. Use the original capture if you have it, otherwise leave the placeholder. Do not try to uninstall WSL to stage the picture.

### 20. `s04c-docker-api-error.png` — section 6.3
Close Docker Desktop (right-click the tray icon → Quit), then:
```
docker run hello-world
```
Capture the failure with the command visible. Now start Docker Desktop, wait until the tray says the engine is running, run the same command again, and capture `Hello from Docker!`.
Both halves in one image if you can: paste the second shot under the first in Paint.

### 21. `s04d-hypervisor-error.png` — section 6.4
In an **administrator** PowerShell, read-only:
```
bcdedit /enum {current}
```
Must show: the `hypervisorlaunchtype` line and its value, with the Docker Desktop error still on screen if it is showing.
Do **not** run `bcdedit /set` for this picture — it needs a reboot.

### 22. `s04e-ssh-key-invalid-format.png` — section 6.5
Run the SSH command once with a deliberately malformed copy of the key, capture `invalid format`, then run the real command successfully.
```
ssh -i .\bad-copy.pem ubuntu@13.62.42.190
ssh -i $env:USERPROFILE\.ssh\formflow-ec2.pem ubuntu@13.62.42.190
```
**Hide the key.** Never `cat` it, never open it in the editor for this shot. Crop so only the terminal text shows. Delete `bad-copy.pem` afterwards.

---

# Batch 5 — The server over SSH (4)

Do these in one session. Every command here is either read-only or a redeploy of the version that is already live.

```
ssh -i $env:USERPROFILE\.ssh\formflow-ec2.pem ubuntu@13.62.42.190
cd /opt/formflow
```

### 23. `s07d-vm-setup-output.png` — section 4.4
The setup script does not live in `/opt/formflow`, so copy it up first. From the **laptop**, in the repo:

```
scp -i $env:USERPROFILE\.ssh\formflow-ec2.pem deploy\vm-setup.sh ubuntu@13.62.42.190:/tmp/
ssh -i $env:USERPROFILE\.ssh\formflow-ec2.pem ubuntu@13.62.42.190 "bash /tmp/vm-setup.sh"
```

It is safe to re-run: apt and Docker are already installed, so it re-checks rather than changes. It takes a minute or two.
Must show: `[0/5]` through `[5/5]`, the two version lines, and the "log out and log back in" reminder.

### 24. `s07e-make-env-prompts.png` — section 4.4
**On a scratch copy, never on the live one** — `make-env.sh` jumps to its own folder and would rewrite the working `.env`:
```
mkdir -p /tmp/envtest && cp /opt/formflow/make-env.sh /tmp/envtest/
cd /tmp/envtest && bash make-env.sh
```
Must show: the Docker ID prompt and the password prompt with **nothing visible after the colon**.
Hide: the password. Type nothing (or stop before pressing Enter) while capturing; the prompt itself is the evidence, not the value.
Clean up afterwards: `rm -rf /tmp/envtest`.

### 25. `s08a-deploy-sh-output.png` — section 4.5
Run `./deploy.sh sha-dadfa8e` — this redeploys what is already live, so nothing changes.
Must show: `== DEPLOY ... (current: ...) ==`, `-- Pulling images`, `-- Starting containers`, `-- Health check (up to 60s)`, `OK: sha-dadfa8e is live.`, and the JSON version reply.
This is one of the two pictures the brief actually asks for, so make it legible.

### 26. `s08b-rollback-sh-output.png` — section 4.6
Run `./rollback.sh`, then `./deploy.sh sha-dadfa8e` to return.
Must show: `No tag given. Using previous_tag: sha-65fc048`, the health check, `OK: sha-65fc048 is live.`, and then the return to `sha-dadfa8e`.
This is the second of the two pictures the brief asks for. **The site is down for a few seconds during it** — do it when nobody is looking at `13.62.42.190`, and not in the same minute as a demo.

Then `exit` and confirm from the laptop: `curl.exe -s http://13.62.42.190/api/version` should say `sha-dadfa8e`.

---

# Batch 6 — VS Code, ten files (10)

One sitting. For each: open the file, make the window wide enough that no line wraps, and capture **the editor area only** (not the whole desktop, not the file list if your home folder name is in the path).

| # | Open this file | Save as |
|---|---|---|
| 27 | `backend\Dockerfile` | `s12-vscode-backend-dockerfile.png` |
| 28 | `frontend\Dockerfile` | `s12-vscode-frontend-dockerfile.png` |
| 29 | `docker-compose.yml` | `s12-vscode-docker-compose-yml.png` |
| 30 | `docker-compose.prod.yml` | `s12-vscode-docker-compose-prod-yml.png` |
| 31 | `backend\app.py` — scroll so `/api/version` and `/api/health` are both on screen | `s12-vscode-backend-app-py.png` |
| 32 | `frontend\nginx.conf` | `s12-vscode-frontend-nginx-conf.png` |
| 33 | `.github\workflows\ci-cd.yml` — from the top, the `jobs:` block visible | `s12-vscode-ci-cd-yml.png` |
| 34 | `.github\workflows\rollback.yml` | `s12-vscode-rollback-yml.png` |
| 35 | `deploy\deploy.sh` | `s12-vscode-deploy-sh.png` |
| 36 | `deploy\rollback.sh` | `s12-vscode-rollback-sh.png` |

For all ten: line numbers visible (default), Explorer panel hidden if it shows `C:\Users\Mark S. Adebo\...`, and **no terminal open in the panel** — an old scrollback line with a token in it is exactly the mistake section 7.1 is about.

---

# After batch 6

```
cd "C:\Users\Mark S. Adebo\Documents\capstone-formflow-quicktill\docs\report"
python build_report.py
python selfcheck.py
```

- `build_report.py` should end with `screenshots: 48 images placed, 0 still needed` if all 36 arrived.
- `selfcheck.py` should end with `all checks passed`.

If a placeholder is still in the PDF, the file name is wrong. Compare it character by character with this page — `s07b-security-group-ports-80-22.png`, not `s07b_security_group_ports_80_22.png`.

## What to do about the ones that cannot be reproduced

`s04a` and `s04b` are historical. A visible orange box that says "screenshot needed: docker not recognised" reads as *not captured*; a staged reconstruction reads as *invented*. Leave the box. If you want those four pages of the build log to carry a picture, say so and I will reword section 6.1 and 6.2 so they do not promise one.

`s11a` is the same argument: it exists only when a run is green. Leave the box until one is.
