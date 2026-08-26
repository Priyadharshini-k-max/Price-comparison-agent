# 🤖 Autonomous Price Comparison Agent

**Track:** AI Growth & Agentic Commerce

A full-stack, multi-user web app where an autonomous agent searches for a
product across multiple simulated e-commerce sites (Amazon, Flipkart,
Croma, Reliance Digital), scores every listing on price, rating, review
trust, delivery speed, and stock, and recommends the single best deal with
a plain-language explanation.

Now includes:
- 🔐 **User registration & login** (secure, salted password hashing)
- 🧑‍💻 **Personal dashboard** — run the agent, view your own search history
- 🛡️ **Admin panel** — user management, platform-wide stats, activity feed
- 🗄️ SQLite-backed accounts and search history (no external database needed)

---

## 🧠 How the Agent Works

1. **Search Agent** (`agent.py -> search_products`) — matches your query
   against a multi-site product catalog, favoring exact word matches over
   fuzzy similarity so results stay relevant.
2. **Scoring Agent** (`agent.py -> score_listing`) — weighted decision model:
   - Price: 40%
   - Rating: 25%
   - Review trust (volume): 15%
   - Delivery speed: 15%
   - Stock availability: hard gate
3. **Recommendation Agent** (`agent.py -> compare_and_recommend`) — ranks
   all listings, picks the best overall, and generates a reasoning trace.

The catalog (`data/products.json`) simulates 4 stores so the project runs
instantly, with no scraping, API keys, or internet access needed — ideal
for a live demo.

---

## 👥 User Roles

| Role  | Can do |
|-------|--------|
| **User**  | Sign up, log in, run the price comparison agent, view their own search history |
| **Admin** | Everything a user can do, plus: view platform-wide stats, see every user's activity, delete user accounts |

- The **very first account** ever created on a fresh install automatically becomes **Admin**.
- A guaranteed seed admin account is also created automatically:
  - **Email:** `admin@agent.com`
  - **Password:** `Admin@123`

  Change or remove this in `auth.py` (`SEED_ADMIN`) before any real deployment.

---

## 📁 Project Structure

```
price-comparison-agent/
├── main.py                # FastAPI app: routes, session auth, all APIs
├── agent.py                # Core agent logic (search, score, rank, recommend)
├── auth.py                 # User signup/login, password hashing, admin analytics
├── requirements.txt
├── data/
│   ├── products.json       # Simulated multi-site product catalog
│   └── users.db             # SQLite DB (auto-created on first run)
└── static/
    ├── login.html / signup.html    # Auth pages
    ├── dashboard.html               # Main agent UI (protected)
    ├── admin.html                    # Admin panel (admin-only)
    ├── auth.css / style.css / admin.css
    └── script.js / admin.js
```

---

## ▶️ How to Run (VS Code)

### 1. Open the folder in VS Code
Open the `price-comparison-agent` folder in VS Code.

### 2. Open a terminal
`Terminal` → `New Terminal` (or `` Ctrl+` ``)

### 3. (Recommended) Create a virtual environment
```bash
python -m venv venv
```
Activate it:
- **Windows:** `venv\Scripts\activate`
- **Mac/Linux:** `source venv/bin/activate`

If `python` isn't recognized on Windows, try `py` instead (`py -m venv venv`).

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Run the server
```bash
uvicorn main:app --reload
```

### 6. Open the app
Go to **http://127.0.0.1:8000** — you'll land on the login page.

- **Sign up** for a new account (first account = admin), or
- **Log in as the seeded admin:** `admin@agent.com` / `Admin@123`

---

## 🔌 API Endpoints

| Method | Endpoint                          | Auth needed | Description |
|--------|------------------------------------|-------------|--------------|
| POST   | `/api/signup`                      | No          | Create account |
| POST   | `/api/login`                       | No          | Log in, sets session cookie |
| GET    | `/api/me`                          | Yes         | Current logged-in user |
| GET    | `/logout`                          | Yes         | Clear session |
| POST   | `/api/search`                      | Yes         | Run the agent, logs to history |
| GET    | `/api/history`                     | Yes         | Your own past searches |
| GET    | `/api/admin/stats`                 | Admin       | Platform-wide stats |
| GET    | `/api/admin/users`                 | Admin       | All registered users |
| POST   | `/api/admin/users/{id}/delete`     | Admin       | Delete a user (and their history) |

---

## 🔒 Security Notes

- Passwords are **never stored in plaintext** — PBKDF2-SHA256 with a unique
  per-user salt (100,000 iterations).
- Sessions are signed cookies via Starlette's `SessionMiddleware`.
- **Before any real deployment:** change the `secret_key` in `main.py` and
  the seeded admin password in `auth.py`, and serve over HTTPS.

---

## 🚀 Extending This Project

- Swap `data/products.json` for real scraping or e-commerce APIs.
- Add an LLM step to turn the reasoning trace into a natural-language summary.
- Add price-history tracking + email/SMS alerts.
- Add password reset via email, and email verification on signup.
- Add role-based teams (e.g. multiple admins per organization).

---

## 🏆 Track Fit: AI Growth & Agentic Commerce

This project demonstrates an **autonomous agent** that performs a
multi-step commerce task (search → compare → decide → recommend) without
human intervention at each step, wrapped in a complete multi-user product
experience — registration, authenticated dashboards, personal history, and
an admin control panel — the kind of end-to-end system a real agentic
commerce product would need.
