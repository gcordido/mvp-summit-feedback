"""
Local development server for testing the frontend + API without Azure.
Uses in-memory storage instead of Cosmos DB.
Run: python scripts/dev_server.py
"""
import json
import csv
import io
import uuid
import hashlib
import secrets
from datetime import datetime, timezone, timedelta
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import os

os.chdir(os.path.join(os.path.dirname(__file__), ".."))

JWT_SECRET = "dev-secret"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "change-me"

TOPICS = [
    {"id": "foundry-agents", "name": "Foundry Agents", "category": "Foundry", "description": "Foundry Agents capabilities and experiences", "active": True},
    {"id": "observability", "name": "Observability", "category": "Foundry", "description": "Observability, monitoring, and diagnostics", "active": True},
    {"id": "foundry-models", "name": "Foundry Models", "category": "Foundry", "description": "Foundry Models catalog and model management", "active": True},
    {"id": "foundry-control-plane", "name": "Foundry Control Plane", "category": "Foundry", "description": "Foundry Control Plane management and orchestration", "active": True},
    {"id": "foundry-local", "name": "Foundry Local", "category": "Foundry", "description": "Foundry Local development and on-device experiences", "active": True},
    {"id": "foundry-iq", "name": "Foundry IQ", "category": "Foundry", "description": "Foundry IQ intelligence and insights", "active": True},
    {"id": "agent-framework", "name": "Agent Framework", "category": "AI", "description": "Agent Framework for building AI agents", "active": True},
    {"id": "foundry-sdk-api", "name": "Foundry SDK/API", "category": "Foundry", "description": "Foundry SDK and API development experience", "active": True},
    {"id": "speech-services", "name": "Speech Services", "category": "AI", "description": "Azure Speech Services and voice capabilities", "active": True},
    {"id": "other", "name": "Other / Not Listed", "category": "General", "description": "Feedback on topics not listed above", "active": True},
]

FEEDBACK_STORE = []

# Simple JWT using HMAC (no pyjwt dependency needed)
import hmac
import base64


def b64url_encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def b64url_decode(s):
    s += "=" * (4 - len(s) % 4)
    return base64.urlsafe_b64decode(s)

def create_token(username):
    header = b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload_data = {
        "sub": username,
        "role": "admin",
        "exp": (datetime.now(timezone.utc) + timedelta(hours=24)).timestamp(),
    }
    payload = b64url_encode(json.dumps(payload_data).encode())
    sig_input = f"{header}.{payload}".encode()
    signature = b64url_encode(hmac.new(JWT_SECRET.encode(), sig_input, hashlib.sha256).digest())
    return f"{header}.{payload}.{signature}"

def verify_token(token):
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        sig_input = f"{parts[0]}.{parts[1]}".encode()
        expected_sig = b64url_encode(hmac.new(JWT_SECRET.encode(), sig_input, hashlib.sha256).digest())
        if not hmac.compare_digest(parts[2], expected_sig):
            return None
        payload = json.loads(b64url_decode(parts[1]))
        if payload.get("exp", 0) < datetime.now(timezone.utc).timestamp():
            return None
        return payload
    except Exception:
        return None


class DevHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory="frontend", **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/api/topics":
            self._json_response(TOPICS)
        elif path == "/api/speech-token":
            self._handle_speech_token()
        elif path == "/api/admin/feedback":
            self._handle_admin_list_feedback(params)
        elif path.startswith("/api/admin/feedback/"):
            self._handle_admin_get_feedback(path, params)
        elif path == "/api/admin/export":
            self._handle_admin_export(params)
        else:
            super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        body = self._read_json_body()

        if path == "/api/feedback":
            self._handle_submit_feedback(body)
        elif path == "/api/admin/login":
            self._handle_admin_login(body)
        else:
            self._json_response({"error": "Not found"}, 404)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        try:
            return json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, ValueError):
            return {}

    def _json_response(self, data, status=200, headers=None):
        body = json.dumps(data, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if headers:
            for k, v in headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _check_admin(self):
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            self._json_response({"error": "Unauthorized"}, 401)
            return False
        payload = verify_token(auth[7:])
        if not payload:
            self._json_response({"error": "Unauthorized"}, 401)
            return False
        return True

    def _handle_speech_token(self):
        speech_key = os.environ.get("SPEECH_KEY")
        speech_region = os.environ.get("SPEECH_REGION")
        if not speech_key or not speech_region:
            self._json_response({"error": "Speech services not configured. Set SPEECH_KEY and SPEECH_REGION env vars."}, 503)
            return
        import urllib.request
        url = f"https://{speech_region}.api.cognitive.microsoft.com/sts/v1.0/issueToken"
        req = urllib.request.Request(url, data=b"", headers={"Ocp-Apim-Subscription-Key": speech_key}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                token = resp.read().decode()
            self._json_response({"token": token, "region": speech_region})
        except Exception as e:
            print(f"  Speech token error: {e}")
            self._json_response({"error": "Failed to get speech token"}, 500)

    def _handle_submit_feedback(self, body):
        content = (body.get("content") or "").strip()
        topic_id = (body.get("topic_id") or "").strip()
        if not content or not topic_id:
            self._json_response({"error": "Content and topic_id are required"}, 400)
            return
        doc = {
            "id": str(uuid.uuid4()),
            "topic_id": topic_id,
            "content": content,
            "submitter_name": body.get("submitter_name"),
            "submitter_email": body.get("submitter_email"),
            "source": body.get("source", "online"),
            "session_name": body.get("session_name"),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        FEEDBACK_STORE.append(doc)
        self._json_response({"success": True, "id": doc["id"]}, 201)

    def _handle_admin_login(self, body):
        username = body.get("username", "")
        password = body.get("password", "")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            token = create_token(username)
            self._json_response({"token": token})
        else:
            self._json_response({"error": "Invalid credentials"}, 401)

    def _handle_admin_list_feedback(self, params):
        if not self._check_admin():
            return
        items = list(FEEDBACK_STORE)
        topic = params.get("topic", [None])[0]
        source = params.get("source", [None])[0]
        search = params.get("search", [None])[0]
        if topic:
            items = [f for f in items if f["topic_id"] == topic]
        if source:
            items = [f for f in items if f["source"] == source]
        if search:
            items = [f for f in items if search.lower() in f["content"].lower()]
        items.sort(key=lambda x: x["created_at"], reverse=True)
        page = int(params.get("page", [1])[0])
        page_size = int(params.get("page_size", [20])[0])
        total = len(items)
        start = (page - 1) * page_size
        page_items = items[start:start + page_size]
        topic_map = {t["id"]: t["name"] for t in TOPICS}
        for item in page_items:
            item["topic_name"] = topic_map.get(item["topic_id"], item["topic_id"])
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        by_source = {}
        by_topic = {}
        for f in FEEDBACK_STORE:
            by_source[f["source"]] = by_source.get(f["source"], 0) + 1
            by_topic[f["topic_id"]] = by_topic.get(f["topic_id"], 0) + 1
        today_count = sum(1 for f in FEEDBACK_STORE if f["created_at"].startswith(today))
        self._json_response({
            "items": page_items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "stats": {"total": len(FEEDBACK_STORE), "today": today_count, "by_source": by_source, "by_topic": by_topic},
        })

    def _handle_admin_get_feedback(self, path, params):
        if not self._check_admin():
            return
        feedback_id = path.split("/")[-1]
        item = next((f for f in FEEDBACK_STORE if f["id"] == feedback_id), None)
        if not item:
            self._json_response({"error": "Not found"}, 404)
            return
        topic_map = {t["id"]: t["name"] for t in TOPICS}
        item["topic_name"] = topic_map.get(item["topic_id"], item["topic_id"])
        self._json_response(item)

    def _handle_admin_export(self, params):
        if not self._check_admin():
            return
        items = list(FEEDBACK_STORE)
        topic = params.get("topic", [None])[0]
        source = params.get("source", [None])[0]
        if topic:
            items = [f for f in items if f["topic_id"] == topic]
        if source:
            items = [f for f in items if f["source"] == source]
        fmt = params.get("format", ["csv"])[0]
        topic_map = {t["id"]: t["name"] for t in TOPICS}
        if fmt == "json":
            cleaned = [{"id": f["id"], "topic": topic_map.get(f["topic_id"], ""), "content": f["content"], "source": f["source"], "submitter_name": f.get("submitter_name"), "created_at": f["created_at"]} for f in items]
            body = json.dumps(cleaned, indent=2).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Disposition", "attachment; filename=feedback.json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["ID", "Topic", "Content", "Source", "Submitter", "Date"])
            for f in items:
                writer.writerow([f["id"], topic_map.get(f["topic_id"], ""), f["content"], f["source"], f.get("submitter_name", ""), f["created_at"]])
            body = output.getvalue().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/csv")
            self.send_header("Content-Disposition", "attachment; filename=feedback.csv")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, format, *args):
        print(f"  {args[0]}")


if __name__ == "__main__":
    port = 4280
    print(f"\n  🚀 MVP Summit Feedback — Local Dev Server")
    print(f"  ──────────────────────────────────────────")
    print(f"  Landing page:  http://localhost:{port}/")
    print(f"  Submit form:   http://localhost:{port}/submit.html")
    print(f"  Kiosk mode:    http://localhost:{port}/kiosk.html?topic=github")
    print(f"  Voice capture: http://localhost:{port}/voice.html")
    print(f"  Admin login:   http://localhost:{port}/admin/login.html")
    print(f"  ──────────────────────────────────────────")
    print(f"  Admin credentials: admin / change-me")
    print(f"  Data is in-memory (resets on restart)\n")

    server = HTTPServer(("localhost", port), DevHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Server stopped.")
