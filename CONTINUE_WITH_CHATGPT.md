# How to keep ChatGPT aligned with QuerySense AI

## Begin every session
Attach (or paste) `PROJECT_COMPASS.md` and `PROGRESS_LOG.md`, and the current code or error if needed. Say:

> Continue QuerySense AI as my backend development partner. Treat `PROJECT_COMPASS.md` and `docs/api_contract.yaml` as the fixed requirements and `PROGRESS_LOG.md` as the current state. We are building Flask backend FIRST with in-memory storage; Supabase integration comes LATER. Explain only the next small task, show exact filenames and VS Code steps, test before advancing, and update the log. Ask before any architecture or API-contract change.

## When something breaks
Send (1) what command you ran, (2) exact error text or screenshot, (3) affected file content or diff, (4) expected vs actual behavior. Ask for a **minimal targeted fix**, how to reproduce and a regression test. Never share `.env`, database passwords, JWT signing secrets, or access tokens.

## End every session
Record: `Completed / Test evidence / Blockers / Files changed / Next task`. Save updated `PROGRESS_LOG.md` into your project folder and commit your verified work to Git. Chat memory can help, but project files + Git commits are the reliable record across chats.

## Suggested local Git checkpoints
- `chore: bootstrap Flask backend and API contract`
- `test: verify auth and ticket routes`
- `feat: integrate real NLP pipeline`
- `feat: swap memory repository for Supabase`
- `docs: prepare integrated project demo`

Never mark a checkpoint verified unless the command or tests actually succeeded.
