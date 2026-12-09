# Reference proofs (sealed)

One checked Rocq proof per open miniF2F problem, encrypted. They are the
"ground truth" of the ACE paper's labelled setting (Zhang et al.,
arXiv 2510.04618, column "GT labels"): a known-correct answer shown to
the Reflector for a training problem. The paper's experiment is the
reference (Guille, 2026-12-09); what it does, and the adaptations still
open, are in `docs/experiment_plan.md`, section 6, G1.

Tool and full description: `tools/data/reference_proofs.py`.

## Rule (both harnesses)

- **One reader: the Reflector of a listed experiment.** As in the ACE
  paper, the Reflector alone is shown the correct answer. The Generator
  (the solver), the Curator, the book and every other program never
  hold a proof of this store.
- **No agent reads a proof of this store.** No session decrypts a
  sealed file, calls `release`, opens the key folder or a backup of it,
  or keeps a plain copy. On Claude Code a hook refuses these calls
  (`tools/maintenance/reference_guard.py`); on Codex the rule stands
  alone.
- Agents may add proofs (`seal`), and run `verify`, `audit`, `scan`,
  `status` and `backup`: these print verdicts, names and a path, never
  a proof or a key.
- Plain proofs exist only in a session's scratch folder while they are
  written, never in this tree, in `memory/`, a hint, a report or a
  prompt template. `release` writes no file.
- The **check** part (validationX, ladonX) is never released. It says
  which statements are provable, and it is what `scan` looks for in an
  evaluation run.
- After every run, with or without reference proofs: `scan <run
  folder>` must pass.

## How a proof reaches the Reflector

1. Guille authorizes the experiment, and its campaign name is added to
   `EXPERIMENTS.txt`. While the list is empty, `release` refuses
   everything. G1 and V1 of `docs/experiment_plan.md` are the planned
   entries; none is listed yet.
2. The learner of a run inside that campaign calls `release(run folder,
   names)` for the problems it trains on (the paper shows the answer
   on every sample; "only where the Generator failed" is an open
   adaptation). Only sealed,
   proved Fit problems are accepted. The proofs come back in memory.
3. The learner puts each proof into the Reflector's request, in the
   same message as the line `REFLECTOR_MARK` of the tool ("Reference
   proof (ground truth, for the Reflector only):"). No other prompt
   template holds that line, and the proof is passed to no other role.
   What the Reflector writes about the proof goes to the Curator, and
   to the Generator if the learner repeats an attempt with the
   reflection, as in the paper's code. The proof itself does not: the
   paper has no such rule, this is an adaptation (plan, G1).
4. `RELEASES.jsonl` gets one line: date, experiment, run, role
   (`reflector`), problem names.
5. After the run, `scan` reads everything the run sent to a model and
   fails if a released proof is anywhere but in a Reflector's input.

## With the KI-Toolbox

All models are reached through KIT's gateway (`memory/kit-gateway.md`).
What this means for the store:

- Nothing of the store is uploaded. The only thing that leaves
  i34-gpu01 is the body of a model request, built by the program.
- A released proof does leave the machine, inside the Reflector's
  request: it is sent to the gateway and to the model's provider, as
  any prompt is. This is the one disclosure, it is limited to the Fit
  problems named in `RELEASES.jsonl`, and it happens only in a listed
  experiment. Proofs of the Check part are never sent anywhere.
- Every request to the gateway is recorded twice: in the cell's
  `cache.yaml` and as a snapshot of the request body under
  `transport/<cell>/`. `scan` reads both, so it checks what the gateway
  was sent, not what the program meant to send.
- No proof is pasted into the KI-Toolbox web interface, by Guille or by
  an agent: a chat there is recorded nowhere in this project.
- A model behind the gateway has no tool but the ones the program
  defines (Rocq commands, `ReadSkill`), so it cannot fetch a file.

## What is here

| Path | Content |
|---|---|
| `keys/fit.pub.asc`, `keys/check.pub.asc` | public keys; sealing needs nothing else |
| `sealed/fit/<name>.gpg` | 200 problems: trainX, adaptation pool, original 60 |
| `sealed/check/<name>.gpg` | 80 problems: validationX, ladonX |
| `MANIFEST.jsonl` | per problem: part, status, source, statement hash, hash of the encrypted file, date, checker; no proof text |
| `EXPERIMENTS.txt` | the campaigns whose Reflector may be given Fit proofs; empty until Guille authorizes one |
| `RELEASES.jsonl` | every release: date, experiment, run, role, problem names (appears with the first release) |

Status `proved`: a proof accepted by the independent re-check. Status
`false`: the statement is false as written, and the record holds a
refutation accepted by the same checker (from the statement itself as
its only extra assumption, `False` follows). Source `old-run`: found by
an earlier run of this project. Source `session`: written for the store.

The private keys are outside the project, in
`~/.config/omphalos/reference_gnupg/`, without passphrase.

testX, the ACE challenge and the Mathd reserve are not in the store.

## Who is kept out, and how

| Reader | Kept out by |
|---|---|
| The solver (Generator) | Encryption. It reaches the disk only through Rocq commands (`SearchRocq`, `InspectAt`), which can neither decrypt nor load a sealed file. A plain proof file could be run with `Load`, so `release` writes none. |
| The Curator and the book | The learner passes a released proof to the Reflector only. `scan` fails on a released proof in any recorded string without the Reflector's mark. |
| Every run outside a listed experiment | `release` refuses it. `scan` fails on a proof written for the store anywhere outside the run it was released to. |
| Evidence miners and other scripts that glob run folders | The store is no run folder, and its files are not text. |
| Agent sessions (Claude Code, Codex, a Ladon planner) | The rule above and, on Claude Code, the hook. Not by cryptography: a session runs as the same user and could decrypt if it set out to. |

**The hard wall is one command away.** `gpg --homedir
~/.config/omphalos/reference_gnupg --passwd "omphalos reference proofs
(check)"` (and `(fit)`) puts a passphrase on a key; or the key folder
moves to another machine. Every reading command then asks Guille. No
code changes.

## The claim, and its limits

> The reference proofs are stored encrypted. The solver can only send
> Rocq commands and cannot decrypt them. A proof is handed out only to
> the Reflector of a listed experiment, for a problem it trains on,
> and every such release is logged. After every run all
> recorded requests were scanned: no reference proof was found outside
> a Reflector's input of the run it was released to. Agent sessions are
> barred by rule and by a hook.

- `scan` is what backs the fourth sentence. It parses the records and
  looks at each recorded string (a message, a request body, a file of
  text) on its own. Proofs shorter than 60 characters are not searched:
  they cannot be told from chance.
- A proof with source `old-run` is in plain text in that run's output
  and is not secret, and a solver may find it again. Outside a release
  the scan looks only for proofs with source `session`. Inside the run
  a proof was released to, it looks for every released proof; there, a
  hit on an `old-run` proof is examined before it is called a leak (the
  Generator may have found it by itself in a later pass).
- The mark is a convention the learner must keep: one prompt template
  holds it, the Reflector's. The learner's own test asserts this (not
  built yet, as the learner).
- The Reflector may describe a proof in its own words, and that text
  reaches the Curator and the book. This is the setting under test, as
  in the paper. A copy of the whole proof in the Reflector's answer is
  a hit.
- The session that wrote the proofs, and its subagents, saw them. Its
  transcript (under `~/.claude/projects/`) keeps them until Guille seals
  or removes it (`seal-file`).
- `audit` repeats the whole check from the encrypted files.
- The statement files in `miniF2F/` are not corrected. Two are false as
  written (`imo_1987_p6`, `mathd_numbertheory_126`). One holds two
  theorems (`imo_1966_p5`): since 2026-12-09 the independent re-check
  (`experiments/fresh/recheck.py`) cuts the file after the first, the
  problem's own. Notes for the upstream repository:
  `docs/minif2f_statement_defects.md`.

## Backup of the keys

Without the private keys the sealed files cannot be read, and the 52
proofs written for the store exist nowhere else.

- `backup <folder>` exports both keys to
  `<folder>/reference_gnupg-backup-<date>.asc` (mode 600), after
  checking that the copy opens both parts. The folder must be outside
  the project. A copy made on 2026-12-09 is in `~/backups/`.
- i34-gpu01 has one disk. A copy on another machine is Guille's to
  make, from there: `scp i34-gpu01:backups/reference_gnupg-backup-*.asc
  <a private folder>`.
- Restore: `gpg --homedir ~/.config/omphalos/reference_gnupg --import
  <file>` into an empty folder of mode 700, then `audit`.
- The backup is as open as the keys: whoever holds it can read the
  store. The guard treats it like the key folder.

## Commands

From `examples/omphalos`:

```bash
G="python -m tools.maintenance.guarded -m tools.data.reference_proofs"
$G status --names         # counts; false and open problems; experiments
$G verify <working folder>
$G seal <working folder>  # re-check, then encrypt
$G audit                  # decrypt in memory, re-check all
$G scan <run folder>      # fails if a proof is where none may be
$G backup <folder>        # export the keys, outside the project
```

`release` is a function for a learner, not a command.
