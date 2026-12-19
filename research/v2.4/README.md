# V2.4 research register

This directory records the V2.3 starting point and the progress of the V2.4
evidence review. The initial register is generated from `facilities.json`,
`locations.js` and `audit.json`:

```sh
python3 research/v2.4/generate-baseline.py
```

The generator refreshes the baseline and review registers from the current
checkout. It marks every facility, project and ANFF institutional hub
`Pending`; existing V2.3 specifications and source readings are not counted as
V2.4 research. Update a review status only after recording the official
evidence and the scope it supports. Keep unavailable or contradictory
information unresolved rather than inferring a capability.

`source-register.json` reports automated source readings separately from
manual verification. A successful fetch does not confirm that an instrument
is currently configured, operating or available to external users. Record
additional findings and their evidence in the corresponding review files.
