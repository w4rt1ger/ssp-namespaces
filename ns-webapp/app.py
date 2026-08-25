from flask import Flask, render_template_string, request, redirect, url_for
from kubernetes import client, config
from kubernetes.client.rest import ApiException
import re

app = Flask(__name__)
config.load_incluster_config()

TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
<title>Cluster Namespaces</title>
<style>
  body { font-family: Arial, sans-serif; background:#0f172a; color:#e2e8f0; padding:40px; }
  h1 { color:#38bdf8; }
  ul { list-style:none; padding:0; max-width:400px; }
  li { background:#1e293b; margin:8px 0; padding:12px 20px; border-radius:8px; }
  form { margin-top:30px; max-width:400px; display:flex; gap:8px; }
  input[type=text] {
    flex:1; padding:10px; border-radius:6px; border:1px solid #334155;
    background:#1e293b; color:#e2e8f0;
  }
  button {
    padding:10px 16px; border:none; border-radius:6px;
    background:#38bdf8; color:#0f172a; font-weight:bold; cursor:pointer;
  }
  button:hover { background:#0ea5e9; }
  .error { color:#f87171; margin-top:10px; }
  .success { color:#4ade80; margin-top:10px; }
</style>
</head>
<body>
  <h1>📦 Namespaces im Cluster</h1>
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

def get_namespaces():
    v1 = client.CoreV1Api()
    return [ns.metadata.name for ns in v1.list_namespace().items]

@app.route("/")
def index():
    return render_template_string(TEMPLATE, namespaces=get_namespaces())

@app.route("/create-namespace", methods=["POST"])
def create_namespace():
    name = request.form.get("ns_name", "").strip().lower()
    error = None
    success = None

    # Validierung: gültiger K8s-Name (RFC 1123 Label)
    if not re.match(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$", name):
        error = "Ungültiger Name. Nur Kleinbuchstaben, Zahlen und '-' erlaubt."
    else:
        v1 = client.CoreV1Api()
        body = client.V1Namespace(
            metadata=client.V1ObjectMeta(name=name)
        )
        try:
            v1.create_namespace(body)
            success = f"Namespace '{name}' wurde erstellt."
        except ApiException as e:
            if e.status == 409:
                error = f"Namespace '{name}' existiert bereits."
            else:
                error = f"Fehler: {e.reason}"

    return render_template_string(TEMPLATE, namespaces=get_namespaces(), error=error, success=success)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)