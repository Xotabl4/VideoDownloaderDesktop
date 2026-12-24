"""Ссылки на каналы VK — распознаём, но целиком не качаем. Порт `VkChannel.kt`."""

from __future__ import annotations

import re

_CHANNEL_URL = re.compile(
    r"//(?:m\.|new\.)?vk(?:video)?\.(?:com|ru)/(?:video/)?@([^/?#]+)",
    re.IGNORECASE,
)


def matches(url: str) -> bool:
    """Ссылка ведёт на канал (а не на отдельное видео или плейлист)."""
    return bool(_CHANNEL_URL.search(url))
