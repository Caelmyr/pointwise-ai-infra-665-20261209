"""Inspect candidate displacements and source coordinates without issuing an edition."""

from ..errors import RequestError
from .metric import distance_squared, displacement
from .model import Point, Tape, checked_int, checked_point


def inspect_leg(tape: Tape, steps: tuple[tuple[Point, ...], ...], raw_step: object, raw_shift: object) -> dict:
    step = checked_int(raw_step, 'step', 0, tape.legs - 1)
    shift = checked_point(raw_shift, 'shift', -64, 64)
    first, last = tape.segment(step)
    endpoint = tape.cell.lift(last, shift)
    difference = displacement(first, endpoint)
    return {
        'step': step,
        'first': first,
        'endpoint': endpoint,
        'shift': shift,
        'native_displacement': difference,
        'cartesian_numerator': tape.cell.cartesian_numerator(difference),
        'distance_sq_numerator': distance_squared(tape.cell, first, last, shift),
        'distance_sq_denominator': tape.cell.period**2,
        'nearest': shift in steps[step],
    }


def audit_route(tape: Tape, steps: tuple[tuple[Point, ...], ...], submitted: object) -> dict:
    if not isinstance(submitted, list) or len(submitted) != tape.legs:
        raise RequestError('invalid-route', 'a trial route needs one shift per recorded leg')
    shifts = tuple(checked_point(row, f'shift {index}', -64, 64)
                   for index, row in enumerate(submitted))
    failures = []
    path = [tape.frames[0]]
    x = y = 0
    for index, (shift, choices) in enumerate(zip(shifts, steps)):
        if shift not in choices:
            start, stop = tape.segment(index)
            chosen_distance = distance_squared(tape.cell, start, stop, shift)
            nearest_distance = distance_squared(tape.cell, start, stop, choices[0])
            failures.append({'step': index, 'proposed_sq_numerator': chosen_distance,
                             'nearest_sq_numerator': nearest_distance})
        x += shift[0]
        y += shift[1]
        path.append(tape.cell.lift(tape.frames[index + 1], (x, y)))
    return {'valid': not failures, 'winding': [x, y], 'points': path, 'failures': failures,
            'distance_sq_denominator': tape.cell.period**2}
