from io import BytesIO
from typing import Annotated
from urllib.parse import unquote

from fastapi import Body, Header, HTTPException
from PIL import Image, ImageOps, ImageStat

"""Private short-lived staging for fictional UTF-8 estimates."""

from uuid import UUID

from fastapi import APIRouter, Request, Response

from .focus import likely_blur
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


def normalize_picture(content, media):
    try:
        with Image.open(BytesIO(content), formats=["JPEG", "PNG"]) as im:
            check(Image.MIME[im.format] == media, "Mismatched image type", 415)
            check(
                im.width * im.height <= 8_000_000 and getattr(im, "n_frames", 1) == 1,
                "Use a still image up to 8 megapixels",
                422,
            )
            clean = ImageOps.exif_transpose(im).convert("RGB")
            clean.thumbnail((1200, 900))
            out = BytesIO()
            clean.save(out, format="JPEG", quality=86)
            return out.getvalue()
    except (OSError, Image.DecompressionBombError, ValueError, SyntaxError) as exc:
        raise HTTPException(422, "Invalid or unsupported photo") from exc


def photo_feedback(data):
    hints = []
    with Image.open(BytesIO(data)) as photo:
        if min(photo.size) < 320:
            hints.append("Try a larger original for a clearer preview.")
        gray = photo.convert("L")
        gray.thumbnail((256, 256))
        stats = ImageStat.Stat(gray)
        if likely_blur(gray):
            hints.append("Possible blur. Check focus at full size or choose a sharper photo.")
        if stats.mean[0] < 45:
            hints.append("The image is dark. Check visibility in softer daylight.")
        elif stats.mean[0] > 220:
            hints.append("The image is bright. Check for lost detail in highlights.")
        if stats.stddev[0] < 18:
            hints.append("Low contrast. Check that the subject stands out.")
    return hints


@router.put("/photos/{cid}")
def photo(
    cid: UUID,
    conn: DB,
    user: Actor,
    alt: Annotated[str, Header(alias="X-Alt-Text")],
    content_type: Annotated[str, Header()],
    body: Annotated[bytes, Body(media_type="image/jpeg")],
    version: int,
    consent: bool = False,
):
    require(user, "shelter")
    check(consent, "Confirm the right to share this image", 422)
    alt = unquote(alt).strip()
    check(3 <= len(alt) <= 160 and alt.isprintable(), "Describe the picture", 422)
    check(content_type in ("image/jpeg", "image/png"), "Use a JPEG or PNG", 415)
    data = normalize_picture(body, content_type)
    row = conn.execute(
        "update campaigns set version=version+1 where id=%s and room=%s and version=%s and status='draft' returning version",
        (cid, user["room"], version),
    ).fetchone()
    check(row, "Draft unavailable or stale")
    conn.execute(
        """insert into pictures(campaign,alt,data) values(%s,%s,%s)
    on conflict(campaign) do update set alt=excluded.alt,data=excluded.data,consented_at=now()""",
        (cid, alt, data),
    )
    return {**row, "suggestions": photo_feedback(data)}


@router.get("/photos/{cid}")
def picture(cid: UUID, conn: DB, user: Actor):
    check(user["scope"] in (None, cid), "Unavailable", 404)
    row = conn.execute(
        """select data from pictures p join campaigns c on p.campaign=c.id
    where c.id=%s and c.room=%s and (c.status='published' or %s='shelter' or (%s='reviewer' and c.status='submitted'))""",
        (cid, user["room"], user["role"], user["role"]),
    ).fetchone()
    check(row, "Unavailable", 404)
    return Response(
        bytes(row["data"]),
        media_type="image/jpeg",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
