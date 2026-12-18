"""Pure Python calculations and validation for the parking simulator."""
from dataclasses import dataclass
from math import radians, sin, cos, asin, sqrt


class ParkingError(ValueError):
    """A requested parking action is invalid."""


class LotFullError(ParkingError):
    pass


class LotEmptyError(ParkingError):
    pass


def validate_count(capacity: int, occupied: int) -> None:
    if type(capacity) is not int or capacity <= 0:
        raise ParkingError("Capacity must be a positive integer.")
    if type(occupied) is not int or not 0 <= occupied <= capacity:
        raise ParkingError(f"Occupancy must be an integer between 0 and {capacity}.")


@dataclass(frozen=True)
class Lot:
    id: int
    name: str
    zone: str
    lat: float
    lon: float
    capacity: int
    occupied: int
    updated_at: str

    @property
    def available(self) -> int:
        return self.capacity - self.occupied

    @property
    def utilization(self) -> float:
        return 100 * self.occupied / self.capacity

    @property
    def status(self) -> str:
        return "Full" if self.available == 0 else "Available"


def next_occupancy(capacity: int, occupied: int, kind: str,
                   adjustment: int | None = None) -> int:
    """Compute the next count without changing any stored data."""
    validate_count(capacity, occupied)
    if kind == "ENTRY":
        if occupied == capacity:
            raise LotFullError("Entry rejected: this parking area is full.")
        new_count = occupied + 1
    elif kind == "EXIT":
        if occupied == 0:
            raise LotEmptyError("Exit rejected: this parking area is empty.")
        new_count = occupied - 1
    elif kind == "ADJUST":
        new_count = adjustment
    else:
        raise ParkingError("Unknown parking action.")
    validate_count(capacity, new_count)
    return new_count


def distance_m(a: Lot, b: Lot) -> float:
    """Approximate straight-line distance, not a driving route."""
    lat1, lon1, lat2, lon2 = map(radians, (a.lat, a.lon, b.lat, b.lon))
    h = sin((lat2-lat1)/2)**2 + cos(lat1)*cos(lat2)*sin((lon2-lon1)/2)**2
    return 2 * 6_371_000 * asin(sqrt(min(1, max(0, h))))


def filter_lots(lots: list[Lot], query: str = "", status: str = "All") -> list[Lot]:
    query = query.strip().casefold()
    return [lot for lot in lots
            if (query in lot.name.casefold() or query in lot.zone.casefold())
            and (status == "All" or lot.status == status)]


def recommend_lots(lots: list[Lot], selected: Lot) -> list[Lot]:
    """Return other non-full lots in order of distance from selected lot."""
    return sorted(
        (lot for lot in lots if lot.id != selected.id and lot.available > 0),
        key=lambda lot: (distance_m(selected, lot), lot.id),
    )
