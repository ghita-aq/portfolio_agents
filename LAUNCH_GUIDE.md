# How to Launch the Project and Configure API Keys

This guide shows how to run the portfolio research project from a fresh clone on Windows.

## 1. Open the project folder

```powershell
cd "Z:\MQL\S3\Gen AI\assignment5\portfolio_agents"
```

Check that the main files exist:

```powershell
dir
```

You should see `pyproject.toml`, `src`, `web`, `tests`, and `examples`.

## 2. Create and activate a virtual environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If activation is blocked, run this once first:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate again:

```powershell
.\.venv\Scripts\Activate.ps1
```

## 3. Install the project and test tools

```powershell
python -m pip install -e ".[test]"
```

This installs FastAPI, LangGraph, LangChain, Google Gemini, Tavily, pytest, and HTTP test tools.

## 4. Create the `.env` file

Copy the example file:

```powershell
Copy-Item .env.example .env
```

Open `.env` in Notepad:

```powershell
notepad .env
```

Set your real keys:

```dotenv
GOOGLE_API_KEY=your-real-google-gemini-api-key
TAVILY_API_KEY=your-real-tavily-api-key
PORTFOLIO_MODEL=gemini-3.5-flash-lite
PORTFOLIO_SEARCH_RESULTS=5
```

### Where to get the keys

- Google Gemini key: Google AI Studio → **Get API key**
- Tavily key: Tavily dashboard → **API keys**

Do not commit `.env`. It is already ignored by Git.

## 5. Run the tests

```powershell
python -m pytest
```

You should see:

```text
19 passed
```

The tests use fake agents, so they do not spend API credits.

## 6. Start the FastAPI server

```powershell
python -m uvicorn portfolio_agents.api:app --reload
```

The server starts at:

```text
http://127.0.0.1:8000
```

Keep this terminal open while using the website.

## 7. Open the frontend

In your browser, go to:

```text
http://127.0.0.1:8000/
```

You will see the **Portfolio Research Team** page.

1. Click **Choose File**.
2. Select `examples/portfolio.json`.
3. Keep the example question or write your own.
4. Click **Generate report**.
5. Wait while the agents run.
6. Read the report shown under **Report**.

## 8. Test the API directly

Open the automatic Swagger UI:

```text
http://127.0.0.1:8000/docs
```

Try `POST /api/reports`:

- `question`: `Review concentration and market risks`
- `portfolio`: upload `examples/portfolio.json`

You can also check readiness:

```text
http://127.0.0.1:8000/api/health
```

Expected response:

```json
{"status":"ok"}
```

## 9. Run the CLI instead of the website

```powershell
python -m portfolio_agents --portfolio examples/portfolio.json --question "Review concentration and market risks" --output reports/portfolio-review.md
```

The report will be saved to:

```text
reports/portfolio-review.md
```

## Common problems

### `GOOGLE_API_KEY` error

Check that `.env` exists in the project root and contains a real key. Restart the server after changing `.env`.

### `TAVILY_API_KEY` error

Check the Tavily key in `.env`. The API requires both keys; it does not use an offline fake mode.

### Website loads but report request fails

Open the browser console or check the Uvicorn terminal. Invalid portfolio JSON returns HTTP 422. Missing credentials return HTTP 503.

### Port 8000 is already used

Use another port:

```powershell
python -m uvicorn portfolio_agents.api:app --reload --port 8001
```

Then open `http://127.0.0.1:8001/`.
