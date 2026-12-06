"""Normalization of city names so CSV and GeoNames spellings can be matched."""

import re

_PREFIXES = {"saint": "st", "mount": "mt", "fort": "ft"}
_NON_ALNUM = re.compile(r"[^a-z0-9]")


def city_key(name: str) -> str:
    """Return a spelling-independent key of a city name.

    Lowercases, unifies ``Saint/St.``, ``Mount/Mt`` and ``Fort/Ft`` prefixes and
    drops spaces and punctuation, so ``Du Bois`` and ``DuBois`` match.

    Args:
        name: City name as written in a source.

    Returns:
        Normalized key.

    """
    words = name.lower().replace(".", " ").split()
    if words and words[0] in _PREFIXES:
        words[0] = _PREFIXES[words[0]]
    return _NON_ALNUM.sub("", "".join(words))
