import string

from cumplo_common.utils.text import secure_key


def test_secure_key() -> None:
    """Should show only enough to recognize a long key, and nothing of a short one."""
    assert secure_key(string.ascii_lowercase) == "abcd***"
    assert secure_key("short-key") == "***"
