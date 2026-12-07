# Screenshots still to take

Save each one into this folder using the exact file name. The build log already
refers to these names, so a different name breaks the reference.

| File name | Open this | Capture |
|---|---|---|
| `03-public-app-ec2.png` | `http://13.62.42.190` | Send one message, then capture the page with the message in "Latest messages" and the footer showing the version on both sides |
| `04-deploy-proof.png` | Git Bash | `curl -s http://13.62.42.190/api/version` and the last lines of `deploy-history.log` from the server |
| `05-dockerhub-tags.png` | Docker Hub, `markouwasola/formflow-frontend` then `formflow-backend` | The tag list, and the **Public** label |
| `06-pipeline-gate.png` | GitHub, Actions, the failed run | The red annotation `Missing GitHub Actions secrets`, with job 1 stopped at step 3 and job 2 skipped |
| `07-rollback-proof.png` | Server terminal | `deploy-history.log` showing DEPLOY, then ROLLBACK, then DEPLOY again, with the `/api/version` reply next to it |

Rules that keep the evidence usable:

- One claim per screenshot. Do not crop two different windows into one image.
- The terminal text must be readable. Zoom in if the window is wide.
- Never capture a terminal that contains a password, a token or a private key.
- Take the screenshot after the action, not before.

## Commands for `04` and `07`

```bash
# on the server
ssh -i ~/.ssh/formflow-ec2.pem ubuntu@13.62.42.190
cd /opt/formflow
cat deploy-history.log
curl -s http://localhost/api/version; echo
```

```bash
# from your laptop, to prove the public address agrees
curl -s http://13.62.42.190/api/version; echo
```
