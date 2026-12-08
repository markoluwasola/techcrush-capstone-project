# Incident report: Docker Hub access token exposed on screen

**Date:** 6 December 2026
**System:** FormFlow (Project 1), deployment pipeline credentials
**Severity:** Medium. No service impact, but a live credential was exposed.
**Status:** Closed. Token revoked, replaced, and verified.

---

## 1. Summary

While preparing the first image push to Docker Hub, a Docker Hub **personal access
token** was typed into a PowerShell prompt instead of into the `docker login`
password prompt. The token therefore appeared in plain text on screen, in the
terminal scrollback, in the shell history file, and in a screenshot.

The token was revoked within minutes, a replacement was issued, and the new
credential was verified by re-pushing an image. No unauthorised use was observed,
and no repository content was changed.

## 2. What the credential could do

The token was scoped **Read & Write** on Docker Hub, under the account
`markouwasola`. With it, a third party could have:

- pushed a modified image over `formflow-backend` or `formflow-frontend`
- deleted tags
- read the contents of the account's private repositories

Because the pipeline deploys whatever tag it is told to deploy, a pushed
malicious image would have been pulled and run by the server on the next deploy.
That is the part that made this worth writing up: the token was not just a
read-only key to a registry, it was a path to the running application.

It could **not** have been used to reach the server directly. The VM is protected
by a separate SSH key pair, and the Docker Hub token plays no part in that.

## 3. Timeline (all times local, 6 December 2026)

| Time | Event |
|---|---|
| ~23:20 | `docker login --username markouwasola` opened in a PowerShell window |
| ~23:22 | Enter pressed with no input; docker returned `error: password is required` and exited |
| ~23:23 | The token was pasted at the PowerShell prompt; PowerShell tried to run it as a command and returned `CommandNotFoundException` |
| ~23:24 | The token was visible on screen and captured in a screenshot |
| 23:30 | Noticed during review of the terminal output |
| 23:32 | Shell history file cleaned; the line containing the token removed |
| 23:35 | Replacement token generated, old token revoked on Docker Hub |
| 23:40 | `docker login` completed correctly with the new token; verified by re-pushing `formflow-frontend:sha-65fc048`, which succeeded |
| 23:41 | First successful deployment of `sha-65fc048` completed |

## 4. Root cause

Two things had to be true at the same time.

1. **The prompt had already exited.** `docker login` prints `Password:` and reads
   from the terminal. When it received an empty line it printed
   `error: password is required` and terminated. The window looked identical
   before and after, because the prompt text remained on screen.
2. **A secret was on the clipboard with no confirmation step.** The token was
   pasted before checking that the program was still waiting for it. Nothing
   asked "are you sure?" and nothing masked the input, because the input was no
   longer going to docker.

The underlying cause is not "a mistake was made". It is that the login flow has
no way to tell you it has stopped listening. A prompt that has exited looks
exactly like a prompt that is waiting.

## 5. Containment

- Revoked the exposed token in Docker Hub (Account settings, Personal access
  tokens, Delete). Revocation is immediate and does not affect the account
  password.
- Removed the line containing the token from
  `ConsoleHost_history.txt` (496 lines to 495, verified: zero remaining matches).
- Generated a replacement token with the same Read & Write scope.
- Verified the replacement works by re-pushing an existing tag and confirming
  the registry accepted it.

## 6. What was checked afterwards

- The registry returned **HTTP 200** for both `sha-65fc048` tags, and the image
  digests matched the local builds, so nothing had been overwritten.
- `deploy-history.log` contained only the expected manual deploy at
  `2026-12-06T22:40:41Z`.
- The server's `/api/version` reported `sha-65fc048`, the tag that was built
  locally.
- No unexpected login events appeared on the Docker Hub account.

## 7. Corrective actions

| Action | Status |
|---|---|
| Revoke the exposed token | Done |
| Issue and verify a replacement | Done |
| Remove the token from shell history | Done |
| Never paste a secret without first confirming the prompt is live | Adopted as a working rule |
| Use `--password-stdin` instead of the interactive prompt where possible | Adopted for pipeline use |
| Store the token only in the GitHub secret `DOCKERHUB_TOKEN` and the local credential store | Done |
| Never include a terminal containing a secret in a screenshot | Adopted as a working rule |

## 8. Lessons

- **A prompt that has exited looks like a prompt that is waiting.** The failure
  was invisible at the moment it happened, which is why the screenshot mattered
  more than the error message.
- **Revocable credentials are worth the extra step.** Because the token could be
  deleted in one click and replaced in two minutes, a potentially serious leak
  cost about ten minutes. A password stored in a config file would have been far
  worse.
- **Scope limits the damage.** Read & Write was needed for pushing, but the token
  still could not touch the server, because the server trusts an SSH key, not
  Docker Hub.
- **The audit trail is what made the check possible.** `deploy-history.log` and
  `/api/version` answered "did anything change?" in seconds.

## 9. Design reflection

The Phase 0 design made this failure less likely, but it did not make it
impossible, and it made the consequences recoverable. The worksheet's secrets
plan required the Docker Hub token to exist in only two places, the Windows
credential store and the GitHub secret `DOCKERHUB_TOKEN`, and to be revocable
rather than permanent, so a leak had a one-click fix instead of a password reset
across every system. The versioning plan is what turned the incident into a check
rather than a guess: because every image carries the commit tag and the server
records each action in `deploy-history.log`, I could confirm within a minute that
the registry still held the original `sha-65fc048` digests and that `/api/version`
still reported that same tag, which proved nothing had been overwritten. The
weakness the design did not cover is the human step in the middle: the login flow
has no way to show that a prompt has stopped listening, and the plan assumed the
operator would confirm that before pasting a secret. If I redesigned it, I would
remove the interactive prompt entirely and authenticate with
`docker login --password-stdin` reading from the credential store, so a token can
never be typed into a dead shell at all. I would also keep the token scoped to
Read & Write on the two repositories rather than the whole account, so a leak
costs less even when the human step fails.
