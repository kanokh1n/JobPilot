"""Does a remote job let someone from Armenia apply? Feeds of remote boards write where they hire:
WWR has <region> ("Anywhere in the World") and <country> ("🇧🇷 Brazil, 🇨🇦 Canada"), GolangProjects starts
the description with a place ("San Francisco, United States", "Remote"). Jobs that do not fit are kept and
marked, never dropped: the list of countries is often wider than what a feed shows."""
from __future__ import annotations

import re

MARK = "⚠ не для Армении"

# Any of these in the place means Armenia is in.
_OPEN = ("anywhere", "worldwide", "world", "global", "armenia", "армения", "emea", "europe", "cis", "снг",
         "eastern europe", "caucasus")
# Places that clearly are not Armenia: used when the place is guessed from the start of a description,
# where an unknown phrase must not be taken for a country.
_CLOSED = ("united states", "usa", "us only", "u.s.", "canada", "north america", "south america", "latin america",
           "americas", "latam", "united kingdom", "uk only", "brazil", "argentina", "mexico", "chile", "india",
           "australia", "new zealand", "israel", "japan", "singapore", "philippines", "san francisco",
           "new york", "london", "toronto")
_FLAG = re.compile(r"[\U0001F1E6-\U0001F1FF]{2}\s*")
_PLACE_ONLY = re.compile(r"^(?:remote|remote only|fully remote|удал[её]нно|удал[её]нка)$", re.I)


def clean_place(text: str) -> str:
    """'🇧🇷 Brazil, 🇨🇦 Canada' -> 'Brazil, Canada'."""
    text = _FLAG.sub("", text or "")
    return re.sub(r"\s+", " ", text).strip(" ,;")


def fits_armenia(place: str) -> bool | None:
    """True: open to Armenia, False: only other countries, None: nothing to tell by."""
    low = clean_place(place).lower()
    if not low or _PLACE_ONLY.match(low):
        return None
    if any(re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", low) for word in _OPEN):
        return True
    return False


def place_from_text(text: str) -> str:
    """GolangProjects puts the place first in the description: take the first line or the part before the
    first separator, when it is short."""
    first = (text or "").strip().split("\n", 1)[0]
    first = re.split(r"\s+[-–—|]\s+|\.\s|:\s(?=[A-Z][a-z]+\s[a-z])", first, maxsplit=1)[0]
    first = re.sub(r"^(?:location|place|место)\s*:\s*", "", first.strip(), flags=re.I).strip(" .")
    return first if 0 < len(first) <= 80 else ""


def guessed_fits(place: str) -> bool | None:
    """Like fits_armenia, for a place guessed from free text: False only for a clearly foreign place."""
    verdict = fits_armenia(place)
    if verdict is False:
        low = clean_place(place).lower()
        if not any(re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", low) for w in _CLOSED):
            return None
    return verdict


def region_note(place: str) -> str:
    return MARK if fits_armenia(place) is False else ""


def mark(location: str, *places: str) -> str:
    """Location to store: the place, plus the mark when the job is only for other countries. `places` are
    looked at in order, the first one that tells something decides (WWR: country first, then region)."""
    location = clean_place(location)
    for place in places or (location,):
        verdict = fits_armenia(place)
        if verdict is None:
            continue
        if verdict is False and MARK not in location:
            return f"{location} · {MARK}" if location else MARK
        break
    return location
