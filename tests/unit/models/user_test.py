import ulid

from cumplo_common.models import FilterConfiguration, User

ID = "01HNQV9YFK3JZW69Z0CT3QK1QB"


class TestUser:
    def test_loads_users_stored_by_previous_versions(self) -> None:
        """Should ignore the fields that no longer exist."""
        user = User.model_validate({
            "id": ID,
            "api_key": "key",
            "email": "user@example.com",
            "name": "User",
            "expiration_minutes": 300,
            "notifications": {"funding_request.promising-1": {"id": "funding_request.promising-1", "dismissed": True}},
            "filters": {ID: {"id": ID, "minimum_score": "0.8", "minimum_amount": 50}},
        })
        assert user.id == ulid.parse(ID)
        assert user.filters[ID] == FilterConfiguration.model_validate({"id": ID, "minimum_amount": 50})
        assert not {"notifications", "expiration_minutes"} & user.json().keys()
        assert "minimum_score" not in user.json()["filters"][ID]
