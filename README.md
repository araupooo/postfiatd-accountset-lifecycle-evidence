# Postfiatd AccountSet lifecycle evidence pack

AccountSet set/clear flags and field updates: legacy tf pairs
and asf values, flag conflicts, feature-gated flags,
master-key disable guards, deposit-auth, default-ripple,
require-destination-tag, require-auth, disallow-incoming
flags, domain, email hash, message key, transfer rate, tick
size, NFToken minter, wallet locator bounds and clearing
semantics, ledger entry interaction, generic transactor
order, account-delete interaction, signer/regular-key
interaction, exact result codes and branch order, and
negative cases, at a pinned commit.
Evidence: `evidence/2026-12-24-accountset/`
(REPORT.md, INDEX.md, harness/model.py,
scripts/verify-upstream-pin.sh, unedited logs, MANIFEST.sha256,
transcript archived in repo; the genuine clean-clone check
runs in CI at the final commit). CI: harness, upstream pin,
manifest, tamper detection, clean clone; separate
tamper-abort expected-failure workflow.
`ci-evidence.md` at the repository root archives the completed
CI run evidence: run IDs, conclusions, and the tamper-abort
expected-failure result, including the final-commit run.
