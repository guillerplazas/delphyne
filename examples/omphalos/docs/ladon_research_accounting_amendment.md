# Continuation after one unpriced research request

Status: **approved by Guille, 2026-09-28**: “you have as much session usage
as you want continue”. This approves carrying the identified unknown research
cost forward and continuing the original bounded study. It does not reset any
consumed cell or add proposals.

The repaired study completed all twelve qualification cells, with ten
kernel-certified proofs, six of six easy proofs and twelve exact replays.
Its 135 solver requests have complete receipts. Five research proposals
completed. The sixth, `h143_p2`, stopped after 180 seconds with only 2,077
visible bytes. Cancellation was acknowledged and the turn was interrupted;
no usage update arrived during the additional 60-second settlement window.
The local thread/history databases contain no persisted record of this
ephemeral thread, and a read-only `thread/read` returned “thread not loaded”.
Neither the event stream nor the thread's diagnostic logs contains a final
receipt. The upstream reason for the stream stopping remains unknown.

The logical study has **145 admissions, 144 known receipts and one unknown**.
Known normalized usage is **$3.42429948**; API cash charges are zero. The
earlier diagnostic also retains its separate unknown usage. The inherited
parent ledger is already included and must not be added again.

## Registered continuation

1. Preserve the stopped registration, all receipts and failed gate results.
   Seal the archive before making a separately registered continuation.
2. Carry all twelve completed qualification cells and all six consumed
   research opportunities forward. Never regenerate the failed sixth proposal.
3. Carry that exact researcher admission as unknown preparation usage. Its
   consumed opportunity and request count remain charged against the original
   allowance. Do not estimate its tokens or cost, set it to zero, or retry it.
4. Recheck the five saved proposals with the repaired sandbox and real
   Delphyne rendering path. Candidate edits remain byte-identical. The empty
   mount points and the rendering call were harness defects, so earlier gate
   results cannot establish that the proposals were invalid.
5. Issue only the two unstarted #146 proposals. Run the original shared-control
   training screen and conditional validation, with at most two finalists from
   different hints. The failed sixth slot yields no candidate; its allowance
   cannot fund another draw. Original cell, decision and scoring limits apply.
6. Keep complete receipts mandatory for every benchmark comparison and every
   new admission. Another unknown receipt stops expansion for reconciliation.
   This exception applies only to the identified historical research
   admission, never to a missing solver measurement or unbounded new work.

The failed admission is
`c84033997754995c93d572dbc7a32be777d74fd233c1f86ef4f643822216bd43:0:0`
in `research-continuation-20260928-r2/candidates/h143_p2`.

## Interpretation and alternative

Complete paired benchmark panels can still measure solver cost and coverage.
Research yield must include one failed/censored proposal and two initially
unstarted opportunities. Full discovery cost and full-pipeline break-even
remain unknown; they cannot support point estimates or a claim of end-to-end
economic improvement. Backend, model, isolation, proof checking and closed
data rules stay as registered. There is no API fallback or default promotion.

The exception supersedes the original cross-study stop for this one request.
All its accounting remains unknown. Both harnesses use:

```sh
python -m ladon.v2 resume-research research-continuation-20260928-r3
```

The new registration copies the sealed parent ledger once, preserves its
historical research identities, and rekeys only the carried qualification
reservation to the new host source. Candidate edits remain identical; their
gates run on the repaired host. The completed fixed #64 microbenchmark is
reused with file hashes and source/corpus compatibility checks. Original
receipts, prior gates and prior candidate records remain preserved.
