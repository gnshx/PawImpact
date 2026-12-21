"""Private short-lived staging for fictional UTF-8 estimates."""

from uuid import UUID

from fastapi import APIRouter, Request, Response

from .main import DB, Actor, check, require

router = APIRouter(prefix="/v1/assets")


def read(conn, room, asset_id):
    row = conn.execute(
        "select content from evidence_objects where id=%s and room=%s and expires>now()",
        (asset_id, room),
    ).fetchone()
    check(row, "Estimate unavailable", 404)
    return row["content"]


@router.post("/uploads")
async def upload(request: Request, conn: DB, user: Actor):
    require(user, "shelter")
    check(
        request.headers.get("content-type", "").split(";")[0] == "text/plain",
        "Use plain text",
        415,
    )
    data = bytearray()
    async for chunk in request.stream():
        check(len(data) + len(chunk) <= 2000, "Estimate too large", 413)
        data.extend(chunk)
    try:
        body = data.decode("utf-8").strip()
    except UnicodeDecodeError:
        check(False, "Use UTF-8", 422)
    check(
        5 <= len(body) <= 500
        and all(c.isprintable() or c in "\n\r\t" for c in body)
        and "<" not in body,
        "Plain text only",
        422,
    )
    conn.execute("delete from evidence_objects where expires<=now()")
    return conn.execute(
        "insert into evidence_objects(room,content) values(%s,%s) returning id,expires",
        (user["room"], body),
    ).fetchone()


@router.get("/{asset_id}")
def download(asset_id: UUID, conn: DB, user: Actor):
    require(user, "shelter")
    return Response(
        read(conn, user["room"], asset_id),
        media_type="text/plain",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )
