# Third operational revision

Guille explicitly approved “Apply the tested third repair and continue
(Recommended)” on October 1. The original registration remains unchanged;
`operational-extension.json` binds one additional revision to the original
study, second revision, stopped evidence and original deadline.

The [reviewed proposal](../offline-timeout-repair/README.md), patch and
verification remain preserved as they stood before approval. Its three
production source files were copied exactly into the host. The full isolated
suite passed 393 distinct Ladon tests and twelve Rocq lifecycle tests plus
strict scoped static checks. After application, all 22 recovery regressions
and static checks passed again against the production package. The permanent
fixture copies only revisions 1 and 2 so future live progress cannot alter
its stopped-state history.

Revision 3 registered successfully. Sources, stopped evidence, verification
and the amendment hash are preserved in
`experiments/campaigns/ladon_v2/night-20261001/operational-revisions/03`.
The same tmux campaign restarted at 15:22 UTC, driver PID 574528. The failed
control remains consumed; only the three exact collateral prefixes and 184
unstarted cells may continue. The 240-cell schedule, four workers, quota
thresholds, 23:00 Berlin live deadline and midnight reporting deadline remain.
No fourth host revision is authorized.

All three live continuations matched their saved boundaries (9/48, 6/33
and 3/18 responses/progress events) before any new model call. They then
completed with independently certified proofs, at 14, 12 and 20 total
responses. Total original-plus-continuation elapsed times were 189.669454,
158.602724 and 269.739664 seconds. See live-continuations.json.

Registration output is in registration.log. verification.json records the
full-suite source identity and the additional application checks. The
original audit found 110/112 exact completed trajectories; both unsolved
fresh-prover mismatches remain failures. The final campaign audit must cover
all subsequently completed attempts as well.
