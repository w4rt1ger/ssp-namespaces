from flask import Flask, render_template_string
from kubernetes import client, config

app = Flask(__name__)
config.load_incluster_config()

TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
<title>Cluster Namespaces</title>
</head>
<body>
<h1>Namespaces im Cluster</h1>
<ul>
{% for ns in namespaces %}
<li>{{ns}}</li>
{% endfor %}
<ul>
</body>
</html>
"""

@app.route("/")
def index():
    v1 = client.CoreV1Api()
    ns_list = v1.list_namespace()
    namespaces = [ns.metadata.name for ns in ns_list.items]
    return render_template_string(TEMPLATE, namespaces=namespaces)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)