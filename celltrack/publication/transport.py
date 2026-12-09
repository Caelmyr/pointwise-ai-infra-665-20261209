"""Exact displacement statistics over the unwrapped publication."""

from fractions import Fraction

from ..errors import RequestError
from ..periodic import displacement
from ..periodic import checked_int
from .model import Edition


MAX_LAGS = 24


def parse_lags(raw_lags: object, available: int) -> tuple[int, ...]:
    if not isinstance(raw_lags, list) or not 1 <= len(raw_lags) <= MAX_LAGS:
        raise RequestError('invalid-lags', f'lags must contain 1 to {MAX_LAGS} frame intervals')
    lags = tuple(checked_int(value, 'lag', 1, available) for value in raw_lags)
    if len(set(lags)) != len(lags):
        raise RequestError('duplicate-lag', 'a lag may appear only once per request')
    return lags


def lag_statistics(edition: Edition, raw_lags: object, raw_start: object, raw_stop: object) -> dict:
    tape = edition.tape
    first, last = tape.interval(raw_start, raw_stop)
    lags = parse_lags(raw_lags, last - first)
    points = edition.points[first:last + 1]
    period = tape.cell.period
    rows = []
    for lag in lags:
        pairs = len(points) - lag
        sum_x = sum_y = sum_xx = sum_xy = sum_yy = 0
        for left, right in zip(points, points[lag:]):
            dx, dy = tape.cell.cartesian_numerator(displacement(left, right))
            sum_x += dx
            sum_y += dy
            sum_xx += dx * dx
            sum_xy += dx * dy
            sum_yy += dy * dy
        linear_scale = pairs * period
        squared_scale = linear_scale * period
        mean_x = Fraction(sum_x, linear_scale)
        mean_y = Fraction(sum_y, linear_scale)
        exx = Fraction(sum_xx, squared_scale)
        exy = Fraction(sum_xy, squared_scale)
        eyy = Fraction(sum_yy, squared_scale)
        rows.append({
            'lag': lag,
            'pairs': pairs,
            'mean_cartesian': [str(mean_x), str(mean_y)],
            'mean_square': str(exx + eyy),
            'covariance': [str(exx - mean_x * mean_x), str(exy - mean_x * mean_y),
                           str(eyy - mean_y * mean_y)],
        })
    return {'start': first, 'stop': last, 'lags': rows, 'winding': edition.winding}


def intervals(edition: Edition, raw_cuts: object) -> dict:
    tape = edition.tape
    if not isinstance(raw_cuts, list) or not 2 <= len(raw_cuts) <= tape.legs + 1:
        raise RequestError('invalid-cuts', 'expected at least two cuts within the issued tape')
    cuts = tuple(checked_int(value, 'cut', 0, tape.legs) for value in raw_cuts)
    points = edition.points
    rows = []
    for start, stop in zip(cuts, cuts[1:]):
        if stop <= start:
            raise RequestError('invalid-cuts', 'successive cuts must strictly increase')
        shift = displacement(edition.lifts[start], edition.lifts[stop])
        delta = displacement(points[start], points[stop])
        rows.append({'start': start, 'stop': stop, 'shift': shift, 'ticks': delta,
                     'cartesian_numerators': tape.cell.cartesian_numerator(delta)})
    return {'period': tape.cell.period, 'intervals': rows,
            'net_ticks': displacement(points[cuts[0]], points[cuts[-1]])}
