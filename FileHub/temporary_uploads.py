import os
import shutil
import time
import uuid
from pathlib import Path

from django.conf import settings
from django.core import signing
from django.core.files.storage import FileSystemStorage
from django.http import Http404
from django.urls import reverse


SESSION_COOKIE_NAME = "demo_upload_session"
SESSION_COOKIE_SALT = "FileHub.temporary_upload_session"
SESSION_AGE = settings.TEMP_UPLOAD_SESSION_AGE


def _upload_root():
    return Path(settings.MEDIA_ROOT) / "temporary_uploads"


def _cleanup_expired_sessions(root, current_session_id):
    now = time.time()
    for session_dir in root.iterdir():
        if not session_dir.is_dir() or session_dir.name == current_session_id:
            continue
        try:
            if uuid.UUID(hex=session_dir.name).hex != session_dir.name:
                continue
        except ValueError:
            continue

        try:
            expired = now - session_dir.stat().st_mtime >= SESSION_AGE
        except FileNotFoundError:
            continue

        if expired:
            shutil.rmtree(session_dir)


def get_upload_session(request):
    root = _upload_root()
    root.mkdir(parents=True, exist_ok=True)

    try:
        session_id = signing.loads(
            request.COOKIES.get(SESSION_COOKIE_NAME, ""),
            salt=SESSION_COOKIE_SALT,
            max_age=SESSION_AGE,
        )
        if uuid.UUID(hex=session_id).hex != session_id:
            raise ValueError
    except (signing.BadSignature, TypeError, ValueError):
        session_id = uuid.uuid4().hex

    _cleanup_expired_sessions(root, session_id)

    session_dir = root / session_id
    session_dir.mkdir(exist_ok=True)
    os.utime(session_dir, None)
    return session_id, session_dir


def set_upload_session_cookie(response, request, session_id):
    response.set_cookie(
        SESSION_COOKIE_NAME,
        signing.dumps(session_id, salt=SESSION_COOKIE_SALT),
        max_age=SESSION_AGE,
        httponly=True,
        secure=request.is_secure(),
        samesite="Lax",
    )
    return response


def save_temporary_upload(session_dir, uploaded_file):
    original_name = uploaded_file.name.replace("\\", "/").rsplit("/", 1)[-1]
    original_name = original_name[:200] or "uploaded-file"
    upload_id = uuid.uuid4().hex
    storage = FileSystemStorage(location=session_dir)
    stored_name = storage.save(
        f"{upload_id}_{original_name}",
        uploaded_file,
    )
    return {
        "id": stored_name[:32],
        "name": stored_name[33:],
        "size": uploaded_file.size,
        "url": reverse("temporary_file", args=[stored_name[:32]]),
        "delete_url": reverse("delete_temporary_file", args=[stored_name[:32]]),
    }


def list_temporary_uploads(session_dir):
    uploads = []
    for path in session_dir.iterdir():
        if not path.is_file() or len(path.name) < 34 or path.name[32] != "_":
            continue

        upload_id = path.name[:32]
        try:
            if uuid.UUID(hex=upload_id).hex != upload_id:
                continue
        except ValueError:
            continue

        uploads.append({
            "id": upload_id,
            "name": path.name[33:],
            "size": path.stat().st_size,
            "url": reverse("temporary_file", args=[upload_id]),
            "delete_url": reverse("delete_temporary_file", args=[upload_id]),
        })

    return sorted(uploads, key=lambda upload: upload["name"].lower())


def get_temporary_upload_path(session_dir, upload_id):
    try:
        if uuid.UUID(hex=upload_id).hex != upload_id:
            raise ValueError
    except ValueError as error:
        raise Http404 from error

    matches = list(session_dir.glob(f"{upload_id}_*"))
    if len(matches) != 1 or not matches[0].is_file():
        raise Http404
    return matches[0]
