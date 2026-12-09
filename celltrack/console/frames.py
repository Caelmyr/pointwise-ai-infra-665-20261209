"""Structured input counters for bounded length and live request streams."""

from dataclasses import dataclass
from typing import BinaryIO, Iterator


MAX_BYTES = 65_536


@dataclass(frozen=True, slots=True)
class WireFrame:
    line_number: int
    raw: bytes | None
    byte_count: int

    @property
    def empty(self) -> bool:
        return self.raw is not None and not self.raw.strip()


def records(source: BinaryIO) -> Iterator[WireFrame]:
    line_number = 0
    while line := source.readline(MAX_BYTES + 1):
        line_number += 1
        length = len(line)
        if length <= MAX_BYTES:
            yield WireFrame(line_number, line, length)
            continue
        while line and not line.endswith(b'\n'):
            line = source.readline(MAX_BYTES + 1)
            length += len(line)
        yield WireFrame(line_number, None, length)
