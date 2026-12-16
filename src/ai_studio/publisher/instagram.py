"""Instagram Reels publishing and insights via the official Instagram Graph API.

Requirements (see docs/INSTAGRAM_SETUP.md):
  * Instagram Business or Creator account connected to a Facebook Page
  * A Meta app with instagram_content_publish (and instagram_manage_insights) permissions
  * The finished video hosted at a public HTTPS URL (Meta downloads it from there)

Limitations: the API cannot attach songs from Instagram's music library. Either mix a
royalty-free track into the file with `ai-studio edit --audio`, or publish manually in
the app when you want a trending sound.
"""
from __future__ import annotations

import os
import time

import requests

GRAPH = "https://graph.facebook.com"


class PublishError(RuntimeError):
    pass


class InstagramClient:
    def __init__(self, user_id: str | None = None, token: str | None = None, version: str = "v21.0"):
        self.user_id = user_id or os.getenv("IG_USER_ID")
        self.token = token or os.getenv("IG_ACCESS_TOKEN")
        self.base = f"{GRAPH}/{version}"
        if not self.user_id or not self.token:
            raise PublishError("Set IG_USER_ID and IG_ACCESS_TOKEN in .env")

    def _req(self, method: str, path: str, **params) -> dict:
        params["access_token"] = self.token
        # Token goes in the POST body / query as Meta requires; never log the params.
        r = requests.request(method, f"{self.base}/{path}",
                             data=params if method == "POST" else None,
                             params=params if method == "GET" else None, timeout=60)
        data = r.json()
        if r.status_code >= 400 or "error" in data:
            msg = data.get("error", {}).get("message", r.text)
            raise PublishError(f"Graph API error: {msg}")
        return data

    def publish_reel(self, video_url: str, caption: str, share_to_feed: bool = True,
                     poll_seconds: int = 10, max_wait: int = 600) -> str:
        if not video_url.startswith("https://"):
            raise PublishError("video_url must be a public https:// URL")
        container = self._req("POST", f"{self.user_id}/media", media_type="REELS",
                              video_url=video_url, caption=caption,
                              share_to_feed=str(share_to_feed).lower())["id"]
        waited = 0
        while waited < max_wait:
            status = self._req("GET", container, fields="status_code").get("status_code")
            if status == "FINISHED":
                break
            if status == "ERROR":
                raise PublishError("Instagram failed to process the video (check codec/length).")
            time.sleep(poll_seconds)
            waited += poll_seconds
        else:
            raise PublishError("Timed out waiting for Instagram to process the video.")
        return self._req("POST", f"{self.user_id}/media_publish", creation_id=container)["id"]

    def insights(self, media_id: str, metrics: list[str]) -> dict[str, float]:
        data = self._req("GET", f"{media_id}/insights", metric=",".join(metrics))
        out = {}
        for entry in data.get("data", []):
            values = entry.get("values") or [{}]
            out[entry["name"]] = values[0].get("value", 0)
        return out
