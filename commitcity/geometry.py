"""Calendar coordinates, orthographic drawing, and visibility order."""
from dataclasses import dataclass
from datetime import timedelta

from .calendar import Day

Point = tuple[float, float]
Face = list[Point]


@dataclass(frozen=True)
class Projection:
    week_x: float = 21
    week_y: float = 3.9
    weekday_x: float = -18
    weekday_y: float = 12

    def project(self, x: float, y: float, height: float = 0) -> Point:
        return (x * self.week_x + y * self.weekday_x,
                x * self.week_y + y * self.weekday_y - height)

    def faces(self, x: float, y: float, height: float, side: float = 0.82) -> list[Face]:
        footprint = [(x, y), (x + side, y), (x + side, y + side), (x, y + side)]
        base = [self.project(*corner) for corner in footprint]
        roof = [self.project(*corner, height) for corner in footprint]
        if not height:
            return [roof]
        return [[base[1], base[2], roof[2], roof[1]],
                [base[2], base[3], roof[3], roof[2]], roof]


def calendar_positions(days: list[Day]) -> list[tuple[Day, int, int]]:
    if not days:
        raise ValueError("The contribution calendar is empty.")
    earliest = min(day.date for day in days)
    sunday = earliest - timedelta(days=(earliest.weekday() + 1) % 7)
    positions = [(day, *divmod((day.date - sunday).days, 7)) for day in days]
    return sorted(positions, key=lambda item: (item[1] + item[2], item[1]))


def building_height(count: int, peak: int, minimum: float, maximum: float, power: float) -> float:
    return minimum + (maximum - minimum) * (count / peak) ** power if count else 0
