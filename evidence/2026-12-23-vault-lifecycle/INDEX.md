# Index — 2026-12-23 single-asset vault lifecycle

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Every claim in REPORT.md maps to a pinned citation or a harness case.
Literal-table cases are self-consistency guards labelled
documented-only; citations are source truth for those values
(`harness/model.py`, output in `logs/harness.json` / `logs/harness.log`).
VaultCreate.cpp, VaultSet.cpp, VaultDelete.cpp, VaultDeposit.cpp,
VaultWithdraw.cpp, VaultClawback.cpp, Transactor.h/.cpp,
MPTokenIssuanceCreate.cpp = `src/xrpld/app/tx/detail/<name>`;
View.cpp = `src/libxrpl/ledger/View.cpp`; View.h =
`include/xrpl/ledger/View.h`; CredentialHelpers.cpp =
`src/libxrpl/ledger/CredentialHelpers.cpp`; Indexes.cpp =
`src/libxrpl/protocol/Indexes.cpp`; Protocol.h, TER.h, TxFlags.h,
LedgerFormats.h, Fees.h = `include/xrpl/protocol/<name>`;
Number.h = `include/xrpl/basics/Number.h`; transactions.macro,
ledger_entries.macro, features.macro =
`include/xrpl/protocol/detail/<name>`.

| Claim | Source / case | Label |
|---|---|---|
| Six tx types 65-70, delegatable, featureSingleAssetVault, fields (S1) | transactions.macro:853-940 (transcribed literals) | documented-only |
| Ledger entry ltVAULT 0x0084, soeDEFAULT totals/loss/scale (S1) | ledger_entries.macro:494-513; bounds_and_type_constants | documented-only |
| Type-feature temDISABLED before extra/preflight (S1) | Transactor.h:410-435; amendment_gate_and_preflight_order | verified |
| tec result does not commit doApply state (S1) | Transactor.cpp:1263-1280, context reset 1345-1353, hard-fail definition applySteps.h:48-51; deposit_apply_precision_loss_and_limit | verified |
| Create extra features MPTokensV1 + domain PD (S2) | VaultCreate.cpp:39-50; amendment_gate_and_preflight_order | verified |
| Create flag mask and flag values (S2) | TxFlags.h:270-273; VaultCreate.cpp:52-56; flag_values | documented-only |
| Create preflight order and bounds 256/1/1024/18 (S2) | VaultCreate.cpp:59-103; Protocol.h:254,261,264,267,271; create_preflight_order_and_bounds | verified |
| Create preclaim canAddHolding/pseudo/frozen/domain/collision order (S2) | VaultCreate.cpp:106-142; View.cpp:1274-1306; create_preclaim_order | verified |
| Pseudo-account 256 attempts, seq 0, flags (S2) | View.cpp:1152-1168,1221-1272; LedgerFormats.h:130-136; pseudo_account_attempts_and_flags | verified (attempts modelled; flags/seq documented-only literals, hashing documented-only) |
| Vault keylet namespace V, owner+sequence (S2) | Indexes.cpp:98,572-575 | documented-only |
| Create owner +2 reserve, dir full (S2) | VaultCreate.cpp:145-176; Fees.h:49-53; create_apply_reserve_owner_count | verified |
| Share issuance flags/scale, sequence 1, no reserve check inside (S2) | VaultCreate.cpp:178-207; MPTokenIssuanceCreate.cpp:100-159; create_apply_share_flags_and_scale | verified |
| Zero scale stored absent vault + issuance (S2) | VaultCreate.cpp:228-229; ledger_entries.macro:494-513; create_apply_share_flags_and_scale | verified |
| Owner share MPToken reserve stricter than +2 check (S2) | VaultCreate.cpp:232-251; View.cpp:1583-1600; create_apply_reserve_owner_count | verified |
| Deposit conversion truncate, zero-total scale rate (S3) | View.cpp:3573-3628; conversion_first_deposit_scale, conversion_deposit_truncate_and_taken | verified |
| Withdraw conversion loss-adjusted, round nearest even (S3) | View.cpp:3630-3682; View.h:1170-1185; Number.h:327,415-416; conversion_withdraw_round_nearest, conversion_withdraw_loss_socialization | verified |
| Conversion overflow tecPATH_DRY (S3) | VaultDeposit.cpp:243-254; VaultWithdraw.cpp:175-188; VaultClawback.cpp:328-342 | documented-only |
| Deposit preflight zero ID / bad amount (S4) | VaultDeposit.cpp:38-50; deposit_preflight | verified |
| Deposit preclaim order incl. private domain, expired suppressed (S4) | VaultDeposit.cpp:53-149; CredentialHelpers.cpp:196-235; deposit_preclaim_order | verified |
| canTransfer MPT/IOU rules (S4) | View.cpp:3358-3410; can_transfer_rules | verified |
| Deposit doApply auth, precision loss, limit, fee waiver (S4) | VaultDeposit.cpp:152-311; deposit_apply_precision_loss_and_limit, deposit_apply_taken_less_than_offered | verified (enforceMPTokenAuthorization detail documented-only) |
| Withdraw preflight (S5) | VaultWithdraw.cpp:35-55; withdraw_preflight | verified |
| Withdraw preclaim order, policy, weak/strong auth, frozen (S5) | VaultWithdraw.cpp:58-112; withdraw_preclaim_order | verified (canWithdraw detail documented-only) |
| Private status not checked on withdraw (S5) | VaultWithdraw.cpp:131-134 | documented-only |
| Withdraw doApply sufficiency, available vs total, MPToken removal (S5) | VaultWithdraw.cpp:115-276; withdraw_apply_fixed_assets_and_shares, withdraw_available_below_total | verified |
| Set extra features and preflight no-op rejection (S6) | VaultSet.cpp:35-80; set_extra_and_preflight | verified |
| Set preclaim owner/private/domain (S6) | VaultSet.cpp:83-135; set_preclaim_domain_rules | verified |
| Set apply data/maximum/domain clear, policy immutable (S6) | VaultSet.cpp:138-202; transactions.macro:871-883; set_apply_mutable_fields | verified |
| Delete preclaim order, loss not checked (S7) | VaultDelete.cpp:45-97; delete_preflight_and_preclaim_order | verified |
| Delete apply owner counts -2/-1, pseudo cleanup (S7) | VaultDelete.cpp:100-234; delete_apply_owner_counts | verified |
| Clawback preflight, zero means all (S8) | VaultClawback.cpp:37-58; clawback_preflight | verified |
| Clawback default amount by submitter, ambiguous case (S8) | VaultClawback.cpp:62-76,104-111; clawback_preclaim_asset_issuer | verified |
| Clawback share-burn preclaim (S8) | VaultClawback.cpp:113-160; clawback_preclaim_share_burn | verified |
| Clawback asset-issuer preclaim flags (S8) | VaultClawback.cpp:162-246; clawback_preclaim_asset_issuer | verified |
| Clawback fixed-amount cap to available, truncated shares (S8) | VaultClawback.cpp:295-326; clawback_apply_cap_to_available, clawback_apply_all_and_partial | verified |
| Clawback zero-amount not capped, available can go negative (S8) | VaultClawback.cpp:260-275,407-408; clawback_zero_amount_not_capped_to_available | verified |
| Clawback missing share/asset issuance, native ambiguity exception (S8) | VaultClawback.cpp:91-98,103-111,196-197; clawback_preclaim_asset_issuer | verified |
| Clawback doApply precision loss and state (S8) | VaultClawback.cpp:345-486; clawback_apply_precision_and_owner_burn | verified (holder-exceed transfer failure documented-only) |
| requireAuth recursion/domain/pseudo, IOU tecNO_LINE (S9) | View.cpp:3129-3255; require_auth_and_domain_inputs | verified (detail documented-only) |
| Freeze code split tecFROZEN vs tecLOCKED (S9) | View.h:181-203; View.cpp:249-309; deposit_preclaim_order, withdraw_preclaim_order | verified |
| Lifecycle create-deposit-withdraw-delete (S2-S7) | lifecycle_create_deposit_withdraw_delete | modelled |
| Loss then withdraw/deposit asymmetry (S3-S5) | lifecycle_loss_then_new_deposit | modelled |
| Exact result code values | TER.h:87-114,214-228,292-363; exact_result_codes | documented-only |
| Constants digest integrity guard | harness/model.py CONSTANTS; constants_canonical_sha256_full | documented-only |
