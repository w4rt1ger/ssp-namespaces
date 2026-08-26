import os
import re
from functools import wraps
from flask import Flask, render_template_string, request, redirect, url_for, session
from authlib.integrations.flask_client import OAuth
from kubernetes import client, config
from kubernetes.client.rest import ApiException

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]

config.load_incluster_config()

# --- Okta OAuth Setup ---
oauth = OAuth(app)
oauth.register(
    name="okta",
    client_id=os.environ["OKTA_CLIENT_ID"],
    client_secret=os.environ["OKTA_CLIENT_SECRET"],
    server_metadata_url=f'{os.environ["OKTA_ISSUER"]}/.well-known/openid-configuration',
    client_kwargs={"scope": "openid profile email"},
)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return decorated

TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
<title>Cluster Namespaces</title>
<style>
  body { font-family: Arial, sans-serif; background:#0f172a; color:#e2e8f0; padding:40px; }
  h1 { color:#38bdf8; }
  .topbar { display:flex; justify-content:space-between; align-items:center; max-width:500px; }
  ul { list-style:none; padding:0; max-width:400px; }
  li { background:#1e293b; margin:8px 0; padding:12px 20px; border-radius:8px; }
  form { margin-top:30px; max-width:400px; display:flex; gap:8px; }
  input[type=text] {
    flex:1; padding:10px; border-radius:6px; border:1px solid #334155;
    background:#1e293b; color:#e2e8f0;
  }
  button, .logout-btn {
    padding:10px 16px; border:none; border-radius:6px;
    background:#38bdf8; color:#0f172a; font-weight:bold; cursor:pointer;
    text-decoration:none;
  }
  button:hover, .logout-btn:hover { background:#0ea5e9; }
  .error { color:#f87171; margin-top:10px; }
  .success { color:#4ade80; margin-top:10px; }
  .user { color:#94a3b8; font-size:14px; }
</style>
</head>
<body>
  <div class="topbar">
    <h1>📦 Namespaces</h1>
    <div>
      <span class="user">👤 {{ user }}</span>
      <a class="logout-btn" href="/logout">Logout</a>
    </div>
  </div>

  <ul>
  {% for ns in namespaces %}
    <li>{{ ns }}</li>
  {% endfor %}
  </ul>

  <form method="POST" action="/create-namespace">
    <input type="text" name="ns_name" placeholder="neuer-namespace-name" required
           pattern="[a-z0-9]([-a-z0-9]*[a-z0-9])?" title="nur Kleinbuchstaben, Zahlen und Bindestriche">
    <button type="submit">Erstellen</button>
  </form>

  {% if error %}<p class="error">⚠️ {{ error }}</p>{% endif %}
  {% if success %}<p class="success">✅ {{ success }}</p>{% endif %}
</body>
</html>
"""

LOGIN_PAGE = """
<!DOCTYPE html>
<html>
<head><title>Login</title>
<style>
  body { font-family: Arial, sans-serif; background:#0f172a; color:#e2e8f0;
         display:flex; align-items:center; justify-content:center; height:100vh; }
  .box { text-align:center; }
  a { padding:14px 28px; background:#38bdf8; color:#0f172a; font-weight:bold;
      border-radius:8px; text-decoration:none; }
  a:hover { background:#0ea5e9; }
</style>
</head>
<body>
  <div class="box">
    <h1>🔒 Login erforderlich</h1>
    <p>Bitte mit Okta anmelden, um Namespaces zu verwalten.</p>
    <a href="/login">Mit Okta anmelden</a>
  </div>
</body>
</html>
"""

def get_namespaces():
    v1 = client.CoreV1Api()
    return [ns.metadata.name for ns in v1.list_namespace().items]

@app.route("/")
@login_required
def index():
    return render_template_string(TEMPLATE, namespaces=get_namespaces(), user=session["user"]["email"])

@app.route("/login")
def login():
    redirect_uri = url_for("authorize", _external=True)
    return oauth.okta.authorize_redirect(redirect_uri)

@app.route("/authorize")
def authorize():
    token = oauth.okta.authorize_access_token()
    userinfo = token.get("userinfo") or oauth.okta.userinfo()
    session["user"] = {
        "email": userinfo.get("email", "unbekannt"),
        "name": userinfo.get("name", ""),
    }
    return redirect(url_for("index"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login_page"))

@app.route("/login-page")
def login_page():
    return LOGIN_PAGE

@app.route("/create-namespace", methods=["POST"])
@login_required
def create_namespace():
    name = request.form.get("ns_name", "").strip().lower()
    error = None
    success = None

    if not re.match(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$", name):
        error = "Ungültiger Name. Nur Kleinbuchstaben, Zahlen und '-' erlaubt."
    else:
        v1 = client.CoreV1Api()
        body = client.V1Namespace(metadata=client.V1ObjectMeta(name=name))
        try:
            v1.create_namespace(body)
            success = f"Namespace '{name}' wurde erstellt."
        except ApiException as e:
            if e.status == 409:
                error = f"Namespace '{name}' existiert bereits."
            else:
                error = f"Fehler: {e.reason}"

    return render_template_string(
        TEMPLATE, namespaces=get_namespaces(), error=error, success=success,
        user=session["user"]["email"]
    )

# Sorgt dafür, dass nicht eingeloggte User auf die Login-Seite kommen statt Redirect-Loop
@app.errorhandler(401)
def unauthorized(e):
    return redirect(url_for("login_page"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)