# Réception des photos : POST /upload?kind=arming|detection|test|manual, corps = JPEG brut envoyé par la carte (http_upload()).
# Photo contrôlée, coupée après FF D9, enregistrée dans images puis rattachée à son événement (DECISIONS.md, « Serveur (P5.2) »).
# kind=manual (photo à la demande, P7.6) : gardée en mémoire seulement (photo.py), jamais en base.
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse
from starlette.concurrency import run_in_threadpool
from db.database import db_attach_image, db_insert_image
from mail import mail_intrusion_flush
from photo import photo_store

MAX_BYTES = 1024 * 1024
KINDS = ("arming", "detection", "test", "manual")
# Événement auquel chaque type de photo est rattaché ; kind=test (self-test de la carte) n'est pas enregistré.
EVENT_TYPES = {"arming": "surveillance_on", "detection": "presence_detected"}
ATTACH_WINDOW = timedelta(minutes=5)
JPEG_START = b"\xff\xd8"
JPEG_END = b"\xff\xd9"

router = APIRouter()


# Contrôles faits avant la lecture du corps : (code HTTP, texte) en cas de refus, None sinon.
def upload_check(content_length, kind):
    if content_length is None:
        return 411, "Content-Length obligatoire"
    try:
        length = int(content_length)
    except ValueError:
        length = 0
    if length <= 0:
        return 400, "Content-Length invalide"
    if length > MAX_BYTES:
        return 413, f"taille maximale : {MAX_BYTES} octets"
    if kind not in KINDS:
        return 400, "kind attendu : arming, detection, test ou manual"
    return None


# FF D8 au début et FF D9 présent ; coupe juste après le premier FF D9 (remplissage de la FIFO). None si invalide.
def upload_trim_jpeg(body):
    end = body.find(JPEG_END)
    if not body.startswith(JPEG_START) or end == -1:
        return None
    return body[:end + 2]


# Enregistrement, puis rattachement à l'événement le plus récent sans image des 5 dernières minutes ;
# photo de détection rattachée : courriel d'intrusion en attente envoyé (P7.5).
def upload_store(db, kind, jpeg):
    now = datetime.now(timezone.utc)
    image_id = db_insert_image(db, {"received_at": now, "kind": kind, "jpeg": jpeg, "size": len(jpeg)})
    if db_attach_image(db, EVENT_TYPES[kind], now - ATTACH_WINDOW, image_id) is None:
        print(f"[upload] photo {kind} enregistree sans evenement : aucun {EVENT_TYPES[kind]} sans image depuis 5 min")
    elif kind == "detection":
        mail_intrusion_flush(jpeg)


# Appels à MongoDB dans un fil à part : une base lente ne bloque pas le reste du serveur HTTP.
@router.post("/upload")
async def upload(request: Request):
    kind = request.query_params.get("kind")
    refusal = upload_check(request.headers.get("content-length"), kind)
    if refusal is not None:
        return PlainTextResponse(refusal[1], status_code=refusal[0])
    jpeg = upload_trim_jpeg(await request.body())
    if jpeg is None:
        return PlainTextResponse("JPEG invalide : FF D8 au debut et FF D9 attendus", status_code=400)
    if kind == "manual":
        if not photo_store(jpeg):
            print("[upload] photo manual refusee : aucune demande en cours depuis 20 s")
            return PlainTextResponse("photo manual non demandee", status_code=400)
    elif kind != "test":
        await run_in_threadpool(upload_store, request.app.state.db, kind, jpeg)
    return PlainTextResponse(f"{len(jpeg)} octets recus")
