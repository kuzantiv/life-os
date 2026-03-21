import logging
from pathlib import Path

import aiohttp

logger = logging.getLogger(__name__)


async def download_voice_file(bot_token: str, file_id: str, chat_id: int) -> str | None:
    """
    Download voice file from Telegram API.
    Returns: file_path or None
    """
    url = f"https://api.telegram.org/bot{bot_token}/getFile?file_id={file_id}"

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status != 200:
                    return None

                data = await response.json()
                if not data.get("ok"):
                    return None

                file_path_server = data["result"]["file_path"]
                file_url = (
                    f"https://api.telegram.org/file/bot{bot_token}/{file_path_server}"
                )

                temp_dir = Path(__file__).resolve().parent.parent / "temp"
                temp_dir.mkdir(exist_ok=True)
                file_full_path = temp_dir / f"voice_{chat_id}_{file_id}.ogg"

                async with session.get(file_url) as audio_response:
                    if audio_response.status != 200:
                        return None

                    with open(file_full_path, "wb") as f:
                        async for chunk in audio_response.content.iter_chunked(8192):
                            f.write(chunk)

                return str(file_full_path)

    except Exception as e:
        logger.error(f"Download voice error: {e}")
        return None


def cleanup_temp_file(file_path: str):
    try:
        Path(file_path).unlink(missing_ok=True)
    except Exception:
        pass
