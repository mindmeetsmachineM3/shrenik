"""Instagram posting (Instagram API with Instagram Login) + Cloudinary hosting for the video.
Secrets: IG_USER_ID, IG_ACCESS_TOKEN (IGAA...), CLOUDINARY_CLOUD_NAME, CLOUDINARY_UPLOAD_PRESET (unsigned).
reel(path, caption) -> media id ; comment(media_id, text) ; diagnose()"""
import os
import sys
import time

import requests

GRAPH = "https://graph.instagram.com/v21.0"


class TokenError(Exception):
    pass


def _env(n):
    v = os.getenv(n)
    if not v:
        raise RuntimeError(f"secret {n} is missing")
    return v


def _check(r, what):
    if r.ok:
        return r.json()
    try:
        e = r.json().get("error", {})
    except Exception:
        e = {}
    if e.get("code") in (190, 102) or "access token" in str(e.get("message", "")).lower():
        raise TokenError(f"{what}: {e.get('message', r.text[:200])} (regenerate IG_ACCESS_TOKEN)")
    raise RuntimeError(f"{what} failed: {r.status_code} {str(e.get('message', r.text))[:300]}")


def upload_video(path):
    cloud, preset = _env("CLOUDINARY_CLOUD_NAME"), _env("CLOUDINARY_UPLOAD_PRESET")
    with open(path, "rb") as f:
        r = requests.post(f"https://api.cloudinary.com/v1_1/{cloud}/video/upload", data={"upload_preset": preset}, files={"file": f}, timeout=600)
    if not r.ok:
        raise RuntimeError(f"Cloudinary upload failed: {r.status_code} {r.text[:200]}")
    return r.json()["secure_url"]


def reel(path, caption):
    uid, tok = _env("IG_USER_ID"), _env("IG_ACCESS_TOKEN")
    url = upload_video(path)
    c = _check(requests.post(f"{GRAPH}/{uid}/media", data={"media_type": "REELS", "video_url": url, "caption": caption[:2150], "share_to_feed": "true", "access_token": tok}, timeout=120), "create container")
    cid = c["id"]
    for _ in range(60):                                   # wait until Instagram has processed the video (max ~5 min)
        time.sleep(5)
        s = _check(requests.get(f"{GRAPH}/{cid}", params={"fields": "status_code,status", "access_token": tok}, timeout=60), "container status")
        code = s.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the video: {s}")
    else:
        raise RuntimeError("Instagram processing timed out")
    p = _check(requests.post(f"{GRAPH}/{uid}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=120), "publish")
    return p["id"]


def comment(media_id, text):
    """first comment; never raises (needs the instagram_business_manage_comments permission)"""
    try:
        r = requests.post(f"{GRAPH}/{media_id}/comments", data={"message": text[:2000], "access_token": _env("IG_ACCESS_TOKEN")}, timeout=60)
        if r.ok:
            return True
        print("first comment skipped:", r.status_code, r.text[:160], file=sys.stderr)
    except Exception as ex:
        print("first comment skipped:", str(ex)[:120], file=sys.stderr)
    return False


def diagnose():
    uid, tok = _env("IG_USER_ID"), _env("IG_ACCESS_TOKEN")
    me = _check(requests.get(f"{GRAPH}/{uid}", params={"fields": "username,account_type", "access_token": tok}, timeout=60), "account")
    print("Account:", me)
    try:
        q = _check(requests.get(f"{GRAPH}/{uid}/content_publishing_limit", params={"fields": "quota_usage,config", "access_token": tok}, timeout=60), "quota")
        print("Publishing quota:", q)
    except TokenError:
        raise
    except Exception as ex:
        print("quota check:", ex)
    cm = requests.get(f"{GRAPH}/{uid}/media", params={"fields": "id", "limit": 1, "access_token": tok}, timeout=60)
    print("Media read:", cm.status_code)
    cloud = os.getenv("CLOUDINARY_CLOUD_NAME")
    print("Cloudinary:", "configured" if cloud and os.getenv("CLOUDINARY_UPLOAD_PRESET") else "MISSING cloud name or preset")
    print("Gemini key:", "present" if os.getenv("GEMINI_API_KEY") else "MISSING")
