from __future__ import annotations

import html
import re

_LINK = re.compile(r"(?:https?://|mailto:)[^\s<>\"']+")
_TAIL = ".,;:!?)»"


def linkify(text: str, new_tab: bool = True) -> str:
    """Plain text as HTML with its web and mailto links clickable, the rest escaped. Telegram takes no
    target or rel, so new_tab=False leaves them out."""
    attrs = ' target="_blank" rel="noopener"' if new_tab else ""
    out, pos = [], 0
    for match in _LINK.finditer(text):
        url = match.group().rstrip(_TAIL)
        if url.endswith(("://", ":")):
            continue
        out.append(html.escape(text[pos:match.start()], quote=False))
        label = url.removeprefix("mailto:")
        out.append(f'<a href="{html.escape(url)}"{attrs}>{html.escape(label, quote=False)}</a>')
        pos = match.start() + len(url)
    out.append(html.escape(text[pos:], quote=False))
    return "".join(out)
