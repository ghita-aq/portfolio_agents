const form = document.querySelector("#report-form");
const status = document.querySelector("#status");
const submitButton = document.querySelector("#submit");
const result = document.querySelector("#result");
const agents = document.querySelector("#agents");
const report = document.querySelector("#report");
const warnings = document.querySelector("#warnings");

function setStatus(message, isError = false) {
  status.textContent = message;
  status.classList.toggle("error", isError);
}

function describeError(detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
  }
  if (detail && detail.message) {
    const errors = detail.errors ? ` ${detail.errors.join("; ")}` : "";
    return `${detail.message}.${errors}`;
  }
  return "The request failed.";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const portfolio = document.querySelector("#portfolio").files[0];
  if (!portfolio) {
    setStatus("Choose a portfolio JSON file first.", true);
    return;
  }

  const payload = new FormData();
  payload.append("portfolio", portfolio, portfolio.name);
  payload.append("question", document.querySelector("#question").value.trim());

  submitButton.disabled = true;
  setStatus("Running the agent team...");
  result.hidden = true;

  try {
    const response = await fetch("/api/reports", { method: "POST", body: payload });
    const body = await response.json();
    if (!response.ok) throw new Error(describeError(body.detail));

    agents.textContent = body.completed_agents.join(" -> ") || "No agents completed";
    report.textContent = body.report;
    warnings.innerHTML = "";
    for (const message of body.errors) {
      const item = document.createElement("p");
      item.className = "warning";
      item.textContent = message;
      warnings.append(item);
    }
    result.hidden = false;
    setStatus("Report ready.");
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    submitButton.disabled = false;
  }
});
