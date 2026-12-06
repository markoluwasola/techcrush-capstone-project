# Phase 0 Design Worksheet: FormFlow

<!--
HOW TO USE THIS FILE
Each heading has a prompt in a comment like this one. Replace the prompt with your own
sentences. Do not leave a heading empty. Do not copy someone else's wording.
The voice: full sentences, first person ("I"), explain every choice, no long dashes.
If your finished build differs from what you wrote here, add one line under
"Notes where the build differs" saying what changed and why.
-->

## 1. What the brief is asking for

<!--
Write the founder's four wishes in your own words, then your one-sentence idea for
how the whole system grants all four at once.
The four wishes: ship features often / always know which version is live /
a quick way back if a deploy breaks / no money spent on a second test server.
-->

## 2.1 Tier boundaries

<!--
Draw or describe the diagram first: visitor -> frontend -> backend -> database.
Then the table below. Use the buka picture from the guide (waiter, kitchen, food store).
Say who can reach each container, and mention the two networks and the single open
door, port 80. Say why each tier is its own container instead of one big container.
-->

| Tier | What belongs here | Who can reach it | Why it is its own container |
|---|---|---|---|
| Frontend |  |  |  |
| Backend |  |  |  |
| Database |  |  |  |

## 2.2 Versioning and tagging strategy

<!--
Give the exact tag format, for example DOCKER_ID/formflow-backend:sha-1a2b3c4.
Then the rules: one commit makes one tag, a tag is never pushed twice, latest is
never used. Then the four ways to see which version is live. Then the rollback
steps, numbered.
-->

**Tag format:**

**The rules I follow:**

**Four ways to see which version is live:**

**Rollback, step by step:**

1.
2.
3.
4.
5.

## 2.3 Secrets handling plan

<!--
Every secret the project uses. Fill in where each one lives in all three places:
your computer, GitHub, the VM. End with one clear sentence that no secret is
hardcoded in a Dockerfile or committed to the repository.
-->

| Secret | On my computer | In GitHub | On the VM |
|---|---|---|---|
| Database password |  |  |  |
| Docker Hub access token |  |  |  |
| SSH private key for the VM |  |  |  |
| VM host address |  |  |  |
| VM host fingerprint |  |  |  |

**Statement:** 

## Notes where the build differs

<!--
One line per difference, with the reason. Start with this one, it is already true:

"The guide provisions the VM on Azure. I built mine on AWS EC2, because my Azure
account was not usable. The VM is still a Linux server with Docker, a public IP and
port 80, so every other part of the design is unchanged."

Add any other line as your build teaches you something.
-->
