"""Derived chart coordinates for a frame window."""

from fractions import Fraction

from .metric import displacement
from .model import Point, Tape


def describe_source(tape: Tape) -> dict:
    first = tape.frames[0]
    cartesian = tuple(str(Fraction(value, tape.cell.period)) for value in tape.cell.cartesian_numerator(first))
    return {**tape.cell.describe(), 'frames': tape.frames, 'closed': tape.frames[-1] == first,
            'initial_cartesian': cartesian}


def window_steps(points: tuple[Point, ...], start: int, stop: int) -> tuple[tuple[Point, Point, Point], ...]:
    return tuple((first, second, displacement(first, second))
                 for first, second in zip(points[start:stop], points[start + 1:stop + 1]))


def describe_span(tape: Tape, points: tuple[Point, ...], start: int, stop: int) -> dict:
    native = displacement(points[start], points[stop])
    physical = tape.cell.cartesian_numerator(native)
    return {'net_ticks': native, 'net_cartesian_numerators': physical,
            'cartesian_denominator': tape.cell.period}
