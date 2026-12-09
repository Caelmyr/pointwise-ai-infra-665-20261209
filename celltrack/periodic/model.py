from dataclasses import dataclass

from ..errors import RequestError


MAX_SIDE = 64
MAX_PERIOD = 10**18
MAX_FRAMES = 65
Point = tuple[int, int]


def checked_int(value: object, name: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise RequestError('invalid-value', f'{name} must be an integer in [{minimum}, {maximum}]')
    return value


def checked_point(value: object, name: str, minimum: int, maximum: int) -> Point:
    if not isinstance(value, list) or len(value) != 2:
        raise RequestError('invalid-value', f'{name} must contain two integer coordinates')
    return (checked_int(value[0], f'{name}[0]', minimum, maximum),
            checked_int(value[1], f'{name}[1]', minimum, maximum))


@dataclass(frozen=True, slots=True)
class Cell:
    width: int
    shear: int
    height: int
    period: int

    @classmethod
    def from_values(cls, values: object, period: object) -> 'Cell':
        if not isinstance(values, list) or len(values) != 3:
            raise RequestError('invalid-cell', 'box must contain width, shear and height')
        width = checked_int(values[0], 'width', 1, MAX_SIDE)
        shear = checked_int(values[1], 'shear', -width, width)
        height = checked_int(values[2], 'height', 1, MAX_SIDE)
        return cls(width, shear, height, checked_int(period, 'period', 1, MAX_PERIOD))

    def cartesian_numerator(self, point: Point) -> Point:
        x, y = point
        return self.width * x + self.shear * y, self.height * y

    def lift(self, point: Point, image: Point) -> Point:
        return tuple(value + offset * self.period for value, offset in zip(point, image))

    def describe(self) -> dict:
        return {'box': [self.width, self.shear, self.height], 'period': self.period}


@dataclass(frozen=True, slots=True)
class Tape:
    cell: Cell
    frames: tuple[Point, ...]

    @classmethod
    def from_values(cls, box: object, period: object, frames: object) -> 'Tape':
        cell = Cell.from_values(box, period)
        if not isinstance(frames, list) or not 2 <= len(frames) <= MAX_FRAMES:
            raise RequestError('invalid-frames', f'expected between 2 and {MAX_FRAMES} frames')
        points = tuple(checked_point(row, f'frame {index}', 0, cell.period - 1)
                       for index, row in enumerate(frames))
        if points[0] != points[-1]:
            raise RequestError('open-tape', 'the first and final primary-cell frames must agree')
        return cls(cell, points)

    @property
    def legs(self) -> int:
        return len(self.frames) - 1

    def interval(self, start: object, stop: object) -> tuple[int, int]:
        valid_start = checked_int(start, 'start', 0, self.legs)
        valid_stop = checked_int(stop, 'stop', valid_start, self.legs)
        return valid_start, valid_stop

    def segment(self, index: object) -> tuple[Point, Point]:
        step = checked_int(index, 'step', 0, self.legs - 1)
        return self.frames[step], self.frames[step + 1]
