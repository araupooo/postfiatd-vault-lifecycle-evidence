# CI Evidence Archive

Repository: https://github.com/araupooo/postfiatd-vault-lifecycle-evidence
Evidence directory: `evidence/2026-12-23-vault-lifecycle/`
Pinned upstream: postfiatorg/postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`

This file archives the GitHub Actions results observed for the evidence pack.
The cited runs executed at commit `c9c0adeb02f06494dc954fde96899bd1fbd82adb`
(main HEAD before this archive file was added). Adding this file creates a
later commit and triggers a further `evidence` run at that final commit; the
runs cited below are the ones inspected for this archive.

## Evidence workflow run (success)

- Workflow: `evidence` (`.github/workflows/ci.yml`)
- Run: #2, run ID 51185236910
- URL: https://github.com/araupooo/postfiatd-vault-lifecycle-evidence/actions/runs/51185236910
- Commit: `c9c0adeb02f06494dc954fde96899bd1fbd82adb`
- Conclusion: Success
- Total duration: 13s; `verify` job: 5s
- Steps (all succeeded): Set up job; Run actions/checkout@v4; Run harness;
  Verify upstream postfiatd pin (fetch + rev-parse HEAD); Verify manifest;
  Tamper detection (one byte must fail verification); Clean-clone check at
  exact commit; Post Run actions/checkout@v4; Complete job.

An earlier `evidence` run #1 at commit `ccca8c1` also concluded Success (10s).

Ordering note: in `ci.yml` the manifest verification step runs after the
harness step. The harness writes only `harness-output.json` at the repository
root; it does not regenerate or modify any file under
`evidence/2026-12-23-vault-lifecycle/`, so the manifest check verifies the
committed evidence files exactly as checked out. The clean-clone step then
re-clones the repository, checks out the exact run commit, reruns the
harness, and re-verifies the manifest inside the clone.

## Tamper-abort workflow run (expected failure)

- Workflow: `tamper-abort-expected-failure` (`.github/workflows/tamper-abort.yml`),
  manually dispatched from main
- Run: #1, run ID 51185577756
- URL: https://github.com/araupooo/postfiatd-vault-lifecycle-evidence/actions/runs/51185577756
- Conclusion: Failure (expected)
- Total duration: 14s; `tamper-abort` job: 4s
- Failing step: "Tamper one byte then verify manifest (expected to FAIL)"
- Log lines observed:

```
Running sha256sum -c MANIFEST.sha256 on tampered copy; nonzero exit expected
REPORT.md: FAILED
INDEX.md: OK
harness/model.py: OK
scripts/verify-upstream-pin.sh: OK
sha256sum: WARNING: 1 computed checksum did NOT match
logs/harness.json: OK
logs/harness.log: OK
clean-clone-transcript.txt: OK
Error: Process completed with exit code 1.
```

## Mutation details

The tamper step copies `evidence/2026-12-23-vault-lifecycle/` and appends one
byte (`X`, 0x58) to the copy's `REPORT.md`, then runs
`sha256sum -c MANIFEST.sha256` in the copy.

- `REPORT.md` committed size: 23626 bytes; tampered size: 23627 bytes.
- Expected SHA-256 (from `MANIFEST.sha256`):
  `daff066e971bdff2b58fe6730f9a26f725ad92c0cf5768fe6cd7b88470e4266c`
- Altered SHA-256 (one appended byte):
  `2f03558cd94608eddb7c07443ce712eed657ba4b17d56bf4b0e4f233f7616673`
- Result: `REPORT.md: FAILED`, the other six manifest entries OK,
  `sha256sum` exit code 1, workflow conclusion Failure.

## Harness result

- Harness: `evidence/2026-12-23-vault-lifecycle/harness/model.py`
- Result: 38/38 cases passed, `overall_pass: true`
- Constants digest:
  `2afe241b00cca2a3d32d80f0e817ab445a7f6b7ec0e93cf5107687e3cc58c368`
- Unedited outputs: `evidence/2026-12-23-vault-lifecycle/logs/harness.json`,
  `evidence/2026-12-23-vault-lifecycle/logs/harness.log`
