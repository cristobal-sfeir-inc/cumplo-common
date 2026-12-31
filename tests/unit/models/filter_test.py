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
    def test_old_name(cls) -> None:
        """Should read the old name and only write the new one."""
        filter_ = FilterConfiguration.model_validate({"id": cls.id_1, "minimum_monthly_profit_rate": "0.011"})
        assert filter_.json() == {"id": cls.id_1, "minimum_monthly_net_return": "0.011"}

    @classmethod
    def test_empty_old_names(cls) -> None:
        """Should ignore the old names without a value, which are saved in the investing rules."""
        empty = {"minimum_irr": None, "minimum_net_return": None, "minimum_monthly_profit_rate": None}
        filter_ = FilterConfiguration.model_validate({"id": cls.id_1, "minimum_monthly_net_return": "0.02", **empty})
        assert filter_.json() == {"id": cls.id_1, "minimum_monthly_net_return": "0.02"}

    @classmethod
    @pytest.mark.parametrize(
        "limits",
        [
            {"minimum_irr": 10},
            {"minimum_irr": 0},
            {"minimum_net_return": "0.1"},
            {"minimum_monthly_profit_rate": "0.01", "minimum_monthly_net_return": "0.01"},
        ],
    )
    def test_refused_names(cls, limits: dict) -> None:
        """Should refuse a limit that no longer exists or is repeated, instead of ignoring it."""
        with pytest.raises(ValidationError, match="minimum_monthly_net_return"):
            FilterConfiguration.model_validate({"id": cls.id_1, **limits})

    @classmethod
    def test_does_not_change_the_input(cls) -> None:
        """Should leave the original data as it was."""
        data = {"id": cls.id_1, "minimum_monthly_profit_rate": "0.011"}
        FilterConfiguration.model_validate(data)
        assert data == {"id": cls.id_1, "minimum_monthly_profit_rate": "0.011"}
