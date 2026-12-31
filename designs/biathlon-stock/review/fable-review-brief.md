# Brief for the Fable design review

**Finished.** The review is in `fable-review-findings.md`. This brief is kept as the record of what was asked. The
`fusion/` folder and `views-ob3/` it names have since been removed, so don't run it again as written.

## Your job

Review the whole biathlon stock design against `design-constraints.md` (same folder) and return **ranked findings
only**. You do not change the design. Darren approves fixes; they then go into one batched rebuild by another thread.

**Do not:** edit `stock_build/`, `params.py`, `invariants.yaml` or any model file; run Fusion or the Fusion MCP;
rebuild; push geometry changes. Rebuilds cost credits and are out of scope.

**You may:** read the repo and project files; run the offline tools on existing exports (`invariants.py`,
`compare_exports.py`, `pytest`, `make_param_table.py --check` if present, trimesh/manifold3d scripts of your own in a
scratch folder); evaluate `params.py` expressions; look at the rendered views.

## What to read, in this order

1. `designs/biathlon-stock/review/design-constraints.md`: the constraint set, with IDs. Section 10 lists known
   source conflicts; confirm or dismiss each, don't re-report them as new.
2. `designs/biathlon-stock/fusion/HANDOFF.md`, then `README.md` §10, §11, §12 to §21.
3. `fusion/stock_build/params.py` (every parameter and every `chk_*`) and the part modules, `option_b.py` last.
4. `fusion/invariants.yaml` and the newest `out/invariants-*.md`.
5. Exports: `exports/r63/` (per-part design, Option B off) and `exports/ob3/` (Option B). Views: `views-r63/`,
   `views-ob3/`. Build logs: `fusion/build_r63.log`, `fusion/build_ob3.log`.
6. `PARTS.md`; project files `research/ibu-stock-rules.md`, `design/scan-1827f/scan-vs-design.md`,
   `design/print-strength-options/`.

Branch: `claude/option-b-halves` (PR #49), which includes PR #48. Precedence: HANDOFF and the newest dated Darren
decision beat older text, including the project instructions.

## What to check

1. **Compliance.** Every Hard constraint in §1 to §8, measured on the exported bodies where possible, not only on the
   `chk_*` values. Run `python3 invariants.py --export ../exports/ob3` and report what fails. Start with C-1 and C-2.
2. **Fixed interfaces.** Nothing in §2 moved or was enlarged, in both r63 and ob3 (`compare_exports.py` where useful).
3. **Structure.** For the loads in JNT-7: thinnest webs, wall round tubes, nut pockets and cross bolts, tube
   engagement each side of each joint, how the halves' bond and the short Option B front key share the load, and
   −30 °C behaviour of PAHT-CF and epoxy. Hand calculations are fine; say what you assumed.
4. **Printability.** Each half and part: fits the H2S, which face goes down, unsupported overhangs and bridges on the
   outside faces, thin features at 0.6 nozzle, holes that need teardrops.
5. **Hardware.** Every bought part is in PARTS.md with a catalogue size and whole-mm cut length, recessed, reachable
   with a standard key once assembled, with enough thread engagement.
6. **Fit and function.** Athlete-fitted values flow from the fit record only through the parameters in §3; the
   form v2 letter mapping (C-13); the stock still works for prone, standing, carrying on the harness, mag changes,
   bolt operation and the sling.
7. **Re-fit robustness.** Re-evaluate the `chk_*` rows (expressions only, no Fusion) for a smaller and a larger
   athlete, e.g. all fitted lengths at 90 % and 110 % of Darren's. Report which checks go negative.
8. **Consistency.** README, HANDOFF, PARTS.md, params comments and invariants agree with the model.

## What a finding must contain

Return one Markdown file, `designs/biathlon-stock/review/fable-review-findings.md`, committed on a new branch from
`claude/option-b-halves`, plus a draft PR. Findings sorted by rank:

| Field | Content |
|---|---|
| Rank / severity | **S1** breaks IBU or a fixed interface, or is unsafe; **S2** breaks another Hard constraint or will likely fail in use; **S3** Soft constraint, printability or cost; **S4** documentation only |
| Constraint | ID from `design-constraints.md`, or "new" with a proposed ID and wording |
| Evidence | file and parameter, measured value vs required, export or view, how you measured |
| Proposed fix | the parameter or module change, as small as possible; never a hand edit of the Fusion timeline |
| Side effects | what else the fix moves, which invariants must change, which parts rebuild |
| Fit for purpose | confirm the fix keeps every Hard constraint and the "Decided, do not revert" list |
| Confidence | high / medium / low |

End with: a one-paragraph verdict (is the design fit for purpose as it stands), the list of fixes you recommend for
the batched rebuild in order, and any constraint you think is wrong or missing (as a separate list, not as findings).

## Limits

- Do not propose reverting anything on the HANDOFF "Decided" list. If you think one is wrong, put it in the
  "constraint may be wrong" list with your reason, for Darren to decide.
- Don't restyle. Styling findings only where STY-2 (matched joints) is broken.
- Keep the findings file under about 30 findings; merge duplicates. Post a short summary with the PR link.
