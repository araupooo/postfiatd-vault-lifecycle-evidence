# Postfiatd single-asset vault lifecycle evidence pack

VaultCreate (asset types, share MPToken issuance, withdrawal
policy, data/metadata limits, domain gating, reserve/owner-count,
pseudo-account derivation), VaultDeposit and VaultWithdraw
(share conversion arithmetic and rounding, first deposit, loss
socialization, authorization, freeze/lock checks), VaultSet
(mutable fields, domain change, no-op rejection), VaultDelete
(empty-vault preconditions, cleanup, owner-count release), and
VaultClawback (issuer asset clawback with available-asset cap,
owner share burn), with negative cases and exact result codes and
branch order, at a pinned commit.
Evidence: `evidence/2026-12-23-vault-lifecycle/` (REPORT.md,
INDEX.md, harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, local-copy transcript; the genuine
clean-clone check runs in CI, not in that transcript). CI:
harness, upstream pin, manifest, tamper detection, clean clone;
separate tamper-abort expected-failure workflow.
`ci-evidence.md` at the repository root is a placeholder in this
initial pack: it claims no run IDs or conclusions, and is
completed with the archived CI run evidence (run IDs,
conclusions, key step output, including a run at the final
submitted commit) only after the CI runs complete on the
published repository.
