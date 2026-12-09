from ..periodic import audit_route, inspect_leg
from ..periodic import describe_source
from ..periodic import preview
from ..periodic import Tape
from ..publication import compare_editions
from ..publication import leg_metrics, sample
from ..publication import label, offers_from_values
from ..publication import flux, position, trace_csv
from ..publication import ledger, phase_profile
from ..publication import issue
from ..publication import intervals, lag_statistics
from .fields import command
from .store import Store, catalog_page


class Workspace:
    def __init__(self):
        self.store = Store()

    def run(self, request: dict) -> dict:
        operation, tape_id = command(request)
        if operation == 'catalog':
            return {'op': operation, **catalog_page(self.store, request)}
        if operation == 'open':
            tape = Tape.from_values(request['box'], request['period'], request['frames'])
            record = self.store.open(tape_id, tape)
            body = record.status()
        else:
            body = self._run_registered(operation, request, tape_id)
        return {'op': operation, 'id': tape_id, **body}

    def _run_registered(self, operation: str, request: dict, tape_id: str) -> dict:
        record = self.store.get(tape_id)
        tape = record.tape
        if operation == 'images':
            return preview(tape, record.candidates, request['step'])
        if operation == 'leg':
            return inspect_leg(tape, record.candidates, request['step'], request['shift'])
        if operation == 'audit':
            return audit_route(tape, record.candidates, request['shifts'])
        if operation == 'source':
            return describe_source(tape)
        if operation == 'publish':
            offers = offers_from_values(request['offers'], tape)
            if record.edition is None:
                record.commit(issue(tape, record.candidates, offers))
            return record.published().receipt()
        edition = record.published()
        if operation == 'read':
            return edition.receipt()
        if operation == 'compare':
            other_id = label(request['other'], 'comparison tape id')
            other = self.store.get(other_id).published()
            return {'other': other_id, **compare_editions(edition, other, request['start'], request['stop'])}
        if operation == 'profile':
            return phase_profile(edition, request['axis'], request['phases'], request['start'], request['stop'])
        if operation == 'ledger':
            return ledger(edition)
        if operation == 'report':
            return edition.report(label(request['name'], 'report name'))
        if operation == 'flux':
            return flux(edition, request['axis'], request['phase'], request['start'], request['stop'])
        if operation == 'sample':
            return sample(edition, request['step'], request['numerator'], request['denominator'])
        if operation == 'metrics':
            return leg_metrics(edition, request['start'], request['stop'])
        if operation == 'lags':
            return lag_statistics(edition, request['lags'], request['start'], request['stop'])
        if operation == 'intervals':
            return intervals(edition, request['cuts'])
        if operation == 'position':
            return position(edition, request['start'], request['stop'])
        return trace_csv(edition, request['start'], request['stop'])
