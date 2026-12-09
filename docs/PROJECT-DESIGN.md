# Cell Track architecture

AI Infra 与底层算法

## 功能模块

| ID | Responsibility | Contract | Core | Tests |
|---|---|---|---|---|
| M1 | Periodic tape coordinates | Validate exact native cell coordinates and prepare physical image data for each leg | `celltrack/periodic/model.py` `celltrack/periodic/metric.py` `celltrack/periodic/audit.py` `celltrack/periodic/coordinates.py` | `tests/test_periodic.py` |
| M2 | Edition publication and measurement | Commit one actual track and expose the winding, claims, flux and numerical history for its real coordinates | `celltrack/publication/model.py` `celltrack/publication/selection.py` `celltrack/publication/readbacks.py` `celltrack/publication/kinematics.py` `celltrack/publication/compare.py` `celltrack/publication/reporting.py` `celltrack/publication/transport.py` | `tests/test_publication.py` `tests/test_readbacks.py` |
| M3 | Tape registry and live stream | Read framed requests and preserve the source and issued publication under retries and rejected records | `celltrack/console/fields.py` `celltrack/console/store.py` `celltrack/console/workspace.py` `celltrack/console/frames.py` `celltrack/console/wire.py` | `tests/test_workspace.py` `tests/test_endpoint.py` `tests/test_sessions.py` |

The workspace retains immutable source frames with the per-leg image data from M1. It commits the edition from M2 only after the path conforms to that source. Later queries measure that committed edition with explicit frame bounds. The transport preserves exact integer fields, flushes one response per record, and returns structured errors.

## 回归边界

| ID | User-visible behavior | Location | Tests |
|---|---|---|---|
| TRAP-09 | Large endpoint ticks survive JSON and CSV and still support an exact fractional position. | `celltrack/publication/kinematics.py` | `tests/test_sessions.py` |
| TRAP-14 | Conflicting source or report names fail before replacing a tape or issuing a partial edition. | `celltrack/console/store.py` | `tests/test_workspace.py` |
| TRAP-38 | The preview lists every true nearest image per leg, including images several replica cells away in a tilted cell and exact half-period ties at `10^18` ticks. | `celltrack/periodic/metric.py` | `tests/test_periodic.py` `tests/test_sessions.py` |
| TRAP-43 | The committed track uses one nearest image per leg and fulfills as many offer groups as possible, with a stable choice among ties. | `celltrack/publication/selection.py` | `tests/test_publication.py` |
| TRAP-57 | A valid retry reads back the original actual publication even if the retry includes different reports. | `celltrack/console/workspace.py` | `tests/test_workspace.py` `tests/test_sessions.py` |
| TRAP-60 | Splitting a phase query at a boundary frame agrees with the full-window flux, and exact values survive scaling. | `celltrack/publication/readbacks.py` | `tests/test_readbacks.py` `tests/test_sessions.py` |
| TRAP-61 | Flux counts every same-phase periodic plane crossed by the unwrapped edition, with on-plane frames owned by the higher side. | `celltrack/publication/readbacks.py` | `tests/test_readbacks.py` |
