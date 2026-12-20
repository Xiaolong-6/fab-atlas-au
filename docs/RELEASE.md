# Fab Atlas Australia V2.8.2

- Remove the repeatedly rewritten full audit JSON from the active Git tree. Pin the exact monitoring snapshot using a small SHA-256 manifest and a lossless gzip Release archive.
- Restore before all monitoring, CI, browser, deployment and bot-issue consumers; archive only after verification, then verify the uploaded bytes before advancing the manifest.
- Keep the existing source readings, retry state, review queue, rolling 52-run history and public audit JSON unchanged. Archived complete snapshots remain recoverable after their runs age out of the live window.
- Preserve all historical Git commits; no history rewrite or force-push. Prior Git objects remain in full clones. Future audit snapshot growth is outside Git.
- No changes to the 45 documented physical Fab groups, 95 directory records, financing event identities, or scope.

See [storage and recovery](MAINTENANCE.md#monitoring-snapshot-storage).
