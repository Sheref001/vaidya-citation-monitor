const state = { data: null };

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
  })[char]);
}

function workflowUrl() {
  const match = location.hostname.match(/^([^.]+)\.github\.io$/);
  const owner = match?.[1];
  const repo = location.pathname.split("/").filter(Boolean)[0];
  return owner && repo
    ? `https://github.com/${owner}/${repo}/actions/workflows/monitor.yml`
    : "https://github.com/";
}

function statusClass(status) {
  if (status === "cites_your_work") return "good";
  if (status === "no_citation_detected") return "warning";
  return "";
}

function render() {
  const query = document.querySelector("#search").value.trim().toLowerCase();
  const status = document.querySelector("#status-filter").value;
  const minimum = Number(document.querySelector("#minimum-score").value || 0);
  const papers = state.data.papers.filter(paper => {
    const haystack = [
      paper.title, paper.arxiv_id, paper.relevance_reason,
      ...(paper.authors || []), ...(paper.categories || [])
    ].join(" ").toLowerCase();
    const statusMatches = !status || (
      status === "unknown" ? paper.citation_status.startsWith("unknown") :
      status === "not_checked" ? paper.citation_status.startsWith("not_checked") :
      paper.citation_status === status
    );
    return haystack.includes(query) && statusMatches && paper.relevance_score >= minimum;
  });

  document.querySelector("#result-count").textContent = `${papers.length} result${papers.length === 1 ? "" : "s"}`;
  document.querySelector("#papers").innerHTML = papers.length ? papers.map(paper => `
    <article class="paper-card">
      <h3><a href="${escapeHtml(paper.arxiv_url)}" target="_blank" rel="noopener">${escapeHtml(paper.title)}</a></h3>
      <p class="meta">${escapeHtml((paper.authors || []).join(", "))} · ${escapeHtml(paper.arxiv_id)}</p>
      <p class="summary">${escapeHtml(paper.abstract_summary)}</p>
      <div class="tags">
        <span class="tag score">Score ${Number(paper.relevance_score).toFixed(1)}</span>
        <span class="tag ${statusClass(paper.citation_status)}">${escapeHtml(paper.citation_status.replaceAll("_", " "))}</span>
      </div>
      <p class="reason"><strong>Why relevant:</strong> ${escapeHtml(paper.relevance_reason)}<br><strong>Action:</strong> ${escapeHtml(paper.suggested_action)}</p>
    </article>
  `).join("") : `<div class="panel empty">No papers match these filters.</div>`;
}

async function start() {
  document.querySelector("#run-workflow").href = workflowUrl();
  const response = await fetch("data.json", { cache: "no-store" });
  state.data = await response.json();
  const run = state.data.latest_run || {};
  document.querySelector("#last-run").textContent = run.completed_at || "Not yet run";
  document.querySelector("#paper-count").textContent = state.data.papers.length;
  document.querySelector("#new-count").textContent = run.papers_new ?? 0;
  document.querySelector("#high-count").textContent = state.data.papers.filter(
    paper => paper.relevance_score >= state.data.configuration.high_relevance_threshold
  ).length;
  document.querySelector("#generated-at").textContent = `Updated ${state.data.generated_at}.`;
  document.querySelector("#reports").innerHTML = state.data.reports.length
    ? state.data.reports.map(report => `<li><a href="${escapeHtml(report.url)}">${escapeHtml(report.name)}</a></li>`).join("")
    : "<li>No reports generated yet.</li>";
  ["search", "status-filter", "minimum-score"].forEach(id => {
    document.querySelector(`#${id}`).addEventListener("input", render);
  });
  render();
}

start().catch(error => {
  document.querySelector("#papers").innerHTML =
    `<div class="panel empty">Dashboard data could not be loaded: ${escapeHtml(error.message)}</div>`;
});

