const userGreeting = document.getElementById("userGreeting");
const totalUsersEl = document.getElementById("totalUsers");
const totalSearchesEl = document.getElementById("totalSearches");
const topQueryEl = document.getElementById("topQuery");
const usersTableBody = document.getElementById("usersTableBody");
const topQueriesList = document.getElementById("topQueriesList");
const recentActivityList = document.getElementById("recentActivityList");

async function loadMe() {
  try {
    const res = await fetch("/api/me");
    if (!res.ok) { window.location.href = "/login"; return; }
    const data = await res.json();
    if (!data.user.is_admin) { window.location.href = "/dashboard"; return; }
    userGreeting.textContent = `Hi, ${data.user.name} (Admin)`;
  } catch (e) {
    window.location.href = "/login";
  }
}

async function loadStats() {
  const res = await fetch("/api/admin/stats");
  if (res.status === 403) { window.location.href = "/dashboard"; return; }
  const data = await res.json();

  totalUsersEl.textContent = data.total_users;
  totalSearchesEl.textContent = data.total_searches;
  topQueryEl.textContent = data.top_queries.length ? data.top_queries[0].query : "—";

  topQueriesList.innerHTML = "";
  if (!data.top_queries.length) {
    topQueriesList.innerHTML = "<p style='color:var(--muted); font-size:13px;'>No searches yet.</p>";
  } else {
    data.top_queries.forEach(q => {
      const row = document.createElement("div");
      row.className = "query-row";
      row.innerHTML = `<span>${q.query}</span><span class="query-count">${q.cnt}×</span>`;
      topQueriesList.appendChild(row);
    });
  }

  recentActivityList.innerHTML = "";
  if (!data.recent_activity.length) {
    recentActivityList.innerHTML = "<p style='color:var(--muted); font-size:13px;'>No activity yet.</p>";
  } else {
    data.recent_activity.forEach(a => {
      const row = document.createElement("div");
      row.className = "activity-row";
      const date = new Date(a.searched_at).toLocaleString();
      const bestText = a.best_site ? `${a.best_site} — ₹${Number(a.best_price).toLocaleString("en-IN")}` : "no result";
      row.innerHTML = `
        <div>
          <div>${a.user_name} searched "<b>${a.query}</b>"</div>
          <div class="activity-meta">${date} · Best: ${bestText}</div>
        </div>
      `;
      recentActivityList.appendChild(row);
    });
  }
}

async function loadUsers() {
  const res = await fetch("/api/admin/users");
  const users = await res.json();

  usersTableBody.innerHTML = "";
  users.forEach(u => {
    const tr = document.createElement("tr");
    const joined = new Date(u.created_at).toLocaleDateString();
    tr.innerHTML = `
      <td>${u.name}</td>
      <td>${u.email}</td>
      <td><span class="role-badge ${u.is_admin ? 'role-admin' : 'role-user'}">${u.is_admin ? 'Admin' : 'User'}</span></td>
      <td>${u.search_count}</td>
      <td>${joined}</td>
      <td><button class="delete-btn" data-id="${u.id}" ${u.is_admin ? 'disabled' : ''}>Delete</button></td>
    `;
    usersTableBody.appendChild(tr);
  });

  document.querySelectorAll(".delete-btn").forEach(btn => {
    btn.addEventListener("click", async () => {
      if (btn.disabled) return;
      if (!confirm("Delete this user and all their search history? This cannot be undone.")) return;

      btn.disabled = true;
      btn.textContent = "Deleting...";
      const res = await fetch(`/api/admin/users/${btn.dataset.id}/delete`, { method: "POST" });
      if (res.ok) {
        loadUsers();
        loadStats();
      } else {
        const data = await res.json();
        alert(data.error || "Could not delete user.");
        btn.disabled = false;
        btn.textContent = "Delete";
      }
    });
  });
}

loadMe();
loadStats();
loadUsers();
