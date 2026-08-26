from fastapi import FastAPI, Request, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from pydantic import BaseModel

import auth
from agent import compare_and_recommend, load_products

app = FastAPI(title="Autonomous Price Comparison Agent")

# Secret key used to sign session cookies. In a real deployment, load this
# from an environment variable instead of hardcoding it.
app.add_middleware(SessionMiddleware, secret_key="change-this-secret-key-in-production")

auth.init_db()


# ---------------------------------------------------------------------------
# Request/response models
# ---------------------------------------------------------------------------

class SignupRequest(BaseModel):
    name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class SearchRequest(BaseModel):
    query: str


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------

def current_user(request: Request):
    user = request.session.get("user")
    return user


def require_login(request: Request):
    user = current_user(request)
    if not user:
        return None
    return user


def require_admin(request: Request):
    user = current_user(request)
    if not user or not user.get("is_admin"):
        return None
    return user


# ---------------------------------------------------------------------------
# Page routes (serve HTML, redirect based on auth state)
# ---------------------------------------------------------------------------

@app.get("/")
def root(request: Request):
    user = current_user(request)
    if not user:
        return RedirectResponse("/login")
    if user.get("is_admin"):
        return RedirectResponse("/admin")
    return RedirectResponse("/dashboard")


@app.get("/login")
def login_page(request: Request):
    if current_user(request):
        return RedirectResponse("/")
    return FileResponse("static/login.html")


@app.get("/signup")
def signup_page(request: Request):
    if current_user(request):
        return RedirectResponse("/")
    return FileResponse("static/signup.html")


@app.get("/dashboard")
def dashboard_page(request: Request):
    if not require_login(request):
        return RedirectResponse("/login")
    return FileResponse("static/dashboard.html")


@app.get("/admin")
def admin_page(request: Request):
    if not require_admin(request):
        return RedirectResponse("/login")
    return FileResponse("static/admin.html")


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login")


# ---------------------------------------------------------------------------
# Auth API
# ---------------------------------------------------------------------------

@app.post("/api/signup")
def api_signup(req: SignupRequest):
    success, message = auth.create_user(req.name, req.email, req.password)
    return {"success": success, "message": message}


@app.post("/api/login")
def api_login(req: LoginRequest, request: Request):
    success, result = auth.verify_user(req.email, req.password)
    if not success:
        return JSONResponse({"success": False, "message": result}, status_code=401)

    request.session["user"] = result
    redirect_to = "/admin" if result.get("is_admin") else "/dashboard"
    return {"success": True, "message": "Login successful.", "redirect": redirect_to, "user": result}


@app.get("/api/me")
def api_me(request: Request):
    user = current_user(request)
    if not user:
        return JSONResponse({"authenticated": False}, status_code=401)
    return {"authenticated": True, "user": user}


# ---------------------------------------------------------------------------
# Agent API (protected - must be logged in)
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/products")
def all_products(request: Request):
    if not require_login(request):
        return JSONResponse({"error": "Not authenticated"}, status_code=401)
    return load_products()


@app.post("/api/search")
def search(req: SearchRequest, request: Request):
    user = require_login(request)
    if not user:
        return JSONResponse({"error": "Not authenticated"}, status_code=401)

    result = compare_and_recommend(req.query)

    best = result.get("recommendation")
    auth.log_search(
        user_id=user["id"],
        query=req.query,
        result_count=len(result.get("listings", [])),
        best_site=best["site"] if best else None,
        best_price=best["price"] if best else None
    )
    return result


@app.get("/api/history")
def history(request: Request):
    user = require_login(request)
    if not user:
        return JSONResponse({"error": "Not authenticated"}, status_code=401)
    return auth.get_user_history(user["id"])


# ---------------------------------------------------------------------------
# Admin API (protected - must be admin)
# ---------------------------------------------------------------------------

@app.get("/api/admin/stats")
def admin_stats(request: Request):
    if not require_admin(request):
        return JSONResponse({"error": "Admin access required"}, status_code=403)
    return auth.admin_get_stats()


@app.get("/api/admin/users")
def admin_users(request: Request):
    if not require_admin(request):
        return JSONResponse({"error": "Admin access required"}, status_code=403)
    return auth.admin_get_all_users()


@app.post("/api/admin/users/{user_id}/delete")
def admin_delete_user(user_id: int, request: Request):
    admin = require_admin(request)
    if not admin:
        return JSONResponse({"error": "Admin access required"}, status_code=403)
    if user_id == admin["id"]:
        return JSONResponse({"error": "You cannot delete your own admin account."}, status_code=400)
    auth.admin_delete_user(user_id)
    return {"success": True}


# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------

app.mount("/static", StaticFiles(directory="static"), name="static")
