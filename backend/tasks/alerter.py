"""
Telegram alert sender.

Sends alert notifications to a configured Telegram chat via the Bot API.
Fails silently with a warning if credentials are not configured.
"""

import logging

import httpx

from config import settings

logger = logging.getLogger(__name__)


async def send_telegram(message: str) -> bool:
    """Send a text message to the configured Telegram chat.

    Args:
        message: The alert text to send.

    Returns:
        True if the message was sent successfully, False otherwise.
    """
    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = settings.TELEGRAM_CHAT_ID

    if not token or not chat_id:
        logger.debug(
            "Telegram not configured (TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID empty) "
            "— skipping notification"
        )
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            logger.info("Telegram notification sent successfully")
            return True
    except httpx.TimeoutException:
        logger.warning("Telegram API request timed out")
    except httpx.HTTPStatusError as exc:
        logger.warning(
            "Telegram API returned %d: %s",
            exc.response.status_code,
            exc.response.text[:200],
        )
    except Exception as exc:
        logger.warning("Failed to send Telegram notification: %s", exc)

    return False
