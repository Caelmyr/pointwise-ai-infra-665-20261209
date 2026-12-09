import json
from typing import BinaryIO, TextIO

from ..errors import RequestError
from .frames import MAX_BYTES, records
from .workspace import Workspace


def reject_constant(name):
    raise ValueError(f'non-finite JSON value: {name}')


def unique_object(fields):
    obj = {}
    for name, value in fields:
        if name in obj:
            raise ValueError(f'duplicate JSON field: {name}')
        obj[name] = value
    return obj


def error(code: str, detail: str, request: object) -> dict:
    response = {'error': code, 'detail': detail}
    if isinstance(request, dict):
        for field in ('id', 'op'):
            if isinstance(request.get(field), str):
                response[field] = request[field]
    return response


def respond(workspace: Workspace, raw: bytes | None) -> dict:
    if raw is None:
        return error('line-too-long', f'line exceeds {MAX_BYTES} bytes', None)
    try:
        request = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (ValueError, RecursionError):
        return error('invalid-json', 'expected one valid UTF-8 JSON record', None)
    try:
        return workspace.run(request)
    except RequestError as exc:
        return error(exc.code, str(exc), request)


def serve(source: BinaryIO, destination: TextIO) -> None:
    workspace = Workspace()
    for frame in records(source):
        if frame.empty:
            continue
        response = respond(workspace, frame.raw)
        if 'error' in response:
            response.update(line=frame.line_number, bytes=frame.byte_count)
        destination.write(json.dumps(response, separators=(',', ':')) + '\n')
        destination.flush()
