const queryInput = document.getElementById("query");
const searchBtn = document.getElementById("searchBtn");
const statusEl = document.getElementById("status");
const reasoningBox = document.getElementById("reasoning");
const reasoningList = document.getElementById("reasoningList");
const recBox = document.getElementById("recommendation");
const listingsBox = document.getElementById("listings");
const userGreeting = document.getElementById("userGreeting");
const historyBtn = document.getElementById("historyBtn");
const historyPanel = document.getElementById("historyPanel");
const historyList = document.getElementById("historyList");

// ---- Auth check on load ----
async function loadUser() {
  try {
    const res = await fetch("/api/me");
    if (!res.ok) {
      window.location.href = "/login";
      return;
    }
    const data = await res.json();
    userGreeting.textContent = `Hi, ${data.user.name}`;
  } catch (err) {
    window.location.href = "/login";
  }
}
loadUser();

// ---- Search agent ----
async function runAgent(query) {
  if (!query || !query.trim()) return;

  searchBtn.disabled = true;
  statusEl.textContent = "🤖 Agent is searching across sites and scoring listings...";
  reasoningBox.classList.add("hidden");
  recBox.classList.add("hidden");
  listingsBox.innerHTML = "";

  try {
    const res = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query })
    });

    if (res.status === 401) {
      window.location.href = "/login";
      return;
    }

    const data = await res.json();
    render(data);
  } catch (err) {
    statusEl.textContent = "Error contacting agent: " + err.message;
  } finally {
    searchBtn.disabled = false;
  }
}

function render(data) {
  if (!data.found) {
    statusEl.textContent = data.message;
    return;
  }

  statusEl.textContent = data.message;

  reasoningList.innerHTML = "";
  data.reasoning.forEach(r => {
    const li = document.createElement("li");
    li.textContent = r;
    reasoningList.appendChild(li);
  });
  reasoningBox.classList.remove("hidden");

  const best = data.recommendation;
  recBox.innerHTML = `
    <div class="tag">✅ AGENT RECOMMENDATION</div>
    <h2>${best.name}</h2>
    <div class="price">₹${best.price.toLocaleString("en-IN")} <span style="font-size:14px;color:var(--muted)">on ${best.site}</span></div>
    <div class="meta">⭐ ${best.rating} (${best.reviews.toLocaleString("en-IN")} reviews) · 🚚 ${best.delivery_days} day delivery · Agent Score: ${best.agent_score}/100</div>
    <a class="buy" href="${best.url}" target="_blank" rel="noopener">View on ${best.site} →</a>
  `;
  recBox.classList.remove("hidden");

  listingsBox.innerHTML = "";
  data.listings.forEach(item => {
    const isBest = item.id === best.id;
    const card = document.createElement("div");
    card.className = "listing-card" + (isBest ? " best" : "");
    card.innerHTML = `
      <div class="listing-left">
        <div class="site">${item.site}</div>
        <div class="name">${item.name}</div>
        <div class="details">
          ⭐ ${item.rating} (${item.reviews.toLocaleString("en-IN")}) ·
          🚚 ${item.delivery_days}d ·
          ${item.in_stock ? "In stock" : '<span class="out-of-stock">Out of stock</span>'}
        </div>
      </div>
      <div class="listing-right">
        <div class="price-tag">₹${item.price.toLocaleString("en-IN")}</div>
        <div class="score">Score: <b>${item.agent_score}</b>/100</div>
      </div>
    `;
    listingsBox.appendChild(card);
  });
}

searchBtn.addEventListener("click", () => runAgent(queryInput.value));
queryInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") runAgent(queryInput.value);
});

document.querySelectorAll(".chip").forEach(chip => {
  chip.addEventListener("click", () => {
    queryInput.value = chip.dataset.q;
    runAgent(chip.dataset.q);
  });
});

// ---- History panel ----
async function loadHistory() {
  historyList.innerHTML = "Loading...";
  try {
    const res = await fetch("/api/history");
    const items = await res.json();

    if (!items.length) {
      historyList.innerHTML = "<p style='color:var(--muted); font-size:13px;'>No searches yet. Try running the agent above!</p>";
      return;
    }

    historyList.innerHTML = "";
    items.forEach(item => {
      const row = document.createElement("div");
      row.className = "history-row";
      const date = new Date(item.searched_at).toLocaleString();
      row.innerHTML = `
        <div>
          <span class="history-query">${item.query}</span>
          <span class="history-date">${date}</span>
        </div>
        <div class="history-result">
          ${item.best_site ? `Best: ${item.best_site} — ₹${Number(item.best_price).toLocaleString("en-IN")}` : "No results"}
        </div>
      `;
      historyList.appendChild(row);
    });
  } catch (err) {
    historyList.innerHTML = "<p style='color:var(--bad); font-size:13px;'>Could not load history.</p>";
  }
}

historyBtn.addEventListener("click", () => {
  const isHidden = historyPanel.classList.contains("hidden");
  if (isHidden) {
    historyPanel.classList.remove("hidden");
    loadHistory();
  } else {
    historyPanel.classList.add("hidden");
  }
});
