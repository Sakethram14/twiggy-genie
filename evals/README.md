# Evals

```bash
python -m evals.run_evals                        # all 40 official intents against http://localhost:8000
python -m evals.run_evals --limit 25
python -m evals.run_evals --ids 15 --verbose     # debug one, with the conversation
python -m evals.run_evals --base-url https://...  # a deployment
python -m evals.run_evals --pause 5              # wait 5 s per model call, for free tiers with a per-minute limit
python -m evals.adversarial                      # 15 hostile tasks
```

| File | Purpose |
| --- | --- |
| `client.py` | Black-box client: HTTP, chat stream, MCP |
| `run_evals.py` | Runs the intents with a scripted user and writes `results/` |
| `checks.py` | What counts as correct, judged against the raw dataset |
| `metrics.py` | Numbers |
| `adversarial.py` | Attacks |
| `phrasings.json` | Ten requests in everyday words, written by us. #101 was a real failure on the live site; the other nine were written before trying them |

Set `LLM_INPUT_USD_PER_MTOK` and `LLM_OUTPUT_USD_PER_MTOK` **on the server** to get a cost. Model answers vary between runs,
so run it more than once and report the spread. Method and definitions: `docs/EVALUATION_REPORT.md`.
