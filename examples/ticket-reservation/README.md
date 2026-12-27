# Ticket reservation allocation: a bounded fictional ledger

This is the BUILD-06 submission (issue #730). It is one original native Crust
program plus the evidence around it: a proof of its rules, four broken variants
the prover must refuse, and an independent integer reference that is compared
against a pinned expected-results file.

Everything here is fictional and local. No funds, wallets, keys, signing,
broadcasts, live APIs or deployment.

## The question this program answers

A reservation ledger is easy to write for the happy path and easy to get wrong
after cancellations. The failure that matters is quiet: a seat freed by a
cancellation gets allocated twice, or the venue shrinks below what it already
sold, and the count still looks plausible.

The program makes the accounting checkable. Seats are either `held` (waiting
for payment) or `confirmed`, and the rule `always held + confirmed <= capacity`
holds for every event after every instruction. That is the same statement as
`allocated + available = capacity` with `available` never negative. A cancelled
seat becomes available again and can be reallocated; a confirmed seat cannot be
sold twice because nothing can push `held + confirmed` past `capacity`.

## Files

| Path | What it is |
| --- | --- |
| `examples/programs/ticket_reservation.crust` | the program: `open`, `hold`, `release_hold`, `confirm`, `cancel`, `resize` |
| `examples/ticket-reservation/broken_*.crust` | four variants, each breaking one mechanism and keeping the stated rules |
| `examples/ticket-reservation/reference/ticket_ref.py` | independent integer reference; imports nothing from Crust |
| `examples/ticket-reservation/cases.json` | 12 named synthetic cases |
| `examples/ticket-reservation/expected_results.json` | pinned expected results for those cases and the sweep |
| `examples/ticket-reservation/replay.py` | replays the cases against the reference and byte-compares with the pinned file |

The variants are declared in `tools/negative-tests.json` under the case name
`ticket-reservation`, so the repository's own harness runs them.

## Pinned versions

| Item | Value |
| --- | --- |
| Crust | 0.1.0 |
| compiler SHA-256 | `b1eef74c507092b239e5efc691868be360a9d2f5381a7f3ec807530655e41583` |
| z3-solver | 5.5.0 |
| Python | 3.10.12 |
| baseline commit | `70fd5bed31f9faa9b7d02841d9aa6c6352d3132b` |

Install the pinned solver once:

```sh
python3 -m pip install --only-binary=:all: --require-hashes -r native/requirements-install.lock
```

## Reproduce

```sh
./crust check examples/programs/ticket_reservation.crust
./crust program examples/programs/ticket_reservation.crust --out-dir build
python3 tools/negative_tests.py --case ticket-reservation
python3 examples/ticket-reservation/replay.py --check
```

Observed, at the pins above:

- `crust check`: `ok`
- `crust program`: `PROVED. 24 of 24 rules, 2688 bytes`
- `negative_tests.py --case ticket-reservation`: `OK`, all four variants refused
- `replay.py --check`: `all 12 cases and the 125-sequence sweep match the pinned results`

## What is proved

Twenty-four rules, listed by `crust program`:

- `the compiled bytes do what the source says`
- `open`: `held == 0`, `confirmed == 0`, and the capacity rule
- `hold`, `release_hold`, `confirm`, `cancel`: the per-instruction `ensure`
  rules, `always held + confirmed <= capacity`, and `always owner == old(owner)`
- `resize`: `capacity == new_capacity`, `held` and `confirmed` unchanged, the
  capacity rule, and the owner rule

`.so` size 2688 bytes, SHA-256
`ff403ee04a8a55eaebe8f1edda470d28d048658bbe3071b7c93fd6ebca605810`.

## Refusals

Each case in `cases.json` names a step and the refusal the reference expects.
`replay.py` also checks, for every step of every case and of the sweep, that a
refusal left the recorded state byte-identical and that the invariant still
held. The named refusals:

| Case | Expected |
| --- | --- |
| zero capacity | `hold:exceeds_available` |
| hold to capacity, then confirm, then hold again | `hold:exceeds_available` |
| hold one over available | `hold:exceeds_available` |
| hold after seats are confirmed | `hold:exceeds_available` |
| cancel then reallocate | accepted, then `hold` accepted again |
| cancel more than confirmed | `cancel:exceeds_confirmed` |
| release more than held | `release_hold:exceeds_held` |
| confirm more than held | `confirm:exceeds_held` |
| zero counts on all four quantity instructions | `*:zero_count` |
| resize by the wrong signer | `resize:not_owner` |
| shrink below allocated | `resize:below_sold`, then a larger capacity accepted |

## Bounded sweep

`replay.py --check` also runs every 3-step sequence over a five-operation
alphabet on a fresh capacity-5 event: 125 sequences, 375 steps, 172 accepted
and 203 refused, with the invariant checked after every step. The totals are
pinned in `expected_results.json`, so a change in behaviour fails the check.

## Negative controls

Each variant keeps the stated rules and breaks one mechanism:

| Variant | Broken mechanism | First rule the prover reports |
| --- | --- | --- |
| `broken_hold_ignores_confirmed.crust` | `hold` counts only held seats | `hold: always held + confirmed <= capacity` |
| `broken_confirm_keeps_hold.crust` | `confirm` never releases the hold | `confirm: ensure event.held == old(event.held) - count` |
| `broken_resize_below_sold.crust` | `resize` may shrink below allocated | `resize: always held + confirmed <= capacity` |
| `broken_hold_double_books.crust` | `hold` books each seat twice | `hold: ensure event.confirmed == old(event.confirmed)` |

## Four-stage status

| Stage | Status |
| --- | --- |
| compile and check | run, `ok` |
| prove (Z3) | run, 24 of 24 rules proved |
| runtime replay | not run |
| deployment | not run |

## Limits, stated plainly

- The proof is about the compiled bytes against the meaning of the source and
  the rules written in it. A rule nobody wrote is not checked.
- The owner check is a `require`, not a proved rule. Removing it from `resize`
  still proves, because `always owner == old(owner)` holds whether or not the
  caller is the owner. Treat authorization here as asserted, not proved.
- The explicit bounds in `release_hold`, `confirm` and `cancel` are not load
  bearing for the invariant: checked `u64` subtraction already refuses the
  underflow, and variants without those `require`s still prove. They fix the
  refusal reason, not the safety property. This was tested, not assumed.
- No runtime replay, no LiteSVM run and no deployment. Nothing here says
  anything about a live venue, real tickets or fees.
- The reference model is a second implementation of the same reading of the
  rules. Agreement between the two shows the cases behave as both expect; it is
  not an independent proof of the rules.

## Disclosure

AI assistance was used to write and test the code and this note. Every command
and output quoted above was actually run at the pins listed; the limits section
records what was not run. Commits carry a DCO `Signed-off-by` line.
