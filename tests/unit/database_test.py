import sys
from unittest.mock import MagicMock

import pytest
import ulid

from cumplo_common.database.firestore.client import Client
from cumplo_common.database.firestore.users import UserCollection


class TestClient:
    def test_connects_on_first_use_only(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Should not need credentials to be created, and should connect once."""
        connect = MagicMock()
        monkeypatch.setattr(sys.modules[Client.__module__], "FirestoreClient", connect)
        client = Client()
        connect.assert_not_called()

        _ = client.deliveries, client.users, client.deliveries
        connect.assert_called_once()


class TestUserCollection:
    def test_an_invalid_user_does_not_hide_the_others(self, caplog: pytest.LogCaptureFixture) -> None:
        """Should skip it, and log which field is wrong without its value."""
        valid = {"api_key": "key", "email": "user@example.com", "name": "User"}
        channel = {"id": str(ulid.new()), "type_": "WHATSAPP", "phone_number": "not-a-phone"}
        broken = {**valid, "channels": {channel["id"]: channel}}
        documents = [MagicMock(id=str(ulid.new())) for _ in range(4)]
        for document, data in zip(documents, (valid, broken, None, valid), strict=True):
            document.to_dict.return_value = data
        client = MagicMock()
        client.collection.return_value.stream.return_value = documents

        assert [str(x.id) for x in UserCollection(client).list()] == [documents[0].id, documents[3].id]
        assert f"Skipped user {documents[1].id}" in caplog.text
        assert "phone_number" in caplog.text
        assert "not-a-phone" not in caplog.text
