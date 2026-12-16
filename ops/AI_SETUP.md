# Free-AI setup (4 Dec)

The free-AI script writer (.github/workflows/ai-writer.yml, factory/ai_writer.py) uses the router in factory/ai_router.py. The router tries each provider that has a key and moves to the next one on any error or limit. Add any keys you like; more keys give more backup.

## How to add a key
GitHub repo → Settings → Secrets and variables → Actions → New repository secret. Use the exact name, and paste the key as the value.

| Order | Provider | Where to get the key | Secret name |
|---|---|---|---|
| 1 | Google Gemini (AI Studio) | aistudio.google.com → Get API key | GEMINI_API_KEY |
| 2 | OpenRouter (free models) | openrouter.ai → Keys | OPENROUTER_API_KEY |
| 3 | Groq | console.groq.com → API Keys | GROQ_API_KEY |
| 4 | Mistral | console.mistral.ai → API keys (free "Experiment" plan) | MISTRAL_API_KEY |
| 5 | NVIDIA | build.nvidia.com → sign in → Get API Key | NVIDIA_API_KEY |
| 6 | Z.ai (GLM) | z.ai → API keys | ZAI_API_KEY |
| 7 | SambaNova | cloud.sambanova.ai → API keys | SAMBANOVA_API_KEY |
| 8 | Cohere | dashboard.cohere.com → API keys (trial key) | COHERE_API_KEY |
| 9 | xAI Grok (only if it gives free credits) | console.x.ai → API keys | XAI_API_KEY |
| 10 | Cloudflare Workers AI | dash.cloudflare.com → My Profile → API Tokens → Create token ("Workers AI" read); the account ID is shown on the dashboard's right side | CF_AI_TOKEN and CF_ACCOUNT_ID |

## After adding keys
1. Actions → ai-probe → Run workflow. Each provider prints one Malayalam line, or the reason it failed.
2. Actions → ai-writer → Run workflow (target 12) for a first small batch. After that, it runs by itself 6 times a day.
3. Optional: to change the order of providers, set the repository variable AI_ORDER (Settings → Variables), e.g. `gemini,openrouter,groq,mistral,nvidia`. To change a provider's model when its free model changes, set the variable or secret `<NAME>_MODEL` (e.g. `GEMINI_MODEL`).
