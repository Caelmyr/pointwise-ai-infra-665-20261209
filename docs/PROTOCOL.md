# Terminal protocol

An `id` names a tape within the current process. Replies include `op` and `id` for a tape request. A failed request returns `error` and `detail`, plus physical line and byte counts. Blank lines are skipped. The maximum record size is 65,536 bytes including the newline. A session holds up to 128 tapes.

| Operation | Additional fields | Response |
|---|---|---|
| `open` | `id`, `box`, `period`, `frames` | Cell and frame count. Reopening identical samples reads status. |
| `source` | `id` | Original wrapped frames and cell. |
| `images` | `id`, `step` | All nearest image shifts by exact Euclidean distance and their distance measure. |
| `leg` | `id`, `step`, `shift` | One submitted image with exact displacement, distance and status. |
| `audit` | `id`, `shifts` | Trial path from one image shift per leg, with flagged noncandidate legs. |
| `publish` | `id`, `offers` | Actual unwrapped points, winding and issued report names. The track uses a nearest image per leg and fulfills as many offer groups as possible. |
| `read` | `id` | Current immutable edition receipt. |
| `report` | `id`, `name` | Requested winding and actual status of an original offer. |
| `ledger` | `id` | Issued and unmet offers from the original publication. |
| `flux` | `id`, `axis`, `phase`, `start`, `stop` | Per-leg signed counts across every same-phase periodic plane met by the unwrapped track, total and separate directional counts. |
| `profile` | `id`, `axis`, `phases`, `start`, `stop` | Flux from the same edition for up to 24 distinct phase planes. |
| `csv` | `id`, `start`, `stop` | Exact native coordinates and image indices in CSV. |
| `position` | `id`, `start`, `stop` | Native coordinates, Cartesian numerators and cell-image indices. |
| `sample` | `id`, `step`, `numerator`, `denominator` | Exact interpolated position at the given fraction of one leg. |
| `metrics` | `id`, `start`, `stop` | Per-leg displacements and squared distances and net displacement. |
| `lags` | `id`, `lags`, `start`, `stop` | Exact mean displacement, mean square and covariance at up to 24 lags. |
| `intervals` | `id`, `cuts` | Net displacements and image shifts for adjacent intervals between cuts. |
| `compare` | `id`, `other`, `start`, `stop` | Changed samples, jumps, winding and claims across editions of identical original samples. |
| `catalog` | optional `after`, `limit` | Sorted tape status with a cursor, at most 32 rows per page. |

Every `offers` row contains `name` and an integer pair `winding`. There may be up to 96 distinct names, each no longer than 96 UTF-8 bytes. An existing edition is returned when the same tape receives another valid publication request. Use a different tape identifier when comparing separate editions made from the same source.
