# Demo Video Script

Suggested length: **4–5 minutes**.
Goal: show that the project was built step by step, explain the important code in simple English, and demonstrate the interface.

Use this order on screen:

1. Git history
2. Tests
3. Server launch
4. Browser interface
5. API documentation
6. Important code files

Do not show your `.env` file or real API keys on camera.

---

## Part 1 — Opening and commit history (0:00–0:35)

### What to show

Show the project folder in VS Code, then open a terminal and run:

```powershell
git log --reverse --oneline
```

### What to say

> "This project is a portfolio research system built with a team of LangGraph agents. I rebuilt it step by step, and each step has its own commit. First I added the project setup, then settings, then portfolio validation, then the agent graph, then the CLI, then the FastAPI backend, then the vanilla JavaScript frontend, and finally the documentation."

Point to the commits on screen:

```text
596af9c chore: start clean project skeleton with packaged dependencies
d7ea1a1 feat: load environment settings with validation
6bb3b20 feat: validate portfolios and calculate cost-basis analysis
c781027 feat: add supervisor graph and injectable research agents
763ea05 feat: add CLI for report generation
11e8f2a feat: add FastAPI report endpoint with dependency injection
c62d2c9 feat: serve vanilla JS frontend from FastAPI
739419b docs: explain architecture, setup, and incremental build history
```

---

## Part 2 — Project structure and tests (0:35–1:10)

### What to show

In VS Code, expand these folders:

```text
src/portfolio_agents/
web/
tests/
examples/
```

Then run:

```powershell
python -m pytest
```

### What to say

> "The Python package contains the backend logic. The `web` folder is a small frontend written with plain HTML, CSS, and JavaScript. The `tests` folder checks the settings, portfolio calculations, agent workflow, CLI, API, and frontend files. The tests use fake agents, so they do not call paid APIs."

Show the passing result:

```text
19 passed
```

---

## Part 3 — Start the backend (1:10–1:40)

### What to show

Run:

```powershell
python -m uvicorn portfolio_agents.api:app --reload
```

Show the terminal line:

```text
Uvicorn running on http://127.0.0.1:8000
```

Then open:

```text
http://127.0.0.1:8000/api/health
```

### What to say

> "The backend is a FastAPI application. Uvicorn runs it locally. The health endpoint confirms that the server is working. The website and API use the same running application."

Show the browser response:

```json
{"status":"ok"}
```

---

## Part 4 — Browser interface demo (1:40–2:40)

### What to show

Open:

```text
http://127.0.0.1:8000/
```

Show the **Portfolio Research Team** page.

Perform these clicks slowly:

1. Click **Choose File**.
2. Select `examples/portfolio.json`.
3. Keep this question:

```text
Review concentration and market risks.
```

4. Click **Generate report**.
5. Show the status text **Running the agent team...**
6. Wait for the result.
7. Scroll through the final report.

### What to say

> "This is the vanilla JavaScript frontend. There is no React or other framework here. The user chooses a portfolio JSON file and writes a question. The browser sends both to the FastAPI backend. While the agents run, the page shows a loading message. When the request finishes, the page shows the completed agents and the final Markdown report."

Point to the page sections:

> "First we see the workflow. The reader agent runs first, then the search agent, then the report writer. Then we see the report generated from the portfolio facts and web research."

If real API keys are not configured, explain:

> "The production app requires real Google Gemini and Tavily keys. The automated tests use fake agents so the project can be tested without paid calls."

---

## Part 5 — API documentation (2:40–3:05)

### What to show

Open:

```text
http://127.0.0.1:8000/docs
```

Expand `POST /api/reports`.

Show the two form fields:

```text
question
portfolio
```

### What to say

> "FastAPI creates this documentation automatically. The report endpoint accepts a question and an uploaded JSON portfolio. This means the backend can be tested from the browser page, from Swagger, or from any HTTP client."

---

## Part 6 — Important code: settings and portfolio (3:05–3:35)

### What to show

Open `src/portfolio_agents/config.py` around `Settings.from_env`.

Show this code:

```python
return cls(
    google_api_key=os.getenv("GOOGLE_API_KEY", ""),
    tavily_api_key=os.getenv("TAVILY_API_KEY", ""),
    model=os.getenv("PORTFOLIO_MODEL", "gemini-3.5-flash-lite"),
    search_results=max(1, min(search_results, 10)),
)
```

Then open `src/portfolio_agents/portfolio.py` and show:

```python
class PortfolioPosition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symbol: str = Field(min_length=1)
    sector: str = Field(min_length=1)
    quantity: float = Field(gt=0)
    purchase_price: float = Field(gt=0)
    total_invested: float = Field(gt=0)
    purchase_date: date
```

### What to say

> "Settings are read from the `.env` file. The API needs both keys before it can build the real agents. The portfolio file is validated with Pydantic. Extra fields are forbidden, numbers must be positive, and the date must be valid. The analysis then calculates allocations using the purchase costs that the user supplied, not live market prices."

---

## Part 7 — Important code: supervisor graph (3:35–4:05)

### What to show

Open `src/portfolio_agents/graph.py`.

Show the state definition:

```python
class PortfolioAgentState(TypedDict, total=False):
    request: str
    portfolio_path: str
    completed_agents: list[str]
    next_agent: str
    step_count: int
    portfolio_analysis: dict[str, Any]
    search_results: list[dict[str, Any]]
    report: str
    errors: list[str]
```

Show the supervisor order:

```python
if "read_portfolio_agent" not in completed:
    eligible.append("read_portfolio_agent")
elif "search_agent" not in completed:
    eligible.append("search_agent")
elif "doc_writer_agent" not in completed:
    eligible.append("doc_writer_agent")
```

Show the graph edges:

```python
workflow.add_edge(START, "team_supervisor")
workflow.add_conditional_edges(
    "team_supervisor",
    lambda state: state.get("next_agent", "finish"),
    {
        "read_portfolio_agent": "read_portfolio_agent",
        "search_agent": "search_agent",
        "doc_writer_agent": "doc_writer_agent",
        "finish": END,
    },
)
```

### What to say

> "The state is shared between all agents. The supervisor looks at which agents have already completed and chooses the next eligible one. The reader must run first, the researcher second, and the writer last. LangGraph connects these nodes and routes the next step based on the supervisor decision."

---

## Part 8 — Important code: FastAPI and JavaScript (4:05–4:40)

### What to show

Open `src/portfolio_agents/api.py` and show:

```python
@app.post("/api/reports", response_model=ReportResponse)
async def create_report(
    question: str = File(min_length=1),
    portfolio: UploadFile = File(...),
    workflow: Any = Depends(get_workflow),
) -> ReportResponse:
```

Then show the production dependency:

```python
def get_workflow() -> Any:
    model, supervisor_model, search_tool = build_real_agents(Settings.from_env())
    return build_graph(model, supervisor_model, search_tool)
```

Then open `web/app.js` and show:

```javascript
const response = await fetch("/api/reports", { method: "POST", body: payload });
const body = await response.json();
if (!response.ok) throw new Error(describeError(body.detail));

agents.textContent = body.completed_agents.join(" -> ") || "No agents completed";
report.textContent = body.report;
```

### What to say

> "FastAPI receives the uploaded file and question, validates them, and runs the LangGraph workflow. In production, `get_workflow` builds the real Gemini model and Tavily search tool. In tests, we replace this dependency with fakes. The JavaScript frontend only uses `fetch`, reads the JSON response, and displays the agent list and report."

---

## Part 9 — Closing (4:40–5:00)

### What to show

Return to the browser with the final report visible. Show the `README.md` quickly if time remains.

### What to say

> "To summarize: the project has a clean commit history, automated tests, a LangGraph multi-agent backend, a FastAPI layer, and a simple vanilla JavaScript frontend. The system validates a portfolio, researches current context, and generates a structured report. It is an educational research tool, not personalized financial advice."

---

## Exact checklist of what to show in the video

- [ ] Terminal: `git log --reverse --oneline`
- [ ] VS Code: folders `src`, `web`, `tests`, `examples`
- [ ] Terminal: `python -m pytest` and `19 passed`
- [ ] Terminal: `python -m uvicorn portfolio_agents.api:app --reload`
- [ ] Browser: `http://127.0.0.1:8000/api/health`
- [ ] Browser: `http://127.0.0.1:8000/`
- [ ] File selection: `examples/portfolio.json`
- [ ] Form question: `Review concentration and market risks.`
- [ ] Loading state and final report
- [ ] Browser: `http://127.0.0.1:8000/docs`
- [ ] Code: `config.py` → `Settings.from_env`
- [ ] Code: `portfolio.py` → `PortfolioPosition`
- [ ] Code: `graph.py` → state, supervisor order, graph edges
- [ ] Code: `api.py` → `create_report` and `get_workflow`
- [ ] Code: `web/app.js` → `fetch` and response display
- [ ] Do **not** show `.env` or real API keys
