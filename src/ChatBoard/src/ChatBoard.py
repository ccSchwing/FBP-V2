"""
chat_lambda.py — single Lambda behind API Gateway (proxy integration)
serving the threaded discussion board.

Routes handled:
    GET  /topics                      -> list active topics (recent activity first)
    POST /topics                      -> create a topic (+ optional opening message)
    GET  /topics/{id}/messages        -> thread history / incremental poll (?after=<ms>)
    POST /topics/{id}/messages        -> post a reply

DynamoDB single-table design (table: name from env CHAT_TABLE):

    Topic item:      PK = TOPIC#<topicId>   SK = METADATA
                     attributes: topicId, title, author, createdBy,
                                 createdAt, lastActivityAt, messageCount
    Message item:    PK = TOPIC#<topicId>   SK = TS#<ts>#<msgId>
                     attributes: msgId, topicId, author, authorSub,
                                 text, ts

    GSI "GSI-activity" (for the topic list):
                     GSI0PK (string) partition, lastActivityAt (number) sort,
                     projection ALL.

Required environment variables:
    CHAT_TABLE             DynamoDB table name
Optional environment variables:
    ARCHIVE_DAYS           topics idle longer than this are excluded (default 30)
    TOPIC_CREATION_OPEN    "false" disables new topic creation (default "true")
    ALLOWED_ORIGIN         CORS origin (default https://my-fbp.com)

Auth: configure a Cognito/JWT authorizer on the API; the author is taken
from the verified token claims — the client NEVER supplies the name.
"""

import json
import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import boto3

dynamodb = boto3.resource("dynamodb")

TABLE_NAME = os.environ.get("CHAT_TABLE", "chat-table-dev")
ARCHIVE_DAYS = int(os.environ.get("ARCHIVE_DAYS", "30"))
TOPIC_CREATION_OPEN = os.environ.get("TOPIC_CREATION_OPEN", "true").lower() != "false"

TOPIC_LIMIT_DEFAULT = 50       # max topics per list response
MSG_LIMIT_DEFAULT = 50         # max messages per poll
MAX_TITLE_LEN = 120
MAX_TEXT_LEN = 1000

_table = None


def table():
    global _table
    if _table is None:
        _table = dynamodb.Table(TABLE_NAME)
    return _table


class TopicNotFoundError(Exception):
    """Raised when a topic does not exist (deleted or never created)."""


# --------------------------------------------------------------------------
# Response helpers (API Gateway proxy format)
# --------------------------------------------------------------------------

def _resp(status, body):
    return {
        "statusCode": status,
        "headers": {
            # CORS: set via ALLOWED_ORIGIN env; tighten before production
            "Access-Control-Allow-Origin": os.environ.get(
                "ALLOWED_ORIGIN", "*"
            ),
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
            "Content-Type": "application/json",
        },
        "body": json.dumps(body),
    }


def _error(status, message):
    return _resp(status, {"error": message})


# --------------------------------------------------------------------------
# Identity — derived from the verified JWT, never from the request body
# --------------------------------------------------------------------------

def _caller_claims(event):
    """Return (sub, display_name) from the authorizer claims, or None."""
    claims = (
        event.get("requestContext", {})
        .get("authorizer", {})
        .get("claims", {})
    )
    sub = claims.get("sub")
    if not sub:
        return None
    name = (
        claims.get("preferred_username")
        or claims.get("email")
        or claims.get("phone_number")
        or claims.get("username")
        or "member"
    )
    return sub, name


# --------------------------------------------------------------------------
# Handlers
# --------------------------------------------------------------------------

def _archive_cutoff_ms():
    """Computed per request so long-warm containers stay accurate."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=ARCHIVE_DAYS)
    return int(cutoff.timestamp() * 1000)


def list_topics(event):
    """Active topics ordered by lastActivityAt, excluding archived ones."""
    result = table().query(
        IndexName="GSI-activity",
        KeyConditionExpression="#gsipk = :pk",
        FilterExpression="#la >= :cutoff",
        ExpressionAttributeNames={
            "#gsipk": "GSI0PK",
            "#la": "lastActivityAt",
        },
        ExpressionAttributeValues={
            ":pk": "__TOPICS__",
            ":cutoff": _archive_cutoff_ms(),
        },
        ScanIndexForward=False,          # descending: most recent activity first
        Limit=int((event.get("queryStringParameters") or {}).get("limit")
                  or TOPIC_LIMIT_DEFAULT),
    )
    topics = []
    for item in result.get("Items", []):
        if item["createdAt"] and type(item["createdAt"]) is int:
            createdAt = int(item["createdAt"])
        if item["lastActivityAt"] and type(item["lastActivityAt"]) is int:
            lastActivityAt = int(item["lastActivityAt"])
        if item["messageCount"] and type(item["messageCount"]) is int:
            messageCount = int(item["messageCount"])
        topics.append({
            "id": item["topicId"],
            "title": item["title"],
            "author": item["author"],
            "createdAt": createdAt,
            "lastActivityAt": lastActivityAt,
            "messageCount": messageCount if 'messageCount' in locals() else 0,
        })
    return _resp(200, {"topics": topics})


def create_topic(event, claims):
    if not TOPIC_CREATION_OPEN:
        return _error(403, "New topic creation is currently disabled.")

    body = _parse_body(event)
    if body is None:
        return _error(400, "Invalid JSON body.")

    title = (body.get("title") or "").strip()
    text = (body.get("text") or "").strip()
    if not title:
        return _error(400, "Topic title is required.")
    if len(title) > MAX_TITLE_LEN:
        return _error(400, f"Title must be at most {MAX_TITLE_LEN} characters.")
    if len(text) > MAX_TEXT_LEN:
        return _error(400, f"Text must be at most {MAX_TEXT_LEN} characters.")

    sub, name = claims
    now_ms = int(time.time() * 1000)
    topic_id = uuid.uuid4().hex[:12]

    topic_item = {
        "PK": f"TOPIC#{topic_id}",
        "SK": "METADATA",
        "GSI0PK": "__TOPICS__",
        "topicId": topic_id,
        "title": title,
        "author": name,
        "createdBy": sub,
        "createdAt": now_ms,
        "lastActivityAt": now_ms,
        "messageCount": 0,
    }
    table().put_item(Item=topic_item)

    # Optional opening message. The opening post does not count as a
    # "reply", so it does not bump messageCount.
    if text:
        _write_message(topic_id, sub, name, text, bump_count=False)

    topic_out = {
        "id": topic_id,
        "title": title,
        "author": name,
        "createdAt": now_ms,
        "lastActivityAt": now_ms,
        "messageCount": 0,
    }
    return _resp(201, topic_out)


def get_messages(event, topic_id):
    """History or incremental poll: ?after=<epoch-ms>&limit=<n>."""
    qsp = event.get("queryStringParameters") or {}
    after = int(qsp.get("after", "0"))
    limit = min(int(qsp.get("limit", str(MSG_LIMIT_DEFAULT))), 200)

    result = table().query(
        KeyConditionExpression="#pk = :pk AND begins_with(#sk, :prefix)",
        FilterExpression="#ts > :after",
        ExpressionAttributeNames={
            "#pk": "PK",
            "#sk": "SK",
            "#ts": "ts",
        },
        ExpressionAttributeValues={
            ":pk": f"TOPIC#{topic_id}",
            ":prefix": "TS#",
            ":after": after,
        },
        ScanIndexForward=True,           # ascending: oldest first
        Limit=limit,
    )
    messages = [
        {
            "id": item["msgId"],
            "author": item["author"],
            "text": item["text"],
            "ts": int(item["ts"]) if "ts" in item and type(item["ts"]) is int else 0,
        }
        for item in result.get("Items", [])

    ]
    return _resp(200, {"messages": messages})


def post_message(event, topic_id, claims):
    body = _parse_body(event)
    if body is None:
        return _error(400, "Invalid JSON body.")
    text = (body.get("text") or "").strip()
    if not text:
        return _error(400, "Message text is required.")
    if len(text) > MAX_TEXT_LEN:
        return _error(400, f"Text must be at most {MAX_TEXT_LEN} characters.")

    sub, name = claims
    try:
        saved = _write_message(topic_id, sub, name, text)
    except TopicNotFoundError:
        return _error(404, "Topic not found (possibly archived or deleted).")
    return _resp(201, saved)


# --------------------------------------------------------------------------
# Shared internals
# --------------------------------------------------------------------------

def _write_message(topic_id, sub, name, text, bump_count=True):
    """
    Bump the topic's activity (and counter) first — conditional on the
    topic existing — then write the message item.

    Ordering rationale: if the topic is gone, the conditional update
    fails BEFORE we write an orphaned message. (An upgrade path to
    TransactWriteItems for full atomicity is noted in the docs.)
    """
    now_ms = int(time.time() * 1000)
    msg_id = uuid.uuid4().hex[:10]

    if bump_count:
        update_expr = "SET lastActivityAt = :now ADD messageCount :one"
        attr_values = {":now": now_ms, ":one": 1}
    else:
        update_expr = "SET lastActivityAt = :now"
        attr_values = {":now": now_ms}

    try:
        table().update_item(
            Key={"PK": f"TOPIC#{topic_id}", "SK": "METADATA"},
            UpdateExpression=update_expr,
            ConditionExpression="attribute_exists(PK)",
            ExpressionAttributeValues=attr_values,
        )
    except table().meta.client.exceptions.ConditionalCheckFailedException:
        raise TopicNotFoundError()

    table().put_item(
        Item={
            "PK": f"TOPIC#{topic_id}",
            "SK": f"TS#{now_ms:013d}#{msg_id}",   # zero-padded for correct sort
            "msgId": msg_id,
            "topicId": topic_id,
            "author": name,
            "authorSub": sub,
            "text": text,
            "ts": now_ms,
        }
    )

    return {
        "id": msg_id,
        "author": name,
        "text": text,
        "ts": now_ms,
    }


def _parse_body(event):
    try:
        body = json.loads(event.get("body") or "{}")
        return body if isinstance(body, dict) else None
    except (ValueError, TypeError):
        return None


# --------------------------------------------------------------------------
# Router (API Gateway proxy integration)
# --------------------------------------------------------------------------

def handler(event, context):
    # Support both payload format v1 (httpMethod/path) and v2 (requestContext.http)
    http_ctx = event.get("requestContext", {}).get("http", {})
    method = event.get("httpMethod") or http_ctx.get("method", "")
    path = event.get("path") or event.get("rawPath", "")

    # Pre-flight (API Gateway usually answers OPTIONS itself, but be safe)
    if method == "OPTIONS":
        return _resp(200, {})

    claims = _caller_claims(event)
    if claims is None:
        return _error(401, "Authentication required.")

    # /topics
    if path.rstrip("/") == "/topics":
        if method == "GET":
            return list_topics(event)
        if method == "POST":
            return create_topic(event, claims)
        return _error(405, "Method not allowed.")

    # /topics/{id}/messages
    parts = path.strip("/").split("/")
    if len(parts) == 3 and parts[0] == "topics" and parts[2] == "messages":
        topic_id = parts[1]
        if method == "GET":
            return get_messages(event, topic_id)
        if method == "POST":
            return post_message(event, topic_id, claims)
        return _error(405, "Method not allowed.")

    return _error(404, "Not found.")
