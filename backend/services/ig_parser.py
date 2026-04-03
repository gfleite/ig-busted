import json


def extract_usernames(file_source, key: str = None) -> list[str]:
    """
    Parse an Instagram JSON export and return a flat list of usernames.

    Instagram exports come in two shapes:
      - A raw list of relationship objects  (followers_1.json)
      - A dict with a single key containing that list  (following.json)

    Each relationship object looks like:
        {
            "title": "",
            "string_list_data": [
                {"href": "...", "value": "username", "timestamp": 0}
            ]
        }

    Args:
        file_source: An open file-like object or a path string.
        key:         If the JSON root is a dict, the key that holds the list.
                     Pass None to auto-detect.

    Returns:
        A list of username strings.

    Raises:
        ValueError: If the JSON structure is not recognised.
    """
    if hasattr(file_source, "read"):
        raw = json.load(file_source)
    else:
        with open(file_source, "r", encoding="utf-8") as f:
            raw = json.load(f)

    data = _unwrap(raw, key)
    return _collect_values(data)


def _unwrap(raw, key: str | None) -> list:
    """Return the list of relationship objects regardless of root shape."""
    if isinstance(raw, list):
        return raw

    if isinstance(raw, dict):
        if key and key in raw:
            return raw[key]
        # Auto-detect: pick the first value that is a list
        for v in raw.values():
            if isinstance(v, list):
                return v
        raise ValueError(
            f"Could not find a list inside the JSON dict. "
            f"Available keys: {list(raw.keys())}"
        )

    raise ValueError(
        f"Unexpected JSON root type '{type(raw).__name__}'. "
        "Expected a list or a dict."
    )


def _collect_values(data: list) -> list[str]:
    """Extract the 'value' field from every string_list_data entry."""
    usernames = []
    for item in data:
        for entry in item.get("string_list_data", []):
            value = entry.get("value", "").strip()
            if value:
                usernames.append(value)
    return usernames


def find_not_following_back(followers: list[str], following: list[str]) -> set[str]:
    """
    Return the set of accounts you follow that do not follow you back.

    Args:
        followers: Usernames who follow you.
        following: Usernames you follow.

    Returns:
        A set of usernames present in *following* but absent from *followers*.
    """
    return set(following) - set(followers)
