from ..errors import RequestError
from ..publication import label


REQUIRED = {
    'open': ('id', 'box', 'period', 'frames'),
    'images': ('id', 'step'),
    'publish': ('id', 'offers'),
    'flux': ('id', 'axis', 'phase', 'start', 'stop'),
    'read': ('id',),
    'source': ('id',),
    'position': ('id', 'start', 'stop'),
    'csv': ('id', 'start', 'stop'),
    'report': ('id', 'name'),
    'leg': ('id', 'step', 'shift'),
    'audit': ('id', 'shifts'),
    'sample': ('id', 'step', 'numerator', 'denominator'),
    'metrics': ('id', 'start', 'stop'),
    'compare': ('id', 'other', 'start', 'stop'),
    'profile': ('id', 'axis', 'phases', 'start', 'stop'),
    'ledger': ('id',),
    'lags': ('id', 'lags', 'start', 'stop'),
    'intervals': ('id', 'cuts'),
    'catalog': (),
}


def command(request: object) -> tuple[str, str | None]:
    if not isinstance(request, dict):
        raise RequestError('invalid-request', 'a request must be a JSON object')
    operation = request.get('op')
    if not isinstance(operation, str) or operation not in REQUIRED:
        raise RequestError('unknown-operation', 'op must name a supported operation')
    expected = REQUIRED[operation]
    for name in expected:
        if name not in request:
            raise RequestError('missing-field', f'{operation} requires {name}')
    optional = {'after', 'limit'} if operation == 'catalog' else set()
    unexpected = request.keys() - {'op', *expected} - optional
    if unexpected:
        raise RequestError('unexpected-field', f'{operation} does not accept {min(unexpected)}')
    return operation, label(request['id'], 'tape id') if 'id' in expected else None
