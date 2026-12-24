# Deployment

The live app runs on **Vercel** with a **Neon** PostgreSQL database.

## How a deployment works

1. A push to `main` starts a build on Vercel.
2. Vercel installs `requirements.txt` with the Python version in `.python-version`.
3. `scripts/vercel_build.py` builds the web app, migrates the database and loads the dataset. Both database steps are safe to
   repeat. Without a `DATABASE_URL` they are skipped with a message, so the very first build can succeed.
4. Vercel serves `app` from `server.py` as one function in Singapore. `vercel.json` holds the settings.

## Setting it up from scratch

1. **Vercel → Add New → Project**, import the GitHub repository. Leave the root directory as it is; the framework is FastAPI.
2. **Storage → Create → Neon**, region Singapore, and connect it to the project. This adds `DATABASE_URL`.
3. **Settings → Environment Variables**, for the language model (optional; without it the rules engine answers):

   | Name | Value |
   | --- | --- |
   | `LLM_BASE_URL` | `https://generativelanguage.googleapis.com/v1beta/openai` |
   | `LLM_MODEL` | `gemini-3.5-flash-lite` |
   | `LLM_API_KEY` | from Google AI Studio, marked sensitive |
   | `LLM_INPUT_USD_PER_MTOK`, `LLM_OUTPUT_USD_PER_MTOK` | from the provider's price page, only for cost reporting |

4. **Deployments → Redeploy**, so the new values are used and the database is filled. Any later change to a variable also needs a
   new deployment.

Use the project's production domain (`...vercel.app` without a random part). Other deployment addresses can ask visitors to
log in to Vercel.

## Check it from outside

```bash
export URL=https://twiggy-genie-inky-seven.vercel.app
python scripts/smoke_live.py --base-url $URL       # 22 checks
python -m evals.adversarial --base-url $URL        # 15 attacks
python -m evals.run_evals --base-url $URL          # 40 intents; writes evals/results/
```

GitHub Actions runs the first after every production deployment (`.github/workflows/live.yml`). Start it by hand from the
Actions tab to run all three; that uses about 220 of the day's free model calls. Tick
"phrasings" to run our ten everyday requests instead. Add `--pause 5` to the last two when a model
with a per-minute limit is configured.

`smoke_live.py` prints which engine answered. If it says `rules` although a key is set, look for `llm_failed` in the Vercel
logs: it contains the provider's own message.

## Free plan limits that matter (read on 24 December 2026)

- **Vercel Hobby:** a request may last [300 seconds](https://vercel.com/docs/fluid-compute). A chat turn is stopped after 90 and
  live tracking ends after 210.
- **Neon Free:** [100 compute-hours a month](https://neon.com/docs/introduction/plans), sleeping after 5 idle minutes. Do not point
  an uptime monitor at `/readyz`: it queries the database and would keep it awake all month. `/healthz` does not.
- **Gemini:** your project's limits are shown in AI Studio, and Google no longer publishes them.
  [Measured by others](https://aiplug.work/en/blog/gemini-free-tier-limits): about 500 requests a day and 15 a minute for Flash-Lite, but only 20 a day for the
  larger Flash models, which is why the site uses Flash-Lite. An order takes about five model calls. When the quota is used
  up, the rules engine answers and the app says so. The quota resets at midnight Pacific time (1:30 PM in India in winter).
- The note under the chat's starter buttons names Gemini. Change it if you switch provider.

## Anywhere else

The `Dockerfile` runs on any container host: set `DATABASE_URL` and `PUBLIC_BASE_URL`. `docker compose up --build` runs the same
thing locally.

## Operations

| | |
| --- | --- |
| Logs | JSON lines in Vercel's Logs tab. Search for `ERROR`, `llm_failed` or a `request_id` (also sent as `X-Request-Id`) |
| Restart | Safe at any time. Everything is in the database |
| Roll back | Vercel → Deployments → Promote an earlier one. Migrations only add, so far |
