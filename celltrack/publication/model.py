from dataclasses import dataclass

from ..errors import RequestError
from ..periodic import Point, Tape, checked_point


MAX_OFFERS = 96
MAX_NAME_BYTES = 96


def label(value: object, kind: str) -> str:
    if not isinstance(value, str) or not value or not value.isprintable():
        raise RequestError('invalid-label', f'{kind} must be a nonempty printable string')
    if len(value.encode('utf-8')) > MAX_NAME_BYTES:
        raise RequestError('invalid-label', f'{kind} exceeds {MAX_NAME_BYTES} UTF-8 bytes')
    return value


@dataclass(frozen=True, slots=True)
class Offer:
    name: str
    winding: Point


def offers_from_values(raw: object, tape: Tape) -> tuple[Offer, ...]:
    if not isinstance(raw, list) or len(raw) > MAX_OFFERS:
        raise RequestError('invalid-offers', f'offers must hold at most {MAX_OFFERS} records')
    offers = []
    names = set()
    for row in raw:
        if not isinstance(row, dict) or set(row) != {'name', 'winding'}:
            raise RequestError('invalid-offer', 'a report offer needs a name and a winding')
        name = label(row['name'], 'report name')
        if name in names:
            raise RequestError('duplicate-offer', f'report {name} already occurs')
        names.add(name)
        maximum = 64 * tape.legs
        offers.append(Offer(name, checked_point(row['winding'], 'winding', -maximum, maximum)))
    return tuple(offers)


@dataclass(frozen=True, slots=True)
class Edition:
    tape: Tape
    lifts: tuple[Point, ...]
    offers: tuple[Offer, ...]

    @property
    def winding(self) -> Point:
        return self.lifts[-1]

    @property
    def points(self) -> tuple[Point, ...]:
        return tuple(self.tape.cell.lift(frame, shift) for frame, shift in zip(self.tape.frames, self.lifts))

    @property
    def claims(self) -> tuple[str, ...]:
        return tuple(offer.name for offer in self.offers if offer.winding == self.winding)

    def receipt(self) -> dict:
        return {'winding': self.winding, 'points': self.points, 'claims': self.claims}

    def report(self, name: str) -> dict:
        for offer in self.offers:
            if offer.name == name:
                return {'name': name, 'requested_winding': offer.winding,
                        'issued': offer.winding == self.winding, 'actual_winding': self.winding}
        raise RequestError('unknown-report', f'report {name} is absent from this edition')
