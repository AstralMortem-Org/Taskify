import re

MAX_KEY_LENGTH = 10
FALLBACK_KEY = "TASK"


def key_from_title(title: str) -> str:
    """ "Launch plan" -> "LP", "Roadmap" -> "ROAD". Letters of any alphabet count."""
    words = re.findall(r"[^\W\d_]+", title)
    if len(words) > 1:
        key = "".join(word[0] for word in words)
    else:
        key = words[0][:4] if words else ""
    # Upper-casing may lengthen a string ("ß" -> "SS"), so it comes before the cut.
    key = key.upper()[:MAX_KEY_LENGTH]
    return key if len(key) > 1 else FALLBACK_KEY
