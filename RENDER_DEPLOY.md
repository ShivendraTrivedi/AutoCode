# Deploy AutoCode on Render (free tier)

This guide walks you through hosting AutoCode on [Render](https://render.com) using the included Dockerfile. The image includes **g++** so reference and brute C++ solutions compile and run for dual-verification.

---

## Prerequisites

- A [Render](https://render.com) account (free)
- This repo pushed to **GitHub**, **GitLab**, or **Bitbucket**
- An LLM API key: **Anthropic** (`ANTHROPIC_API_KEY`) or **OpenAI** (`OPENAI_API_KEY`)

---

## Option A: Deploy with Blueprint (recommended)

1. **Push the repo** (including `Dockerfile`, `render.yaml`, `config.yaml`, `autocode/`, `frontend/`) to GitHub/GitLab/Bitbucket.

2. In **Render Dashboard** → **New** → **Blueprint**.
3. Connect the repo that contains `render.yaml`.
4. Render will detect `render.yaml` and create a **Web Service** named `autocode` with **Docker** runtime and **Free** plan.
5. **Add environment variables** (required for generation):
   - **Environment** tab for the `autocode` service:
     - `ANTHROPIC_API_KEY` = your Anthropic API key (if using Claude), **or**
     - `OPENAI_API_KEY` = your OpenAI API key (if using GPT)
   - Ensure `config.yaml` in the repo uses `provider: anthropic` or `provider: openai` to match the key you set.
6. **Deploy**. Render builds the Docker image (Python + g++) and starts the app. Your app URL will be `https://autocode-xxxx.onrender.com`.

---

## Option B: Deploy without Blueprint (manual)

1. **Push the repo** to GitHub/GitLab/Bitbucket.

2. In **Render Dashboard** → **New** → **Web Service**.
3. Connect your repo and select it.
4. Configure:
   - **Name:** `autocode` (or any name)
   - **Region:** choose one (e.g. Oregon)
   - **Branch:** `main` (or your default)
   - **Runtime:** **Docker** (Render will use the repo’s `Dockerfile`)
   - **Instance type:** **Free**
5. **Environment variables:**
   - Add `ANTHROPIC_API_KEY` and/or `OPENAI_API_KEY` (same as in Option A).
6. Click **Create Web Service**. Render builds and deploys; the site will be at `https://<your-service-name>.onrender.com`.

---

## After deploy

- Open `https://<your-service>.onrender.com` in a browser.
- Use **Topic**, **Difficulty**, and **Quantity**, then click **Generate**.
- **Free tier:** The service **spins down after ~15 minutes of inactivity**. The first request after that may take up to a minute to respond while the instance starts.
- **Ephemeral disk:** On free tier, anything written to `generated/` or `ai_resilient_problems/` is lost on restart/redeploy. Job state is in memory, so long-running jobs can be lost if the instance stops. For heavier use, consider a paid instance or running locally.

---

## Config and API keys

- The app reads `config.yaml` from the repo. It uses **environment variables** for API keys when set (see `llm.py`). So set **only** `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` on Render; do **not** put secrets in `config.yaml` in the repo.
- To use **mock** (no API) for testing, set `provider: mock` in `config.yaml` and you don’t need to set any key.

---

## Troubleshooting

| Issue | What to do |
|-------|------------|
| Build fails | Ensure the repo has `Dockerfile`, `requirements.txt`, `config.yaml`, and the `autocode/` and `frontend/` directories. |
| “Set ANTHROPIC_API_KEY or pass api_key” | Add `ANTHROPIC_API_KEY` (or `OPENAI_API_KEY`) in the service’s Environment tab. |
| Generation never finishes / job lost | Free tier spins down; long runs can be killed. Try generating 1 problem at a time or use a paid instance. |
| Compilation failed (reference/brute) | The Docker image includes `build-essential` (g++). If you changed the Dockerfile and removed it, add it back. |

---

## Summary

- **Dockerfile**: Python 3.11 + `build-essential` (g++), installs deps, runs `uvicorn autocode.app:app --host 0.0.0.0 --port $PORT`.
- **render.yaml**: Optional Blueprint for one-click deploy; sets Docker + free plan and prompts for API keys.
- Set **ANTHROPIC_API_KEY** or **OPENAI_API_KEY** in Render; keep secrets out of the repo.
