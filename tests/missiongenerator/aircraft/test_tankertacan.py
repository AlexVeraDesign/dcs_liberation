import pytest

from dcs.task import ActivateBeaconCommand


@pytest.mark.parametrize(("band", "expected_system"), [("X", 4), ("Y", 5)])
def test_pydcs_airborne_tacan_system(band: str, expected_system: int) -> None:
    beacon = ActivateBeaconCommand(37, band, "TEX", bearing=True, unit_id=463, aa=True)
    params = beacon.params["action"]["params"]
    assert params["channel"] == 37
    assert params["modeChannel"] == band
    assert params["system"] == expected_system
