"""Read groups of phase planes and preserve their actual publication provenance."""

from ..errors import RequestError
from ..periodic import checked_int
from .model import Edition
from .readbacks import flux


MAX_PLANES = 24


def phase_profile(edition: Edition, axis: object, phases: object, start: object, stop: object) -> dict:
    tape = edition.tape
    actual_axis = checked_int(axis, 'axis', 0, 1)
    first, last = tape.interval(start, stop)
    if not isinstance(phases, list) or not 1 <= len(phases) <= MAX_PLANES:
        raise RequestError('invalid-phases', f'expected 1 to {MAX_PLANES} phase planes')
    plane_ids = [checked_int(plane, 'phase', 0, tape.cell.period - 1) for plane in phases]
    if len(set(plane_ids)) != len(plane_ids):
        raise RequestError('duplicate-phase', 'a profile plane may occur once')
    planes = []
    for plane in plane_ids:
        readback = flux(edition, actual_axis, plane, first, last)
        planes.append({key: readback[key] for key in ('phase', 'by_step', 'net', 'forward', 'backward')})
    return {'axis': actual_axis, 'start': first, 'stop': last, 'planes': planes,
            'winding': edition.winding, 'period': tape.cell.period}


def ledger(edition: Edition) -> dict:
    accepted = []
    pending = []
    actual = edition.winding
    for offer in edition.offers:
        row = {'name': offer.name, 'winding': offer.winding}
        if offer.winding == actual:
            accepted.append(row)
        else:
            row['difference'] = [b - a for a, b in zip(offer.winding, actual)]
            pending.append(row)
    return {'issued': accepted, 'unmet': pending, 'winding': actual}
