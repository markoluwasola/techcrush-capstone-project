# Screenshot checklist

Put every file in `docs\Screenshots\` with the exact name below, then re-run the build. A placeholder is replaced automatically when the file exists, sized to the page width, with the caption from the document.

`python docs\report\build_report.py` — one command, rebuilds the diagram, the `.docx` and the `.pdf`.

## Rules for every capture

1. **Terminal shots must show the command *and* its output.** A screenshot of output alone proves nothing about what produced it.
2. **Text big enough to read on a printed A4 page.** Raise the terminal font size before capturing (Ctrl + scroll up in Windows Terminal / PowerShell). Crop to the window, not the desktop.
3. **Never show a token, a password, a private key, or a line of `.env`.** Blur or crop if it slips in. If in doubt, retake.
4. **No personal browser tabs, bookmarks bar or notification popups.** Use a maximised window and crop.
5. **PNG, not JPG.** Screenshots of text should not be compressed.

Windows shortcut: `Win + Shift + S` for a region, then paste into Paint and save as PNG. `Alt + PrtSc` captures the active window.

---

## Already in the repository (12) — these insert automatically

| File | Section | Proves |
|---|---|---|
| `d1-folder-structure.png` | 4.8 | The repo was scaffolded before any code |
| `d1-github-repo.png` | 4.8 | The same structure exists on GitHub |
| `d2-docker-works.png` | 4.1 | Docker is installed and can start a container |
| `d2-docker-desktop.png` | 4.1 | The Docker engine is running |
| `01-app-running-localhost.png` | 4.2 | The three tiers work together and data round-trips |
| `02-health-and-closed-port.png` | 4.2 | The API answers, port 5000 is closed |
| `03-public-app-ec2.png` | 4.5 | The public page on port 80 with matching versions |
| `04-deploy-proof.png` | 4.5 | The recorded tag is the answering tag |
| `05-dockerhub-tags.png` | 4.3 | Frontend tags exist and are public |
| `05b-dockerhub-backend-tags.png` | 4.3 | Backend tags exist and are public |
| `06-pipeline-gate.png` | 4.7 | The pipeline refuses to build without secrets |
| `07-rollback-proof.png` | 4.6 | The rollback happened and was recorded |

---

## Still needed (36)

### 6.1 — Docker not installed

**`s04a-docker-not-recognized.png`** — section 6.1
- Run: `docker --version` in a **new** PowerShell window, before Docker Desktop is installed (or on a machine where it is not).
- Must show: the command line, and the exact error `The term 'docker' is not recognized...`.
- Hide: nothing sensitive here.
- If Docker is already installed, this one cannot be recreated honestly. Say so and leave the placeholder in place.

### 6.2 — Installer prerequisite

No capture exists for this failure. The installer was dismissed before it was photographed, and section 6.2 says so in the text rather than promising a picture.

### 6.3 — Docker engine not running

**`s04c-docker-api-error.png`** — section 6.3
- Close Docker Desktop, then run `docker run hello-world`; start Docker Desktop, wait for the engine, run the same command again.
- Must show: the failure with the command visible, and the second run succeeding with `Hello from Docker!`.
- Hide: nothing sensitive.

### 6.4 — Hypervisor

**`s04d-hypervisor-error.png`** — section 6.4
- Run `bcdedit /enum {current}` in an administrator PowerShell (read-only).
- Must show: `hypervisorlaunchtype` and its value, plus the Docker Desktop error if it is still on screen.
- Hide: nothing sensitive. Do **not** run `bcdedit /set` while capturing; it needs a reboot.

### 6.5 — SSH key format

**`s04e-ssh-key-invalid-format.png`** — section 6.5
- Run: `ssh -i .\formflow-ec2.pem ubuntu@13.62.42.190` with a malformed copy of a key (or the original error if you kept it), then the working command.
- Must show: the `invalid format` error, and the same command succeeding afterwards.
- **Hide: the key.** Crop so no key text is visible, and never `cat` the file on camera.

### 4.2 — Compose build and health

**`s05a-compose-up-build.png`** — section 4.2
- Run, in the repo folder with `IMAGE_TAG=local-dev`: `docker compose up -d --build`
- Must show: the command, the layer build output for both images, and the three `Created` / `Started` lines.
- Hide: any line containing `DB_PASSWORD`.
- Tip: `$env:IMAGE_TAG="local-dev"` first, and run with `--progress=plain` if you want readable layer output.

**`s05b-compose-ps-healthy.png`** — section 4.2
- Run: `docker compose ps`
- Must show: `db` **healthy**, `backend` **healthy**, `frontend` **Up** with `0.0.0.0:80->80/tcp`, and `5000/tcp` and `5432/tcp` with **no** host side.
- Hide: nothing sensitive.

### 4.3 — Tags, push, registry

**`s06a-docker-images-sha-tags.png`** — section 4.3
- Run: `docker images --format "table {{.Repository}}\t{{.Tag}}\t{{.ID}}\t{{.CreatedSince}}" | Select-String formflow`
- Must show: both `formflow-backend` and `formflow-frontend` under each commit tag, with `sha-42f69c5` at the top.
- Hide: other unrelated images (the `Select-String` filter handles that).

**`s10-github-commit-history.png`** — section 4.3
- Open: `https://github.com/markoluwasola/techcrush-capstone-project/commits/main`
- Must show: the commit list with `65fc048` visible, and the date.
- Hide: your browser bookmarks bar and any other tabs.

**`s06c-dockerhub-public-label.png`** — section 4.3
- Open: `https://hub.docker.com/repository/docker/markouwasola/formflow-frontend/general` and the backend equivalent, side by side (two browser windows, or a single cropped strip).
- Must show: the **Public** label on both repositories and the repository names.
- Hide: Docker Hub account menu if it shows an email; crop it out.

### 4.4 — Server setup

**`s07a-ec2-instance-running.png`** — section 4.4
- Open: AWS console → EC2 → Instances → the `formflow` instance.
- Must show: Name `formflow`, Instance state **Running**, Instance type **t3.small**, and the architecture (Details tab, or the `x86_64` column).
- Hide: **your AWS account ID and your project/account name** in the top-right menu. Crop the header off.

**`s07b-security-group-ports-80-22.png`** — section 4.4
- Open: EC2 → Security Groups → `formflow-sg` → Inbound rules.
- Must show: exactly two rules — 80 (HTTP) and 22 (SSH) — and nothing else.
- Hide: the account ID in the top-right; crop the header.
- Note: if the SSH rule is `0.0.0.0/0`, leave it visible. Section 8 admits it.

**`s07c-elastic-ip.png`** — section 4.4
- Open: EC2 → Elastic IPs.
- Must show: the address `13.62.42.190` and the associated instance.
- Hide: account ID; crop the header.

**`s07d-vm-setup-output.png`** — section 4.4
- Run on the server: `bash deploy/vm-setup.sh` (safe to re-run) — or capture the terminal scrollback from the original run.
- Must show: `[0/5]` to `[5/5]`, the Docker version lines, and the "log out and log back in" reminder.
- Hide: any IP-only details you do not want public — none are secret.

**`s07e-make-env-prompts.png`** — section 4.4
- Run on the server in `/opt/formflow`: `./make-env.sh` (it refuses if `.env` exists — use a throwaway copy, or capture the original run). If you re-run with `--force`, it **replaces** `.env`; do not do that on the live server.
- Must show: the Docker ID prompt and the password prompt with **nothing typed visible**.
- **Hide: the password.** Nothing should appear after the colon.
- Safest option: recreate the prompt on a scratch folder with `APP_DIR=/tmp/envtest`, not on `/opt/formflow`.

### 4.5 / 4.6 — Deploy and rollback output

**`s08a-deploy-sh-output.png`** — section 4.5
- Run on the server: `./deploy.sh sha-dadfa8e` (this redeploys the version that is already live, so it is safe and changes nothing).
- Must show: the `== DEPLOY to ... (current: ...) ==` line, `-- Pulling images`, `-- Starting containers`, `-- Health check (up to 60s)`, `OK: sha-dadfa8e is live.` and the JSON version reply.
- Hide: nothing sensitive.

**`s09-outside-curl-checks.png`** — section 4.5
- Run **on your laptop** (not the server):
  ```
  curl.exe -s -o NUL -w "root %{http_code}`n" http://13.62.42.190/
  curl.exe -s http://13.62.42.190/api/version
  curl.exe -s http://13.62.42.190/version.txt
  curl.exe -s http://13.62.42.190/api/health
  curl.exe -s -o NUL --max-time 8 http://13.62.42.190:5000/api/health
  "exit code: $LASTEXITCODE"
  ```
- Must show: `root 200`, the tag twice, `"database":"up"`, and `exit code: 28` for port 5000.
- Hide: nothing sensitive.

**`s08b-rollback-sh-output.png`** — section 4.6
- On the server: `./rollback.sh` (uses `previous_tag`), then `./deploy.sh sha-dadfa8e` to return to the live version. Two commands, one capture, or two captures stitched vertically.
- Must show: `No tag given. Using previous_tag: sha-65fc048`, the health check, `OK: sha-65fc048 is live.`, and then the return to `sha-dadfa8e`.
- Hide: nothing sensitive.
- This is a real rollback and it will take the site down for a few seconds. Do it when nobody is demoing.

### 4.7 — Pipeline

**`s11b-job1-steps.png`** — section 4.7
- Open: Actions → the latest CI/CD run → job **1. Build, test, push**.
- Must show: step 3 red, steps 4–12 greyed out as skipped.
- Hide: nothing sensitive (secrets are never shown).

**`s11c-job2-steps.png`** — section 4.7
- Same run → job **2. Deploy to the VM**.
- Must show: the job marked **skipped** and the note that it needs job 1.

**`s11d-secrets-page.png`** — section 6.6 and 4.7
- Open: `https://github.com/markoluwasola/techcrush-capstone-project/settings/secrets/actions`
- Must show: the seven **names** in the list, and the page address containing `/settings/secrets/actions`.
- **Hide: nothing may show a value.** GitHub never displays one, so this is safe by default. Do not open or edit any secret while capturing.

**`s11a-actions-green-run.png`** — section 4.7
- Only exists once a run is green: both jobs green, the deploy job finished, the public check passed.
- Must show: the workflow name, the run number, both job names green, and the summary block.
- If no green run exists at submission time, leave this placeholder in the document. That is the honest option.

**`s11e-rollback-workflow-run.png`** — section 4.7
- Open: Actions → **Rollback** → **Run workflow**, leave the tag empty, run it. It rolls back to `previous_tag`; afterwards run `./deploy.sh sha-dadfa8e` on the server to return to the live version.
- Must show: the Rollback workflow in the run list with its result and the "Live now" summary line.
- Note: this requires the seven secrets to be visible to the workflow, so it may fail at the SSH step exactly like the CI/CD job. If it fails there, capture that failure — it is still evidence that the workflow exists and is wired.

### 4.8 — Clean clone

**`s13-clean-clone-pass.png`** — section 4.8
- Run the block in section 4.8 verbatim in a fresh PowerShell.
- Must show: the `git clone` output, the two `config --quiet` runs producing **no output**, and the four file names listed.
- Hide: nothing sensitive. The clone is a public repo.

### 6.8 — Footer

**`s06f-footer-versions-live.png`** — section 6.8
- Open `http://13.62.42.190` and let the page load fully.
- Must show: the footer naming the frontend version and the backend version, both on the same tag.
- The failure itself could not be reproduced (the condition cleared), so this is the healthy state, and section 6.8 says so.

### 5 — VS Code, one per file (10)

Open each file in VS Code with **line numbers visible** (View → Appearance → Line Numbers is on by default; make sure the window is wide enough that no line wraps), then capture the editor area only.

| File to capture | Save as |
|---|---|
| `backend\Dockerfile` | `s12-vscode-backend-dockerfile.png` |
| `frontend\Dockerfile` | `s12-vscode-frontend-dockerfile.png` |
| `docker-compose.yml` | `s12-vscode-docker-compose-yml.png` |
| `docker-compose.prod.yml` | `s12-vscode-docker-compose-prod-yml.png` |
| `backend\app.py` (scroll so `/api/version` and `/api/health` are both on screen) | `s12-vscode-backend-app-py.png` |
| `frontend\nginx.conf` | `s12-vscode-frontend-nginx-conf.png` |
| `.github\workflows\ci-cd.yml` | `s12-vscode-ci-cd-yml.png` |
| `.github\workflows\rollback.yml` | `s12-vscode-rollback-yml.png` |
| `deploy\deploy.sh` | `s12-vscode-deploy-sh.png` |
| `deploy\rollback.sh` | `s12-vscode-rollback-sh.png` |

For all ten: **hide the Explorer panel if your home folder name is in the path**, and close any terminal running in the panel that might contain a command history line with a token.

---

## Order of work, if you are short of time

1. `s08a`, `s08b`, `s09` — these are the two deliverables the brief names explicitly (a deploy and a completed rollback).
2. `s11b`, `s11c`, `s11d` — the pipeline evidence, five minutes each.
3. `s07a`, `s07b`, `s07c` — three console pages, five minutes total.
4. The ten `s12-vscode-*` files — mechanical, do them in one sitting.
5. The rest.

Anything left unshot stays as a visible box in the document, which reads as "not captured" rather than as a missing paragraph.
