import sys
from unittest.mock import MagicMock

import pytest

from cumplo_common.database.firestore.client import Client


class TestClient:
    def test_connects_on_first_use_only(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Should not need credentials to be created, and should connect once."""
        connect = MagicMock()
        monkeypatch.setattr(sys.modules[Client.__module__], "FirestoreClient", connect)
        client = Client()
        connect.assert_not_called()

        _ = client.deliveries, client.users, client.deliveries
        connect.assert_called_once()
