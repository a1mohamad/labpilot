# Development environment

[Docs home](../README.md)

## Development Environment

Windows 11. **Git Bash** is the shell for the commands here (PowerShell works too). Use `</dev/null` for Python in Git Bash, or it may wait for input for ever.

### Hardware limits — important

4 to 6 GB of video memory and 8 GB or less of memory. So **no model runs on this machine**: all models are on hosted platforms. Docker works, but building is slow; close other programs.

### Activate the virtual environment

```bash
source .venv/Scripts/activate
```

**Plain `python` outside it is 3.10.** To make the environment again, name the version, and check `python --version` after you activated it (it must say 3.13):

```bash
py -3.13 -m venv .venv
pip install -r requirements.txt -r requirements-dev.txt
```

### Environment variables

Copy `.env.example` to `.env` and fill in real values. A key that the weekly jobs need must also exist as a GitHub secret with the same name, made by hand.

| variable | for |
|---|---|
| `GOOGLE_API_KEY`, `_2` to `_6` | writers, rerankers, embedders, decision models. Six accounts, each with its own quota for each model (D192). Not the first account, which was blocked ([accounts](../llm/platform-accounts.md#google-ai-studio--the-account-restriction-of-2026-08-11)) |
| `LITEROUTER_API_KEY`, `ORCAROUTER_API_KEY`, `TOKEN_HARBOR_API_KEY`, `KILO_API_KEY`, `OPENROUTER_API_KEY`, `REQUESTY_API_KEY`, `ROUTEWAY_API_KEY`, `BAZAARLINK_API_KEY`, `CLINE_API_KEY`, `GROQ_API_KEY` | writers → [gateways](../llm/gateways.md) |
| `MISTRAL_API_KEY` | the first embedder, small writers |
| `COHERE_API_KEY`, `VOYAGE_API_KEY` | rerankers |
| `CLOUDFLARE_API_KEY` + `CLOUDFLARE_ACCOUNT_ID` | the token needs both rights, `Workers AI - Read` and `Workers AI - Edit`; the account id is a part of the address |
| `JEV_PROXY_URL`, `JEV_PROXY_SECRET` | the free way to Jev ([jev](../llm/jev.md)) |
| `ARTIFICIAL_ANALYSIS_API_KEY` | only the weekly model job (D196). Optional |
| `DATABASE_URL` | Supabase → Connect → **Session pooler**, port **5432**, never 6543 → [vector store](../step1/vector-store.md#the-connection) |
| `LABPILOT_LOG` | `info` shows the timer and other log lines |

**OpenRouter needs a setting:** "Allow free endpoints that train on request data", or every free model fails.
