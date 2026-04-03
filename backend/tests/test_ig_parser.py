import json
import io
import pytest
from services.ig_parser import extract_usernames, find_not_following_back


def _make_file(data) -> io.BytesIO:
    return io.BytesIO(json.dumps(data).encode("utf-8"))


def _relationship(username: str) -> dict:
    return {"title": "", "string_list_data": [{"value": username, "href": "", "timestamp": 0}]}


# ---------------------------------------------------------------------------
# extract_usernames
# ---------------------------------------------------------------------------

class TestExtractUsernames:
    def test_raw_list(self):
        data = [_relationship("alice"), _relationship("bob")]
        result = extract_usernames(_make_file(data))
        assert result == ["alice", "bob"]

    def test_dict_with_known_key(self):
        data = {"relationships_following": [_relationship("carol")]}
        result = extract_usernames(_make_file(data), key="relationships_following")
        assert result == ["carol"]

    def test_dict_auto_detect_key(self):
        data = {"relationships_followers": [_relationship("dave")]}
        result = extract_usernames(_make_file(data))
        assert result == ["dave"]

    def test_empty_list(self):
        assert extract_usernames(_make_file([])) == []

    def test_item_without_string_list_data(self):
        data = [{"title": "no data here"}]
        assert extract_usernames(_make_file(data)) == []

    def test_strips_whitespace_from_values(self):
        data = [{"string_list_data": [{"value": "  eve  "}]}]
        result = extract_usernames(_make_file(data))
        assert result == ["eve"]

    def test_skips_empty_values(self):
        data = [{"string_list_data": [{"value": ""}, {"value": "frank"}]}]
        result = extract_usernames(_make_file(data))
        assert result == ["frank"]

    def test_invalid_root_type_raises(self):
        with pytest.raises(ValueError, match="Unexpected JSON root type"):
            extract_usernames(_make_file("not a list or dict"))

    def test_dict_with_no_list_value_raises(self):
        with pytest.raises(ValueError, match="Could not find a list"):
            extract_usernames(_make_file({"key": "string, not a list"}))


# ---------------------------------------------------------------------------
# find_not_following_back
# ---------------------------------------------------------------------------

class TestFindNotFollowingBack:
    def test_basic_difference(self):
        followers = ["alice", "bob"]
        following = ["alice", "carol"]
        assert find_not_following_back(followers, following) == {"carol"}

    def test_everyone_follows_back(self):
        users = ["alice", "bob"]
        assert find_not_following_back(users, users) == set()

    def test_nobody_follows_back(self):
        result = find_not_following_back([], ["alice", "bob"])
        assert result == {"alice", "bob"}

    def test_empty_following(self):
        assert find_not_following_back(["alice"], []) == set()

    def test_duplicates_in_input_handled(self):
        followers = ["alice", "alice"]
        following = ["alice", "bob", "bob"]
        assert find_not_following_back(followers, following) == {"bob"}
