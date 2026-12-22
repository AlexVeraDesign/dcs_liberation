from collections import Counter
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from dcs.mapping import Point
from dcs.terrain import Caucasus

from game.data.units import UnitClass
from game.sim.carrierloss import (
    aircraft_away_at_loss,
    evacuate_sunken_carrier,
    surviving_aircraft,
)
from game.theater import Airfield, Carrier, Lha


@pytest.mark.parametrize("naval_type,capacity", [(Carrier, 90), (Lha, 20)])
def test_unpopulated_carrier_supports_new_campaign_squadron_assignment(
    naval_type, capacity
):
    carrier = naval_type("Deck", Point(0, 0, Caucasus()), MagicMock(), True)
    assert carrier.runway_is_operational()
    assert carrier.total_aircraft_parking == capacity


def event(name, kind, time, place=None):
    return dict(name=name, kind=kind, time=time, place=place)


def test_flight_status_at_sinking():
    events = [
        event("air-start", "airborne", 0),
        event("away", "airborne", 10, "carrier"),
        event("returned", "airborne", 11, "carrier"),
        event("diverted", "airborne", 12, "carrier"),
        event("returned", "landed", 20, "carrier"),
        event("diverted", "landed", 21, "shore"),
        event("too-late", "airborne", 40, "carrier"),
    ]
    assert aircraft_away_at_loss(events, {"carrier"}, 30) == {
        "air-start",
        "away",
        "diverted",
    }


@pytest.mark.parametrize("naval_type", [Carrier, Lha])
def test_survivors_exclude_existing_combat_losses(naval_type):
    carrier = MagicMock(spec=naval_type)
    tgo = carrier.find_main_tgo.return_value
    deck = SimpleNamespace(
        ground_object=tgo,
        unit_type=SimpleNamespace(
            unit_class=(
                UnitClass.AIRCRAFT_CARRIER
                if naval_type is Carrier
                else UnitClass.HELICOPTER_CARRIER
            )
        ),
    )
    squadron = MagicMock()
    squadron.location = carrier
    flight = SimpleNamespace(squadron=squadron)
    units = {
        name: SimpleNamespace(flight=flight, pilot=name)
        for name in ("away", "dead", "damage-loss", "parked")
    }
    debrief = SimpleNamespace(
        state_data=SimpleNamespace(
            aircraft_base_events=[
                event(name, "airborne", 1) for name in ("away", "dead", "damage-loss")
            ],
            unit_loss_times={"carrier": 2},
            killed_aircraft=["dead"],
        ),
        unit_map=SimpleNamespace(
            theater_objects={"carrier": SimpleNamespace(theater_unit=deck)},
            aircraft=units,
        ),
        air_losses=SimpleNamespace(losses=[units["dead"], units["damage-loss"]]),
    )
    assert surviving_aircraft(carrier, debrief) == Counter({squadron: 1})
    debrief.state_data.aircraft_base_events = None
    assert surviving_aircraft(carrier, debrief) is None


@pytest.mark.parametrize("naval_type", [Carrier, Lha])
@pytest.mark.parametrize("friendly", [True, False])
def test_evacuate_cancels_flights_and_uses_nearest_compatible_airfield(
    naval_type, friendly
):
    carrier = MagicMock(spec=naval_type)
    carrier.runway_is_operational.return_value = False
    carrier.captured = friendly
    nearest = MagicMock(spec=Airfield)
    nearest.captured = friendly
    nearest.runway_is_operational.return_value = True
    nearest.can_operate.return_value = True
    nearest.unclaimed_parking.return_value = 10
    enemy = MagicMock(spec=Airfield)
    enemy.captured = not friendly
    distant = MagicMock(spec=Airfield)
    distant.captured = friendly
    distant.runway_is_operational.return_value = True
    distant.can_operate.return_value = True
    distant.unclaimed_parking.return_value = 20
    carrier.distance_to.side_effect = lambda cp: {nearest: 10, enemy: 1, distant: 50}[
        cp
    ]
    squadron = MagicMock()
    squadron.location = carrier
    squadron.destination = distant
    squadron.owned_aircraft = 12
    squadron.relocate_to.side_effect = lambda cp: setattr(squadron, "location", cp)
    carrier.squadrons = [squadron]
    flight = SimpleNamespace(departure=carrier, arrival=distant)
    package = MagicMock()
    package.flights = [flight]
    package.remove_flight.side_effect = package.flights.remove
    ato = MagicMock()
    ato.packages = [package]
    coalition = SimpleNamespace(ato=ato, air_wing=MagicMock())
    coalition.air_wing.iter_squadrons.return_value = [squadron]
    game = SimpleNamespace(
        coalitions=[coalition],
        theater=SimpleNamespace(controlpoints=[carrier, distant, enemy, nearest]),
        message=MagicMock(),
    )
    events = MagicMock()
    evacuate_sunken_carrier(game, carrier, {squadron: 3}, events)
    assert squadron.owned_aircraft == 3
    assert squadron.location == nearest
    assert squadron.destination is None
    package.remove_flight.assert_called_once_with(flight)
    ato.remove_package.assert_called_once_with(package)
    squadron.return_all_pilots_and_aircraft.assert_called_once()
    events.delete_flight.assert_called_once_with(flight)
