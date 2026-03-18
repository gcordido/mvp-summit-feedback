import os
import uuid
from datetime import datetime, timezone
from azure.cosmos import CosmosClient, PartitionKey, exceptions

_client = None

SAMPLE_TOPICS = [
    {"id": "azure-devops", "name": "Azure DevOps", "category": "Developer Tools", "description": "Azure Boards, Pipelines, Repos, and more", "active": True},
    {"id": "github", "name": "GitHub", "category": "Developer Tools", "description": "GitHub platform, Copilot, Actions, and ecosystem", "active": True},
    {"id": "visual-studio", "name": "Visual Studio", "category": "Developer Tools", "description": "Visual Studio IDE and extensions", "active": True},
    {"id": "vs-code", "name": "VS Code", "category": "Developer Tools", "description": "Visual Studio Code editor and extensions", "active": True},
    {"id": "dotnet", "name": ".NET", "category": "Frameworks", "description": ".NET runtime, ASP.NET, MAUI, and libraries", "active": True},
    {"id": "azure-ai", "name": "Azure AI", "category": "AI & ML", "description": "Azure OpenAI, Cognitive Services, ML platform", "active": True},
    {"id": "microsoft-365", "name": "Microsoft 365", "category": "Productivity", "description": "Microsoft 365 platform, Graph API, Teams development", "active": True},
    {"id": "power-platform", "name": "Power Platform", "category": "Low Code", "description": "Power Apps, Power Automate, Power BI", "active": True},
    {"id": "azure-cloud", "name": "Azure Cloud", "category": "Cloud", "description": "Azure compute, storage, networking, and services", "active": True},
    {"id": "windows", "name": "Windows", "category": "Platforms", "description": "Windows platform, WinUI, and developer experience", "active": True},
    {"id": "security", "name": "Security", "category": "Security", "description": "Microsoft Security, Defender, identity and access", "active": True},
    {"id": "general", "name": "General / Other", "category": "General", "description": "General feedback about the MVP Summit experience", "active": True},
]


def get_cosmos_client():
    global _client
    if _client is None:
        endpoint = os.environ["COSMOS_ENDPOINT"]
        key = os.environ["COSMOS_KEY"]
        _client = CosmosClient(endpoint, credential=key)
    return _client


def get_database():
    client = get_cosmos_client()
    db_name = os.getenv("COSMOS_DATABASE", "mvp-summit-feedback")
    return client.create_database_if_not_exists(id=db_name)


def get_topics_container():
    db = get_database()
    return db.create_container_if_not_exists(
        id="topics",
        partition_key=PartitionKey(path="/category"),
    )


def get_feedback_container():
    db = get_database()
    return db.create_container_if_not_exists(
        id="feedback",
        partition_key=PartitionKey(path="/topic_id"),
    )


def seed_topics():
    container = get_topics_container()
    existing = list(container.query_items(
        query="SELECT VALUE COUNT(1) FROM c",
        enable_cross_partition_query=True,
    ))
    if existing and existing[0] > 0:
        return

    for topic in SAMPLE_TOPICS:
        container.upsert_item(topic)


def list_topics(active_only=True):
    container = get_topics_container()
    if active_only:
        query = "SELECT * FROM c WHERE c.active = true"
    else:
        query = "SELECT * FROM c"
    return list(container.query_items(
        query=query,
        enable_cross_partition_query=True,
    ))


def get_topic(topic_id):
    container = get_topics_container()
    try:
        items = list(container.query_items(
            query="SELECT * FROM c WHERE c.id = @id",
            parameters=[{"name": "@id", "value": topic_id}],
            enable_cross_partition_query=True,
        ))
        return items[0] if items else None
    except exceptions.CosmosResourceNotFoundError:
        return None


def create_feedback(data: dict):
    container = get_feedback_container()
    doc = {
        "id": str(uuid.uuid4()),
        "topic_id": data["topic_id"],
        "content": data["content"],
        "submitter_name": data.get("submitter_name"),
        "submitter_email": data.get("submitter_email"),
        "source": data.get("source", "online"),
        "session_name": data.get("session_name"),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    container.create_item(doc)
    return doc


def get_feedback(feedback_id, topic_id):
    container = get_feedback_container()
    try:
        return container.read_item(item=feedback_id, partition_key=topic_id)
    except exceptions.CosmosResourceNotFoundError:
        return None


def list_feedback(topic_id=None, source=None, search=None, page=1, page_size=20):
    container = get_feedback_container()
    conditions = []
    parameters = []

    if topic_id:
        conditions.append("c.topic_id = @topic_id")
        parameters.append({"name": "@topic_id", "value": topic_id})
    if source:
        conditions.append("c.source = @source")
        parameters.append({"name": "@source", "value": source})
    if search:
        conditions.append("CONTAINS(c.content, @search, true)")
        parameters.append({"name": "@search", "value": search})

    where_clause = (" WHERE " + " AND ".join(conditions)) if conditions else ""
    enable_cross = topic_id is None

    count_query = f"SELECT VALUE COUNT(1) FROM c{where_clause}"
    total_result = list(container.query_items(
        query=count_query,
        parameters=parameters,
        enable_cross_partition_query=enable_cross,
    ))
    total = total_result[0] if total_result else 0

    offset = (page - 1) * page_size
    items_query = (
        f"SELECT * FROM c{where_clause} "
        f"ORDER BY c.created_at DESC "
        f"OFFSET @offset LIMIT @limit"
    )
    page_params = parameters + [
        {"name": "@offset", "value": offset},
        {"name": "@limit", "value": page_size},
    ]
    items = list(container.query_items(
        query=items_query,
        parameters=page_params,
        enable_cross_partition_query=enable_cross,
    ))

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def get_feedback_stats():
    container = get_feedback_container()

    total_result = list(container.query_items(
        query="SELECT VALUE COUNT(1) FROM c",
        enable_cross_partition_query=True,
    ))
    total = total_result[0] if total_result else 0

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    today_result = list(container.query_items(
        query="SELECT VALUE COUNT(1) FROM c WHERE STARTSWITH(c.created_at, @today)",
        parameters=[{"name": "@today", "value": today}],
        enable_cross_partition_query=True,
    ))
    today_count = today_result[0] if today_result else 0

    by_source_rows = list(container.query_items(
        query="SELECT c.source, COUNT(1) AS count FROM c GROUP BY c.source",
        enable_cross_partition_query=True,
    ))
    by_source = {row["source"]: row["count"] for row in by_source_rows}

    by_topic_rows = list(container.query_items(
        query="SELECT c.topic_id, COUNT(1) AS count FROM c GROUP BY c.topic_id",
        enable_cross_partition_query=True,
    ))
    by_topic = {row["topic_id"]: row["count"] for row in by_topic_rows}

    return {
        "total": total,
        "today": today_count,
        "by_source": by_source,
        "by_topic": by_topic,
    }


def export_feedback(topic_id=None, source=None, search=None):
    container = get_feedback_container()
    conditions = []
    parameters = []

    if topic_id:
        conditions.append("c.topic_id = @topic_id")
        parameters.append({"name": "@topic_id", "value": topic_id})
    if source:
        conditions.append("c.source = @source")
        parameters.append({"name": "@source", "value": source})
    if search:
        conditions.append("CONTAINS(c.content, @search, true)")
        parameters.append({"name": "@search", "value": search})

    where_clause = (" WHERE " + " AND ".join(conditions)) if conditions else ""
    enable_cross = topic_id is None

    query = f"SELECT * FROM c{where_clause} ORDER BY c.created_at DESC"
    return list(container.query_items(
        query=query,
        parameters=parameters,
        enable_cross_partition_query=enable_cross,
    ))
