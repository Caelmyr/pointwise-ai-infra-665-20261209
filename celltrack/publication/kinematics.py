"""Read exact positions and displacements from actual issued coordinates."""

from fractions import Fraction

from ..periodic import describe_span, window_steps
from ..periodic import displacement
from ..periodic import checked_int
from .model import Edition


def sample(edition: Edition, raw_step: object, raw_numerator: object, raw_denominator: object) -> dict:
    tape = edition.tape
    step = checked_int(raw_step, 'step', 0, tape.legs - 1)
    denominator = checked_int(raw_denominator, 'denominator', 1, 10**18)
    numerator = checked_int(raw_numerator, 'numerator', 0, denominator)
    points = edition.points
    delta = displacement(points[step], points[step + 1])
    native = tuple(Fraction(origin * denominator + change * numerator, denominator)
                   for origin, change in zip(points[step], delta))
    physical = tuple(coordinate / tape.cell.period for coordinate in tape.cell.cartesian_numerator(native))
    return {'step': step, 'fraction': str(Fraction(numerator, denominator)),
            'ticks': [str(value) for value in native],
            'cartesian': [str(value) for value in physical]}


def leg_metrics(edition: Edition, raw_start: object, raw_stop: object) -> dict:
    tape = edition.tape
    start, stop = tape.interval(raw_start, raw_stop)
    points = edition.points
    rows = []
    for step, (_, _, delta) in enumerate(window_steps(points, start, stop), start):
        lab = tape.cell.cartesian_numerator(delta)
        image_delta = displacement(edition.lifts[step], edition.lifts[step + 1])
        rows.append({'step': step, 'shift': image_delta, 'ticks': delta, 'lab_numerators': lab,
                     'distance_sq_numerator': lab[0] ** 2 + lab[1] ** 2})
    return {'start': start, 'stop': stop, 'period': tape.cell.period, 'legs': rows,
            'distance_sq_denominator': tape.cell.period**2,
            **describe_span(tape, points, start, stop)}
