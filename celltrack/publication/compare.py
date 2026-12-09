"""Compare separate publications of the same source sampling sequence."""

from ..errors import RequestError
from ..periodic import displacement
from .model import Edition


def extent(points, start, stop):
    window = points[start:stop + 1]
    return {
        'minimum_ticks': [min(point[axis] for point in window) for axis in (0, 1)],
        'maximum_ticks': [max(point[axis] for point in window) for axis in (0, 1)],
    }


def compare(first: Edition, second: Edition, raw_start: object, raw_stop: object) -> dict:
    if first.tape != second.tape:
        raise RequestError('different-source', 'editions must use the same original cell and frames')
    start, stop = first.tape.interval(raw_start, raw_stop)
    first_points = first.points
    second_points = second.points
    changed_frames = []
    changed_legs = []
    for index in range(start, stop + 1):
        left, right = first_points[index], second_points[index]
        if left != right:
            changed_frames.append({'frame': index, 'first_ticks': left, 'second_ticks': right,
                                   'difference': displacement(left, right)})
        if index < stop:
            left_step = displacement(left, first_points[index + 1])
            right_step = displacement(right, second_points[index + 1])
            if left_step != right_step:
                changed_legs.append({'step': index, 'first_ticks': left_step, 'second_ticks': right_step})
    first_claims = set(first.claims)
    second_claims = set(second.claims)
    return {
        'start': start,
        'stop': stop,
        'period': first.tape.cell.period,
        'changed_frames': changed_frames,
        'changed_legs': changed_legs,
        'first_extent': extent(first_points, start, stop),
        'second_extent': extent(second_points, start, stop),
        'first_only': sorted(first_claims - second_claims),
        'second_only': sorted(second_claims - first_claims),
        'common_claims': sorted(first_claims & second_claims),
        'winding_difference': displacement(first.winding, second.winding),
    }
