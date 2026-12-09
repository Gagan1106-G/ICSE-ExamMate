import httpx

from app.database.connection import settings


async def search_youtube_lessons(query: str, subject: str | None = None) -> list[dict]:
    """Return real YouTube videos from the official YouTube Data API."""
    if not settings.YOUTUBE_API_KEY:
        raise RuntimeError("YOUTUBE_NOT_CONFIGURED")

    search_query = " ".join(part for part in ["ICSE Class 10", subject or "", query] if part).strip()
    params = {
        "part": "snippet",
        "q": search_query[:240],
        "type": "video",
        "maxResults": 5,
        "order": "relevance",
        "relevanceLanguage": "en",
        "regionCode": "IN",
        "safeSearch": "strict",
        "videoEmbeddable": "true",
    }
    async with httpx.AsyncClient(timeout=12.0) as client:
        response = await client.get(
            "https://youtube.googleapis.com/youtube/v3/search",
            params={**params, "key": settings.YOUTUBE_API_KEY},
        )
        response.raise_for_status()
        payload = response.json()

    videos = []
    for item in payload.get("items", []):
        video_id = (item.get("id") or {}).get("videoId")
        snippet = item.get("snippet") or {}
        if not video_id:
            continue
        thumbnails = snippet.get("thumbnails") or {}
        thumbnail = (thumbnails.get("high") or thumbnails.get("medium") or thumbnails.get("default") or {}).get("url")
        videos.append({
            "video_id": video_id,
            "title": snippet.get("title") or "YouTube lesson",
            "channel_title": snippet.get("channelTitle") or "YouTube creator",
            "description": snippet.get("description") or "",
            "thumbnail_url": thumbnail,
            "published_at": snippet.get("publishedAt"),
            "watch_url": f"https://www.youtube.com/watch?v={video_id}",
            "embed_url": f"https://www.youtube-nocookie.com/embed/{video_id}",
        })
    return videos
