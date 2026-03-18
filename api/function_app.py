import azure.functions as func
import json
import csv
import io
import os
import logging

from cosmos import list_topics, get_topic, create_feedback, get_feedback, list_feedback, get_feedback_stats, export_feedback, seed_topics
from auth import verify_admin, create_token, get_admin_from_request

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

# Seed topics on cold start
try:
    seed_topics()
except Exception as e:
    logging.warning(f"Could not seed topics on startup: {e}")


def json_response(data, status_code=200):
    return func.HttpResponse(
        json.dumps(data, default=str),
        status_code=status_code,
        mimetype="application/json",
    )


def error_response(message, status_code=400):
    return json_response({"error": message}, status_code)


def require_admin(req):
    admin = get_admin_from_request(req)
    if not admin:
        return None, error_response("Unauthorized", 401)
    return admin, None


# ── Public Endpoints ──────────────────────────────────────────


@app.route(route="speech-token", methods=["GET"])
def get_speech_token(req: func.HttpRequest) -> func.HttpResponse:
    speech_key = os.environ.get("SPEECH_KEY")
    speech_region = os.environ.get("SPEECH_REGION")
    if not speech_key or not speech_region:
        return error_response("Speech services not configured", 503)

    import requests
    token_url = f"https://{speech_region}.api.cognitive.microsoft.com/sts/v1.0/issueToken"
    headers = {"Ocp-Apim-Subscription-Key": speech_key}
    try:
        resp = requests.post(token_url, headers=headers, timeout=5)
        resp.raise_for_status()
        return json_response({"token": resp.text, "region": speech_region})
    except Exception as e:
        logging.error(f"Failed to get speech token: {e}")
        return error_response("Failed to get speech token", 500)


@app.route(route="topics", methods=["GET"])
def get_topics(req: func.HttpRequest) -> func.HttpResponse:
    topics = list_topics(active_only=True)
    cleaned = [
        {"id": t["id"], "name": t["name"], "category": t.get("category"), "description": t.get("description"), "active": t.get("active", True)}
        for t in topics
    ]
    return json_response(cleaned)


@app.route(route="feedback", methods=["POST"])
def submit_feedback(req: func.HttpRequest) -> func.HttpResponse:
    try:
        body = req.get_json()
    except ValueError:
        return error_response("Invalid JSON body")

    content = body.get("content", "").strip()
    topic_id = body.get("topic_id", "").strip()

    if not content:
        return error_response("Content is required")
    if not topic_id:
        return error_response("Topic is required")

    topic = get_topic(topic_id)
    if not topic:
        return error_response("Invalid topic", 404)

    doc = create_feedback({
        "topic_id": topic_id,
        "content": content,
        "submitter_name": body.get("submitter_name"),
        "submitter_email": body.get("submitter_email"),
        "source": body.get("source", "online"),
        "session_name": body.get("session_name"),
    })
    return json_response({"success": True, "id": doc["id"]}, 201)


# ── Admin Endpoints ───────────────────────────────────────────


@app.route(route="admin/login", methods=["POST"])
def admin_login(req: func.HttpRequest) -> func.HttpResponse:
    try:
        body = req.get_json()
    except ValueError:
        return error_response("Invalid JSON body")

    username = body.get("username", "")
    password = body.get("password", "")

    if not verify_admin(username, password):
        return error_response("Invalid credentials", 401)

    token = create_token(username)
    return json_response({"token": token})


@app.route(route="admin/feedback", methods=["GET"])
def admin_list_feedback(req: func.HttpRequest) -> func.HttpResponse:
    admin, err = require_admin(req)
    if err:
        return err

    topic = req.params.get("topic")
    source = req.params.get("source")
    search = req.params.get("search")
    try:
        page = int(req.params.get("page", "1"))
        page_size = int(req.params.get("page_size", "20"))
    except ValueError:
        return error_response("Invalid parameter", 400)

    result = list_feedback(
        topic_id=topic,
        source=source,
        search=search,
        page=page,
        page_size=page_size,
    )

    stats = get_feedback_stats()

    # Enrich items with topic names
    topics = {t["id"]: t["name"] for t in list_topics(active_only=False)}
    for item in result["items"]:
        item["topic_name"] = topics.get(item.get("topic_id"), item.get("topic_id", ""))

    return json_response({
        "items": result["items"],
        "total": result["total"],
        "page": result["page"],
        "page_size": result["page_size"],
        "stats": stats,
    })


@app.route(route="admin/feedback/{feedback_id}", methods=["GET"])
def admin_get_feedback(req: func.HttpRequest) -> func.HttpResponse:
    admin, err = require_admin(req)
    if err:
        return err

    feedback_id = req.route_params.get("feedback_id")
    topic_id = req.params.get("topic_id")

    if not topic_id:
        return error_response("topic_id query parameter is required")

    item = get_feedback(feedback_id, topic_id)
    if not item:
        return error_response("Feedback not found", 404)

    topics = {t["id"]: t["name"] for t in list_topics(active_only=False)}
    item["topic_name"] = topics.get(item.get("topic_id"), item.get("topic_id", ""))

    return json_response(item)


@app.route(route="admin/export", methods=["GET"])
def admin_export(req: func.HttpRequest) -> func.HttpResponse:
    admin, err = require_admin(req)
    if err:
        return err

    topic = req.params.get("topic")
    source = req.params.get("source")
    search = req.params.get("search")
    fmt = req.params.get("format", "csv")

    items = export_feedback(topic_id=topic, source=source, search=search)

    topics = {t["id"]: t["name"] for t in list_topics(active_only=False)}
    for item in items:
        item["topic_name"] = topics.get(item.get("topic_id"), item.get("topic_id", ""))

    if fmt == "json":
        cleaned = [
            {
                "id": it.get("id"),
                "topic": it.get("topic_name"),
                "content": it.get("content"),
                "source": it.get("source"),
                "submitter_name": it.get("submitter_name"),
                "submitter_email": it.get("submitter_email"),
                "session_name": it.get("session_name"),
                "created_at": it.get("created_at"),
            }
            for it in items
        ]
        return func.HttpResponse(
            json.dumps(cleaned, default=str, indent=2),
            mimetype="application/json",
            headers={"Content-Disposition": "attachment; filename=feedback.json"},
        )

    # CSV export
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Topic", "Content", "Source", "Submitter Name", "Submitter Email", "Session", "Date"])
    for it in items:
        writer.writerow([
            it.get("id"),
            it.get("topic_name"),
            it.get("content"),
            it.get("source"),
            it.get("submitter_name", ""),
            it.get("submitter_email", ""),
            it.get("session_name", ""),
            it.get("created_at"),
        ])

    return func.HttpResponse(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=feedback.csv"},
    )
