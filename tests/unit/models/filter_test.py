import pytest
from pydantic import ValidationError

from cumplo_common.models import FilterConfiguration


class TestFilterConfiguration:
    id_1 = "01HNQV9YFK3JZW69Z0CT3QK1QB"
    id_2 = "01HNQVAV9GFV5NB80ZEVV9AWC1"

    @classmethod
    def test_equal_empty(cls) -> None:
        """Should be equal if two empty filters are compared."""
        filter_1 = FilterConfiguration.model_validate({"id": cls.id_1})
        filter_2 = FilterConfiguration.model_validate({"id": cls.id_2})
        assert filter_1 == filter_2

    @classmethod
    def test_equal_ignored_attributes(cls) -> None:
        """Should ignore the ID, name and expiration_minutes when comparing two filters."""
        filter_1 = FilterConfiguration.model_validate({"id": cls.id_1, "name": "Name"})
        filter_2 = FilterConfiguration.model_validate({"id": cls.id_2, "name": "Name"})
        assert filter_1 == filter_2

    @classmethod
    def test_equal_same_attributes(cls) -> None:
        """Should be equal if the key attributes are the same."""
        filter_1 = FilterConfiguration.model_validate({
            "id": cls.id_1,
            "minimum_monthly_net_return": "0.011",
            "minimum_amount": 1000,
            "minimum_duration": 30,
        })
        filter_2 = FilterConfiguration.model_validate({
            "id": cls.id_2,
            "minimum_monthly_net_return": "0.011",
            "minimum_amount": 1000,
            "minimum_duration": 30,
        })
        assert filter_1 == filter_2

    @classmethod
    def test_different_attributes(cls) -> None:
        """Should NOT be equal if one of the key attributes are the different."""
        filter_1 = FilterConfiguration.model_validate({
            "id": cls.id_1,
            "minimum_monthly_net_return": "0.011",
            "minimum_amount": 1000,
            "minimum_duration": 30,
        })
        filter_2 = FilterConfiguration.model_validate({
            "id": cls.id_2,
            "minimum_monthly_net_return": "0.011",
            "minimum_amount": 1000,
            "minimum_duration": 10,
        })
        assert filter_1 != filter_2

    @classmethod
    @pytest.mark.parametrize(
        "limits",
        [
            {"minimum_irr": 10},
            {"minimum_monthly_profit_rate": "0.01"},
            {"minimum_monthly_net_retrun": "0.01"},
            {"portfolio": [{"unit": "count", "category": "paid", "minimun": 5}]},
        ],
    )
    def test_unknown_limits(cls, limits: dict) -> None:
        """Should refuse a limit that doesn't exist, instead of ignoring it."""
        with pytest.raises(ValidationError, match="Extra inputs"):
            FilterConfiguration.model_validate({"id": cls.id_1, **limits})
