"""Convert constrained service requests into review-only deployment previews."""
import argparse
import json
from pathlib import Path
import re

# Labeled intent examples; learned-by-example classifier is only a router.
EXAMPLES = {
    "python-http": ("python web service", "python api", "python http service", "python web api"),
    "node-http": ("node web service", "javascript api", "node http api"),
    "database": ("postgres database", "sql datastore", "redis cache"),
}
PATTERN = re.compile(
    r"(?:preview|scaffold|create|build) (?:a |an )?([a-z ]+) named "
    r"([a-z][a-z0-9-]{1,30}[a-z0-9]) (?:for|in) (dev|development|staging)\.?"
)
BASE = "python@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e"
APP = '''from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, payload = (200, b"ready\\n") if self.path == "/readyz" else (404, b"not found\\n")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
'''


def recognize(request):
    if not request.isascii() or not 1 <= len(request) <= 180:
        raise ValueError("request outside supported format")
    match = PATTERN.fullmatch(" ".join(request.lower().split()))
    if not match:
        raise ValueError("request outside supported format")
    description, name, environment = match.groups()
    tokens = set(description.split())
    ranked = []
    for label, phrases in EXAMPLES.items():
        examples = [set(s.split()) for s in phrases]
        score = max(len(tokens & s) / len(tokens | s) for s in examples)
        ranked.append((score, label))
    (score, category), (runner_up, _) = sorted(ranked, reverse=True)[:2]
    safe_words = {"python", "http", "web", "service", "api"}
    if (category != "python-http" or score < 0.75 or score-runner_up < 0.20 or
            tokens - safe_words or "python" not in tokens or len(tokens) < 2):
        raise ValueError("unsupported or ambiguous workload")
    return {"name": name, "environment": "dev" if environment == "development" else environment,
            "template": category, "intent_similarity": round(score, 3)}


def render(intent):
    name = intent["name"]
    ns = "idp-" + intent["environment"]
    selector = {"app": name}
    deployment = {"apiVersion":"apps/v1","kind":"Deployment",
                  "metadata":{"name":name,"namespace":ns},
                  "spec":{"replicas":0,"selector":{"matchLabels":selector},
                          "template":{"metadata":{"labels":selector},"spec":{
                              "automountServiceAccountToken":False,
                              "securityContext":{"runAsNonRoot":True,"runAsUser":65532,
                                                 "seccompProfile":{"type":"RuntimeDefault"}},
                              "containers":[{"name":"web","image":"idp-preview/"+name+":review",
                                             "imagePullPolicy":"Never",
                                             "ports":[{"containerPort":8080}],
                                             "readinessProbe":{"httpGet":{"path":"/readyz","port":8080}},
                                             "resources":{"requests":{"cpu":"25m","memory":"32Mi"},
                                                          "limits":{"cpu":"100m","memory":"64Mi"}},
                                             "securityContext":{"allowPrivilegeEscalation":False,
                                                                "readOnlyRootFilesystem":True,
                                                                "capabilities":{"drop":["ALL"]}}}]}}}}
    service = {"apiVersion":"v1","kind":"Service","metadata":{"name":name,"namespace":ns},
               "spec":{"type":"ClusterIP","selector":selector,"ports":[{"port":8080}]}}
    tf = {"terraform":{"required_version":">= 1.6.0"},
          "resource":{"terraform_data":{"review":{"input":{
              "project":name,"environment":intent["environment"],"template":intent["template"]}}}}}
    docker = f"FROM {BASE}\nWORKDIR /app\nCOPY app.py .\nUSER 65532:65532\nEXPOSE 8080\nCMD [\"python\", \"-B\", \"app.py\"]\n"
    review = {**intent, "state":"preview_only", "approval_required":True,
              "notes":["review source and image provenance","review namespace and network isolation",
                       "no deployment or Terraform apply was performed"]}
    pretty = lambda x: json.dumps(x, indent=2, sort_keys=True)+"\n"
    return {"app.py":APP, "Dockerfile":docker,
            "kubernetes.json":pretty({"apiVersion":"v1","kind":"List","items":[deployment,service]}),
            "main.tf.json":pretty(tf), "review.json":pretty(review)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        files = render(recognize(args.request))
        args.out.mkdir(mode=0o700)  # Existing output paths are never overwritten.
        for filename, data in files.items():
            with (args.out / filename).open("x", encoding="utf-8") as stream:
                stream.write(data)
    except (ValueError, OSError):
        parser.exit(2, "Preview refused: unsupported request or unavailable new output directory.\n")
    print("Preview written; no infrastructure changes made.")


if __name__ == "__main__":
    main()
