import csv
from io import StringIO

from ..periodic import checked_int
from .model import Edition


def flux(edition: Edition, raw_axis: object, raw_phase: object, raw_start: object, raw_stop: object) -> dict:
    tape = edition.tape
    period = tape.cell.period
    axis = checked_int(raw_axis, 'axis', 0, 1)
    phase = checked_int(raw_phase, 'phase', 0, period - 1)
    start, stop = tape.interval(raw_start, raw_stop)
    points = edition.points
    # The plane repeats as phase + k * period; a frame exactly on a plane
    # counts toward the greater side, so each leg contributes the difference
    # of plane floors between its unwrapped endpoints and the per-leg counts
    # telescope across any split at a recorded frame.
    by_step = [(b[axis] - phase) // period - (a[axis] - phase) // period
               for a, b in zip(points[start:stop], points[start + 1:stop + 1])]
    return {'start': start, 'stop': stop, 'axis': axis, 'phase': phase, 'by_step': by_step,
            'net': sum(by_step), 'forward': sum(max(0, jump) for jump in by_step),
            'backward': sum(max(0, -jump) for jump in by_step)}


def trace_csv(edition: Edition, raw_start: object, raw_stop: object) -> dict:
    start, stop = edition.tape.interval(raw_start, raw_stop)
    buffer = StringIO(newline='')
    writer = csv.writer(buffer, lineterminator='\n')
    writer.writerow(('frame', 'u_ticks', 'v_ticks', 'image_u', 'image_v'))
    for index, (point, lift) in enumerate(zip(edition.points[start:stop + 1], edition.lifts[start:stop + 1]), start):
        writer.writerow((index, *point, *lift))
    return {'start': start, 'stop': stop, 'period': edition.tape.cell.period, 'csv': buffer.getvalue()}


def position(edition: Edition, raw_start: object, raw_stop: object) -> dict:
    tape = edition.tape
    start, stop = tape.interval(raw_start, raw_stop)
    points = edition.points[start:stop + 1]
    return {'start': start, 'stop': stop, 'period': tape.cell.period, 'points': points,
            'cartesian_numerators': [tape.cell.cartesian_numerator(point) for point in points],
            'images': edition.lifts[start:stop + 1]}
