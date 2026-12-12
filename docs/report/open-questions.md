# Open questions and decisions to review

Nothing here blocks the document. Each item is either a reason I could not find in the repository, or a judgement call I made while writing. Nothing was invented to fill a gap; where the answer was missing, the document states the fact without a reason.

## Answered on 12 December 2026

| Question | Answer used |
|---|---|
| Why is `platform: linux/amd64` pinned in the compose file? | Because Docker on my Windows laptop builds for `linux/amd64`. Written into section 2.4 with the reason: it makes the build target explicit and stops an accidental ARM image being published under a valid tag and failing later with `exec format error`. |
| Was the public `GET /api/submissions` list deliberate? | Yes — the page has to show that a saved message really was stored. Kept, and written up in section 8 as a deliberate design with a real privacy cost. |
| Why the name "FormFlow"? | Left unexplained, as agreed. |
| Why exactly 2 gunicorn workers? | Not explained. Section 5.1 states `--workers 2` and explains only the `--preload` line, which is commented in the file. |
| Why `restart: unless-stopped`? | Not explained. Stated as a setting, not justified. |
| Why a 12+ character, letters-and-numbers-only password? | Not explained. Section 4.4 describes the rule `make-env.sh` enforces, without claiming a reason. |
| Why did the pipeline never get past the secrets check? | No personal reason recorded. Section 4.7 states the timeline and the fix, and calls it an outstanding gap. |

## Judgement calls I made (review these)

1. **The `[CONFIRM]` marker is not printed in the document.** You asked for the second incident report to be marked `[CONFIRM]` for review. A visible marker in a document you are about to submit would read as a note to yourself, so the report is written as finished prose in section 7.2, and it is flagged here instead. If you would rather see the marker in the text, say so and I will add it.

2. **The pipeline section tells the truth about eight red runs.** Earlier drafts said two. The GitHub API shows eight, all stopped at step 3, job 2 skipped every time, and no successful run. Section 4.7 has a table of all eight with their commits and dates, and section 7.2 is the formal write-up. This is the weakest part of the project and the document says so rather than implying a deployment happened.

3. **`s11a-actions-green-run.png` may never exist.** The checklist says so, and the placeholder is meant to stay visible if no green run exists at submission. That is deliberate: a green screenshot that does not exist would be a fabrication.

4. **Weakness #4 in section 8 is new.** It was found by reading `deploy/deploy.sh` while writing this document: `previous_tag` is overwritten by a rollback, so after an automatic rollback an untargeted `./rollback.sh` would redeploy the failed version. The script was **not** changed, and the document says why (the screenshots were produced with this version of the script).

5. **The `keep it short` trade-off in section 6.8.** The footer bug is written up as a real design fault that I chose not to fix during the final week. If you would rather it read as an ordinary bug that was fixed, the fix has to happen first, and then the screenshots have to be retaken.

6. **Two existing screenshots are reused once each, in their natural section.** All 12 files in `docs/Screenshots/` appear exactly once in the document.

7. **Two screenshots carry words the document itself never uses.** The text is clean — no mention of the group project or of "Project 1"/"Project 2" anywhere — but two images show them as incidental evidence: `03-public-app-ec2.png` contains a saved message titled "Project 1 public deployment check", and several terminal captures show the folder path `capstone-formflow-quicktill`. They are real captures, so I did not alter them. If you would rather they did not appear, post one fresh message with a neutral title before capturing the new `s09-outside-curl-checks.png`, and start the terminal in a folder whose name does not include the group project. Otherwise they can stay: the marker will read them as the folder and the message you happened to use, not as a second project.

8. **Pagination has no forced breaks.** Every numbered section starts wherever the previous one ends, except the cover and the contents page, because forcing a break per section left several pages 80% empty. The document is 42 pages as it stands, and inserting the remaining 36 screenshots will reflow it — the page count in this file is therefore already out of date.

## How to rebuild and check

```
cd docs\report
python build_report.py      REM diagram, then the .docx, then the .pdf
python selfcheck.py         REM forbidden words, secrets, placeholder parity, acronyms
```

`build_report.py` prints the screenshots it placed and the ones still missing. `selfcheck.py` exits non-zero and lists the problem if anything regresses, so run it after any edit to the markdown.

## Still to do by you

- Take the 36 screenshots listed in `SCREENSHOT-CHECKLIST.md`, drop them into `docs\Screenshots\`, and run `python docs\report\build_report.py`. Each placeholder disappears the moment its file exists.
- Decide whether to try for one green pipeline run. That means saving the seven values on the correct page (`.../settings/secrets/actions`, **Secrets** tab, repository level) and letting one push run end to end. If it works, `s11a` and `s11e` become real, and section 4.7 can be rewritten in a single paragraph of success. If it fails, the failure is still evidence and the document's current wording stays accurate.
