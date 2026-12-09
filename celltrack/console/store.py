from dataclasses import dataclass

from ..errors import RequestError
from ..periodic import displacement, scan
from ..periodic import Point, Tape, checked_int
from ..publication import Edition


MAX_TAPES = 128
MAX_CATALOG_PAGE = 32


@dataclass(slots=True)
class Record:
    tape: Tape
    candidates: tuple[tuple[Point, ...], ...]
    edition: Edition | None = None

    def commit(self, edition: Edition) -> Edition:
        if self.edition is not None:
            return self.edition
        self.check_edition(edition)
        self.edition = edition
        return edition

    def check_edition(self, edition: Edition) -> None:
        if edition.tape != self.tape:
            raise RequestError('invalid-edition', 'edition does not describe the registered tape')
        lifts = edition.lifts
        if len(lifts) != len(self.tape.frames) or lifts[0] != (0, 0):
            raise RequestError('invalid-edition', 'edition must include each frame and start in the primary cell')
        for index, (first, last) in enumerate(zip(lifts, lifts[1:])):
            if displacement(first, last) not in self.candidates[index]:
                raise RequestError('invalid-edition', f'edition has a noncandidate image at leg {index}')

    def status(self) -> dict:
        cells = self.tape.cell.describe()
        cells['frames'] = len(self.tape.frames)
        cells['published'] = self.edition is not None
        return cells

    def published(self) -> Edition:
        if self.edition is None:
            raise RequestError('not-published', 'tape has no issued edition')
        return self.edition


class Store:
    def __init__(self):
        self.records: dict[str, Record] = {}

    def open(self, tape_id: str, tape: Tape) -> Record:
        record = self.records.get(tape_id)
        if record is None:
            if len(self.records) >= MAX_TAPES:
                raise RequestError('capacity', f'a session may hold at most {MAX_TAPES} tapes')
            record = Record(tape, scan(tape))
            self.records[tape_id] = record
        elif tape != record.tape:
            raise RequestError('tape-conflict', 'an existing tape id cannot name different samples')
        return record

    def get(self, tape_id: str) -> Record:
        record = self.records.get(tape_id)
        if record is None:
            raise RequestError('unknown-tape', f'tape {tape_id} is not registered')
        return record

    def catalog(self) -> list[dict]:
        return [{'id': name, 'frames': len(record.tape.frames), 'published': record.edition is not None}
                for name, record in sorted(self.records.items())]



def catalog_page(store: Store, request: dict) -> dict:
    after = request.get('after')
    if after is not None and not isinstance(after, str):
        raise RequestError('invalid-cursor', 'after must be a tape id or null')
    limit = checked_int(request.get('limit', MAX_CATALOG_PAGE), 'limit', 1, MAX_CATALOG_PAGE)
    tapes = store.catalog()
    remaining = [row for row in tapes if after is None or row['id'] > after]
    page = remaining[:limit]
    return {
        'tapes': page,
        'next': page[-1]['id'] if len(remaining) > limit else None,
        'registered': len(tapes),
        'published': sum(row['published'] for row in tapes),
    }
