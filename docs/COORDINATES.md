# Coordinates and units

`box` stores `[width, shear, height]`, giving basis vectors `(width, 0)` and `(shear, height)`. Width and height are integers from 1 through 64. Shear has either sign and its magnitude can be as large as width. `period` is a positive integer as large as `10^18`. Each original frame holds two integer chart coordinates between zero and `period - 1`. The first and final frames agree. A tape has 2 to 65 frames.

The Cartesian numerator for chart ticks `(u, v)` is `(width*u + shear*v, height*v)`. Cartesian positions and differences divide that numerator by `period`. Squared distances divide the sum of squares of the numerator components by `period²`. `sample` and `lags` use reduced rational strings such as `-3/7` for exact derived quantities.

A frame interval uses both its stated endpoints and covers the legs starting at `start` through `stop - 1`. Frame zero anchors a published path in the supplied primary cell. A published point may leave the primary cell, and its image indices describe the full displacement by repeated basis vectors. The final image indices comprise the winding of a closed tape.

The plane named by a chart axis and phase repeats in each cell. A point exactly on the plane belongs to the side with the greater coordinate. This convention gives opposite signs for reversing a leg and preserves the total when a query is split at a recorded frame. Directional subtotals count visits in each direction separately.
