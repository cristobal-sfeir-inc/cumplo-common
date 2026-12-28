import ulid

from cumplo_common.models import User

SECRETS = {
    "api_key": "secret-api-key",
    "email": "person@example.com",
    "password": "secret-password",
    "nin": "secret-nin",
    "token": "secret-token",
    "phone": "+56900000000",
    "key": "secretkey",
    "url": "https://example.com/secret-path",
}


def test_printing_a_user_reveals_no_secret() -> None:
    """Should hide secrets at any depth, but keep them when the user is saved."""
    ids = [str(ulid.new()) for _ in range(3)]
    credentials = {"user_id": "1", "company_id": "2", "company_nin": SECRETS["nin"]}
    user = User.model_validate({
        "id": str(ulid.new()),
        "name": "Someone",
        "api_key": SECRETS["api_key"],
        "email": SECRETS["email"],
        "credentials": {**credentials, "email": SECRETS["email"], "password": SECRETS["password"]},
        "session": {"token": SECRETS["token"]},
        "channels": {
            ids[0]: {"id": ids[0], "type_": "WHATSAPP", "phone_number": SECRETS["phone"]},
            ids[1]: {"id": ids[1], "type_": "IFTTT", "key": SECRETS["key"], "event": "cumplo"},
            ids[2]: {"id": ids[2], "type_": "WEBHOOK", "url": SECRETS["url"]},
        },
    })
    assert user.credentials
    encrypted = user.credentials.password

    for text in (str(user), repr(user), f"{user}", str([user]), str(user.credentials), str(user.session)):
        assert not [name for name, value in {**SECRETS, "encrypted": encrypted}.items() if value in text]

    assert "Someone" in str(user)
    saved = str(user.json())
    assert all(value in saved for name, value in SECRETS.items() if name != "password")
    assert encrypted in saved
