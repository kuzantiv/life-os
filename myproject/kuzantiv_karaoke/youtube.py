"""Поиск караоке-видео на YouTube без API-ключа через yt-dlp."""

import socket
import urllib.parse

YT_TIMEOUT = 15  # секунд на поиск


def build_search_url(artist, title):
    query = f"{artist} {title} караоке"
    params = urllib.parse.urlencode({"search_query": query})
    return f"https://www.youtube.com/results?{params}"


def search_youtube(artist, title, limit=5):
    """Вернуть список найденных видео: [{'id','title','channel','duration','url'}]."""
    old_timeout = socket.getdefaulttimeout()
    socket.setdefaulttimeout(YT_TIMEOUT)
    try:
        from yt_dlp import YoutubeDL

        query = f"{artist} {title} караоке"
        opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "extract_flat": "in_playlist",
            "playlist_items": f"1-{limit}",
            "youtube_include_dash_manifest": False,
            "socket_timeout": YT_TIMEOUT,
        }
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)
    except Exception:
        return []
    finally:
        socket.setdefaulttimeout(old_timeout)

    results = []
    if not info or not info.get("entries"):
        return results

    for entry in info["entries"]:
        if not entry:
            continue
        video_id = entry.get("id")
        if not video_id:
            continue
        duration = entry.get("duration")
        if duration:
            minutes, seconds = divmod(int(duration), 60)
            duration_str = f"{minutes}:{seconds:02d}"
        else:
            duration_str = ""
        results.append(
            {
                "id": video_id,
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "title": entry.get("title", ""),
                "channel": entry.get("channel", ""),
                "duration": duration_str,
            }
        )
    return results
