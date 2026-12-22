# Postfiatd single-asset vault lifecycle evidence

Pinned commit: `0085a1ff885d6a446369cf73a4430f75af22be55`
(postfiatorg/postfiatd). Every line citation below was verified with
`grep -n` / direct reads on a local checkout at that pin
(`git rev-parse HEAD` equal to the pin). Labels: **[FAKTA]** =
citation plus harness case (verified); **[ESTIMASI]** = modelled
branch order or state transition reproduced in `harness/model.py`,
or a transcribed literal (documented-only); **[ANALISIS]** =
interpretation, not established by this pack. Literal-table cases
(`bounds_and_type_constants`, `flag_values`, `exact_result_codes`)
compare transcribed literals against literals: self-consistency
guards only, labelled **[ESTIMASI]** documented-only, with the
citations as source truth. The constants digest case is an
integrity guard over the transcribed table, not source
verification. Where a case element is an input assumption
(account/object existence, balances, reserve settings, directory
success, amendment booleans, credential/domain validity,
freeze/auth state), that is stated at the claim.

Limits, stated plainly: no live node was run, no transaction was
signed or applied, no RPC was called, and no ledger was observed.
Live behaviour, amendment state, configured reserve/fee settings,
and actual account, vault, issuance, balance and directory state
are unproven. At the pin, `featureSingleAssetVault`
(features.macro:52), `featurePermissionedDomains`
(features.macro:59) and `featureMPTokensV1` (features.macro:64)
are declared `Supported::yes, VoteBehavior::DefaultNo`; what any
running network has enabled is unproven, so every statement below
is conditional on those booleans, which the harness takes as
inputs. The harness is a synthetic Python-stdlib model over the
cited rules, using exact rationals for amounts; it does not
reproduce signature cryptography, STObject serialization, keylet
hashing, credential cryptography, the path/DEX engine, lending
internals that also write vault fields, or the RPC JSON layer.
`accountSend` failure codes inside doApply (for example clawing
back more shares than the holder holds) are documented-only where
noted. Search results stated as "none found" cover the sparse
`src`+`include` checkout at the pin.

Path shorthand: `VaultCreate.cpp` etc. =
`src/xrpld/app/tx/detail/<name>`; `View.cpp` =
`src/libxrpl/ledger/View.cpp`; `View.h` =
`include/xrpl/ledger/View.h`; `Protocol.h`, `TER.h`, `TxFlags.h`,
`LedgerFormats.h`, `Fees.h`, `Number.h` =
`include/xrpl/protocol/<name>` except `Number.h` =
`include/xrpl/basics/Number.h`; `transactions.macro`,
`ledger_entries.macro`, `features.macro` =
`include/xrpl/protocol/detail/<name>`.

## S1. Types, entry, generic gate

- **[ESTIMASI]** Six transaction types, all delegatable and gated
  by `featureSingleAssetVault`: `ttVAULT_CREATE` 65,
  `ttVAULT_SET` 66, `ttVAULT_DELETE` 67, `ttVAULT_DEPOSIT` 68,
  `ttVAULT_WITHDRAW` 69, `ttVAULT_CLAWBACK` 70, with the fields
  listed per section below (transactions.macro:853-940;
  `bounds_and_type_constants`).
- **[ESTIMASI]** Ledger entry `ltVAULT` 0x0084: required
  Sequence/Owner/Account/Asset/ShareMPTID/WithdrawalPolicy,
  optional Data, and `soeDEFAULT` AssetsTotal, AssetsAvailable,
  AssetsMaximum, LossUnrealized and Scale, so a zero value is
  stored absent (ledger_entries.macro:494-513). There is no
  SharesTotal field (use the share issuance OutstandingAmount)
  and no domain field on the vault (use the share issuance
  DomainID), per the comments at ledger_entries.macro:511-512.
- **[FAKTA]** Generic preflight order for every vault type: type
  feature check, then `checkExtraFeatures`, then
  `preflight1`/flag mask, then the type-specific preflight
  (Transactor.h:410-435). With SingleAssetVault disabled the
  result is `temDISABLED` before any specific malformed check
  (`amendment_gate_and_preflight_order`).
- **[FAKTA]** A `tec` result from doApply does not commit the
  doApply state changes (Transactor.cpp:1263-1280, context reset 1345-1353, hard-fail definition applySteps.h:48-51; fee-claim and
  hard-fail reapply paths aside). The harness therefore reports
  pre-state on tec failures, including the deposit limit check
  that runs after the vault totals are updated in doApply
  (VaultDeposit.cpp:260-267).

## S2. VaultCreate

Fields: sfAsset required (MPT supported), optional
sfAssetsMaximum, sfMPTokenMetadata, sfDomainID,
sfWithdrawalPolicy, sfData, sfScale (transactions.macro:853-868).

- **[FAKTA]** `checkExtraFeatures` additionally requires
  `featureMPTokensV1`, and `featurePermissionedDomains` when
  sfDomainID is present; failure is `temDISABLED` via the generic
  order (VaultCreate.cpp:39-50; `amendment_gate_and_preflight_order`).
  Only VaultCreate overrides the flag mask:
  `tfVaultCreateMask = ~(tfUniversal | tfVaultPrivate |
  tfVaultShareNonTransferable)`, tfVaultPrivate 0x00010000,
  tfVaultShareNonTransferable 0x00020000 (TxFlags.h:270-273;
  VaultCreate.cpp:52-56; `flag_values`).
- **[FAKTA]** Preflight, in source order (VaultCreate.cpp:59-103):
  sfData present must be non-empty and at most 256 bytes
  (`maxDataPayloadLength`, Protocol.h:261; validDataLength
  Transactor.cpp:292-300), else `temMALFORMED`; sfWithdrawalPolicy
  if present must equal 1 (`vaultStrategyFirstComeFirstServe`,
  Protocol.h:264), the only policy; sfDomainID if present must be
  non-zero and requires tfVaultPrivate; sfAssetsMaximum must not
  be negative (zero is allowed and later means unlimited);
  sfMPTokenMetadata length 1..1024 (Protocol.h:254); sfScale is
  rejected for native and MPT assets and must be at most 18 for
  IOU (`vaultMaximumIOUScale`, Protocol.h:271). Boundary values
  256/1/1024/18/scale 0 pass (`create_preflight_order_and_bounds`).
- **[FAKTA]** Preclaim, in source order (VaultCreate.cpp:106-142):
  `canAddHolding` on the asset (native always passes; IOU issuer
  missing `terNO_ACCOUNT`, issuer without DefaultRipple
  `terNO_RIPPLE`; MPT issuance missing `tecOBJECT_NOT_FOUND`,
  issuance without CanTransfer `tecNO_AUTH`; View.cpp:1274-1306);
  a non-native asset issued by a pseudo-account (for example
  another vault's shares) is `tecWRONG_ASSET`; asset frozen for
  the owner is `tecFROZEN` (IOU) or `tecLOCKED` (MPT); a named
  domain that does not exist is `tecOBJECT_NOT_FOUND`;
  pseudo-account address collision is `terADDRESS_COLLISION`
  (`create_preclaim_order`).
- **[FAKTA]** Pseudo-account derivation tries up to 256 candidates
  `ripesha(sha512Half(i, parentHash, vaultKey))`, first unused
  wins, all used gives zero (View.cpp:1152-1168;
  `pseudo_account_attempts_and_flags`). The vault key itself is
  `indexHash(LedgerNameSpace::VAULT='V', owner, sequence)`
  (Indexes.cpp:98,572-575; hashing documented-only). The created
  pseudo-account has sequence 0 under SingleAssetVault, flags
  DisableMaster|DefaultRipple|DepositAuth, zero balance, and an
  sfVaultID link (View.cpp:1221-1272).
- **[FAKTA]** doApply owner-count and reserve
  (VaultCreate.cpp:145-176): directory link first
  (`tecDIR_FULL` on failure, input assumption), owner count +2
  (vault and pseudo-account), then prior balance must cover
  `accountReserve(ownerCount)` = base + ownerCount*increment
  (Fees.h:49-53) else `tecINSUFFICIENT_RESERVE`. The pseudo
  account then gets an empty holding of the asset
  (`addEmptyHolding`, View.cpp:1462-1536: IOU trust line with its
  own reserve check against the owner's prior balance, MPT
  MPToken creation; those inner reserve paths are
  documented-only in the harness).
- **[FAKTA]** Share issuance (VaultCreate.cpp:178-207): scale is
  0 for native/MPT, else sfScale or default 6
  (`vaultDefaultIOUScale`, Protocol.h:267); share flags are
  CanEscrow|CanTrade|CanTransfer (0x38) unless
  tfVaultShareNonTransferable, plus RequireAuth (0x04) when
  tfVaultPrivate; the issuance is created for the pseudo-account
  at sequence 1 with the metadata and domain, and with
  `priorBalance = nullopt`, so no reserve check runs inside
  issuance creation (MPTokenIssuanceCreate.cpp:100-159), while
  the pseudo-account owner count rises by 1 for the issuance.
  Zero scale is stored absent on both the vault (set only when
  non-zero, VaultCreate.cpp:228-229) and the issuance
  (soeDEFAULT). Vault fields are then written with zero
  totals/available/loss and policy defaulting to 1
  (VaultCreate.cpp:209-230; `create_apply_share_flags_and_scale`).
- **[FAKTA]** The vault owner always gets a share MPToken, and
  for a private vault its authorized flag is set
  (VaultCreate.cpp:232-251). That MPToken creation enforces
  reserve only from owner count 2 up, against
  `accountReserve(ownerCount+1)` with the already-increased count
  (View.cpp:1583-1600), so a fresh owner effectively needs
  reserve(3) at the default base/increment inputs, stricter than
  the earlier reserve(2) check (`create_apply_reserve_owner_count`).
  **[ANALISIS]** The two-step reserve check means the binding
  constraint at creation is the owner MPToken step, not the
  explicit +2 check, whenever owner count after +2 is at least 2.

## S3. Conversions (deposit and withdraw arithmetic)

Helpers at View.cpp:3573-3682, declared View.h:1151-1195. Shares
are integral MPT amounts; assets are Number/STAmount.

- **[FAKTA]** Deposit, assets to shares: if AssetsTotal is zero,
  shares = truncate(assets * 10^scale); otherwise
  shares = truncate(sharesTotal * assets / AssetsTotal)
  (View.cpp:3573-3599). Truncation favours the vault. The
  zero-total branch ignores any outstanding shares
  (`conversion_first_deposit_scale`: 1 asset at scale 6 mints
  1,000,000 shares even with 999 already outstanding).
  **[ANALISIS]** A vault drained to zero AssetsTotal while shares
  remain outstanding (for example after a total loss) reprices
  new deposits at the initial scale rate, diluting the old
  shares; nothing in the conversion prevents it.
- **[FAKTA]** Deposit, shares to assets taken: zero total gives
  shares / 10^scale, else AssetsTotal * shares / sharesTotal,
  untruncated (View.cpp:3601-3628). Deposit computes shares
  first, then the assets actually taken, which can be less than
  offered (3 total / 10 shares, deposit 1: 3 shares, 0.9 taken;
  `conversion_deposit_truncate_and_taken`,
  `deposit_apply_taken_less_than_offered`).
- **[FAKTA]** Withdraw conversions subtract LossUnrealized:
  effective total = AssetsTotal - LossUnrealized; zero effective
  total yields zero shares/assets (View.cpp:3630-3682). Deposit
  conversions do not subtract the loss. **[ANALISIS]** This
  asymmetry socializes loss to withdrawers and to clawback, but
  a new depositor buys in at the pre-loss AssetsTotal rate and
  immediately shares the unrealized loss on withdrawal
  (`lifecycle_loss_then_new_deposit`).
- **[FAKTA]** Withdraw, assets to shares: shares =
  sharesTotal * assets / effectiveTotal, rounded to nearest
  (even on tie) unless truncation is explicitly requested
  (View.cpp:3630-3657; View.h:1170-1185; Number.h:327,415-416).
  Fixed-asset withdrawal then recomputes assets from the rounded
  shares, so the payout can exceed the requested amount (request
  1.1 at 3 total / 10 shares: 4 shares, 1.2 paid;
  `withdraw_apply_fixed_assets_and_shares`). **[ANALISIS]**
  Rounding to nearest, unlike deposit truncation, does not
  systematically favour the vault.
- **[ESTIMASI]** Overflow in conversion arithmetic is caught as
  `tecPATH_DRY` in deposit, withdraw and clawback doApply
  (VaultDeposit.cpp:243-254, VaultWithdraw.cpp:175-188,
  VaultClawback.cpp:328-342); exact overflow boundaries depend on
  Number representation and are documented-only.

## S4. VaultDeposit

Fields: sfVaultID, sfAmount required (transactions.macro:898-909).

- **[FAKTA]** Preflight: zero vault ID `temMALFORMED`, amount at
  most zero `temBAD_AMOUNT` (VaultDeposit.cpp:38-50;
  `deposit_preflight`).
- **[FAKTA]** Preclaim, in source order (VaultDeposit.cpp:53-149):
  vault missing `tecNO_ENTRY`; amount asset differs from vault
  asset `tecWRONG_ASSET`; `canTransfer` depositor to vault
  account (MPT without CanTransfer and neither side issuer
  `tecNO_AUTH`, IOU rippling disabled on both lines
  `terNO_RIPPLE`; View.cpp:3358-3410); shares equal to asset,
  missing share issuance, or locked share issuance are
  `tefINTERNAL`; asset frozen for depositor `tecFROZEN`/
  `tecLOCKED`; shares frozen for depositor `tecLOCKED`; private
  vault and non-owner depositor needs a domain on the share
  issuance, else `tecNO_AUTH`, and `validDomain` must pass with
  `tecEXPIRED` suppressed in preclaim (credential deletion is
  left to doApply; CredentialHelpers.cpp:196-235); `requireAuth`
  on the asset for the depositor; depositor holdings (full
  balance, zero-if-frozen/unauthorized) below amount
  `tecINSUFFICIENT_FUNDS` (`deposit_preclaim_order`,
  `can_transfer_rules`, `require_auth_and_domain_inputs`).
- **[FAKTA]** doApply authorization (VaultDeposit.cpp:152-214):
  private non-owner deposits go through
  `enforceMPTokenAuthorization` (domain credential creates/
  authorizes the share MPToken, expired credentials removed;
  View.cpp:3257-3356, documented-only in detail); otherwise a
  share MPToken is created if missing, and the private-vault
  owner authorized flag is (re)set. Conversion and
  `tecPRECISION_LOSS` on zero shares follow (S3), then totals
  and available both increase by assets taken, then the
  AssetsMaximum check: non-zero maximum and new total above it
  is `tecLIMIT_EXCEEDED`, equality passes, zero maximum is
  unlimited (VaultDeposit.cpp:260-267;
  `deposit_apply_precision_loss_and_limit`). Asset and share
  transfers waive transfer fees (VaultDeposit.cpp:269-311).

## S5. VaultWithdraw

Fields: sfVaultID, sfAmount required, optional sfDestination and
sfDestinationTag (transactions.macro:911-924). Amount may be
denominated in the vault asset (fixed assets) or in shares
(fixed shares).

- **[FAKTA]** Preflight: zero vault ID or zero destination
  `temMALFORMED`, amount at most zero `temBAD_AMOUNT`
  (VaultWithdraw.cpp:35-55; `withdraw_preflight`).
- **[FAKTA]** Preclaim, in source order
  (VaultWithdraw.cpp:58-112): vault missing `tecNO_ENTRY`;
  amount asset neither vault asset nor shares `tecWRONG_ASSET`;
  `canTransfer` vault account to destination; stored policy not
  1 is `tefINTERNAL` (the first-come-first-serve enforcement is
  this check plus the AssetsAvailable sufficiency check in
  doApply; there is no queue); `canWithdraw` destination checks
  (destination tag, DepositAuth without preauth
  `tecNO_PERMISSION`; View.cpp:1366-1411, detail
  documented-only); `requireAuth` on the asset for the
  destination, weak when destination is the submitter (holding
  created in doApply) and strong otherwise; asset frozen for
  destination, then shares frozen for submitter
  (`withdraw_preclaim_order`).
- **[FAKTA]** Private-vault status is deliberately not checked on
  withdraw: holding shares is indefinite withdrawal authorization
  (VaultWithdraw.cpp:131-134). **[ANALISIS]** Removing a domain
  or credential therefore does not trap existing shareholders,
  but also cannot revoke their exit.
- **[FAKTA]** doApply (VaultWithdraw.cpp:115-276): conversion per
  S3 (`tecPRECISION_LOSS` when fixed-asset withdrawal rounds to
  zero shares); submitter share balance below shares redeemed
  `tecINSUFFICIENT_FUNDS`; AssetsAvailable below assets withdrawn
  `tecINSUFFICIENT_FUNDS` even when AssetsTotal suffices (assets
  may be pledged elsewhere; `withdraw_available_below_total`);
  totals and available decrease by assets withdrawn; shares move
  to the vault account fee-waived; a non-owner's emptied share
  MPToken is removed (`tecHAS_OBLIGATIONS` quietly ignored, owner
  keeps theirs); payout via `doWithdraw`, which creates the
  destination holding only when destination is the submitter
  (View.cpp:1413-1460).

## S6. VaultSet

Fields: sfVaultID required, optional sfAssetsMaximum, sfDomainID,
sfData (transactions.macro:871-883). There is no withdrawal-policy
or scale field: both are immutable after creation.

- **[FAKTA]** `checkExtraFeatures`: sfDomainID present without
  PermissionedDomains is `temDISABLED` (VaultSet.cpp:35-42).
  Preflight: zero vault ID `temMALFORMED`; sfData empty or over
  256 `temMALFORMED` (data cannot be cleared to empty, only
  replaced); negative sfAssetsMaximum `temMALFORMED`; none of
  domain/maximum/data present `temMALFORMED` — a true no-op is
  rejected, unlike a same-value update, which passes
  (VaultSet.cpp:45-80; `set_extra_and_preflight`).
- **[FAKTA]** Preclaim: vault missing `tecNO_ENTRY`; submitter
  not owner `tecNO_PERMISSION`; domain change on a non-private
  vault `tecNO_PERMISSION`; non-zero domain that does not exist
  `tecOBJECT_NOT_FOUND`; zero domain is allowed and clears the
  domain (VaultSet.cpp:83-135; `set_preclaim_domain_rules`).
- **[FAKTA]** doApply: data replaced; maximum set, but a non-zero
  maximum below current AssetsTotal is `tecLIMIT_EXCEEDED` (zero
  restores unlimited); domain written to or removed from the
  share issuance, vault object updated regardless
  (VaultSet.cpp:138-202; `set_apply_mutable_fields`). The private
  flag itself can never be removed (comment
  VaultSet.cpp:178-184).

## S7. VaultDelete

Field: sfVaultID required (transactions.macro:886-896).

- **[FAKTA]** Preflight zero ID `temMALFORMED`. Preclaim, in
  source order (VaultDelete.cpp:45-97): vault missing
  `tecNO_ENTRY`; non-owner `tecNO_PERMISSION`; AssetsAvailable
  non-zero, then AssetsTotal non-zero, each
  `tecHAS_OBLIGATIONS`; share issuance missing
  `tecOBJECT_NOT_FOUND`; issuance issuer not the vault account
  `tecNO_PERMISSION`; outstanding shares non-zero
  `tecHAS_OBLIGATIONS` (`delete_preflight_and_preclaim_order`).
  LossUnrealized is not checked. **[ANALISIS]** A vault with zero
  total/available, zero outstanding shares and non-zero recorded
  loss passes preclaim; the loss figure dies with the entry.
- **[FAKTA]** doApply (VaultDelete.cpp:100-234): asset holding
  removed; owner share MPToken removed if present; share
  issuance erased and pseudo-account owner count -1; pseudo
  account must then have no directory, zero balance and zero
  owner count, else `tecHAS_OBLIGATIONS`/`tefBAD_LEDGER`; pseudo
  account erased; owner owner-count -2 (vault and pseudo);
  vault erased (`delete_apply_owner_counts`). Reserve is
  released only implicitly through the owner-count drops; no
  balance is paid out, since the pseudo balance must be zero.

## S8. VaultClawback

Fields: sfVaultID, sfHolder required, sfAmount optional
(transactions.macro:926-940). Two distinct operations share the
type: asset issuer clawing vault assets back (burning the
holder's shares), and vault owner burning shares of an emptied
vault. Absent amount defaults by submitter: owner means shares,
anyone else means vault asset, zero amount means all
(VaultClawback.cpp:62-76).

- **[FAKTA]** Preflight: zero vault ID `temMALFORMED`; negative
  amount `temBAD_AMOUNT`; native-asset amount `temMALFORMED`;
  zero amount valid (VaultClawback.cpp:37-58;
  `clawback_preflight`).
- **[FAKTA]** Preclaim (VaultClawback.cpp:78-246): vault missing
  `tecNO_ENTRY`; missing share issuance `tefINTERNAL`
  (VaultClawback.cpp:91-98); absent amount while a non-native
  asset's issuer is the vault owner is ambiguous, `tecWRONG_ASSET`
  (VaultClawback.cpp:103-111; a native vault asset never triggers
  this). Share burn: only
  the owner, only when shares outstanding is non-zero and both
  totals are zero, else `tecNO_PERMISSION`; a non-zero amount
  must equal the holder's full share balance, else
  `tecLIMIT_EXCEEDED` (`clawback_preclaim_share_burn`). Asset
  clawback: native asset `tecNO_PERMISSION`; only the asset
  issuer; issuer cannot be the holder; MPT asset issuance missing
  `tecOBJECT_NOT_FOUND` (VaultClawback.cpp:196-197); MPT asset needs
  lsfMPTCanClawback on its issuance; IOU asset needs
  lsfAllowTrustLineClawback and not lsfNoFreeze on the issuer;
  any other amount asset `tecWRONG_ASSET`
  (`clawback_preclaim_asset_issuer`).
- **[FAKTA]** Amount computation (VaultClawback.cpp:241-343):
  zero amount burns all the holder's shares and recovers their
  withdraw value (loss-adjusted); a fixed amount converts to
  shares at the withdraw rate (round to nearest), back to assets,
  and if that exceeds AssetsAvailable it is clamped to
  AssetsAvailable with shares recomputed truncated, so a fixed
  amount's recovered assets never exceed available
  (`clawback_apply_all_and_partial`,
  `clawback_apply_cap_to_available`). The zero-amount ("all") path
  has no such clamp (VaultClawback.cpp:260-275 vs 295-326):
  recovered is the holder's full withdraw value, and doApply
  subtracts it from AssetsAvailable (VaultClawback.cpp:407-408),
  which goes negative when available is below total minus loss
  (modelled: total 10, available 3, holder 10 shares, amount 0
  recovers 10 and leaves available -7;
  `clawback_zero_amount_not_capped_to_available`). **[ANALISIS]**
  AssetsAvailable is therefore not an invariant floor under
  clawback-all; it can record a deficit against pledged assets. There is no explicit cap by
  the holder's share balance in this computation; asking for
  more than the holder's shares is caught later by the share
  transfer in doApply (documented-only code).
- **[FAKTA]** doApply (VaultClawback.cpp:345-486): zero shares
  destroyed is `tecPRECISION_LOSS`; totals and available decrease
  by assets recovered; shares move holder to vault account
  fee-waived; non-owner holder's emptied MPToken removed; assets
  move vault account to issuer when non-zero
  (`clawback_apply_precision_and_owner_burn`).

## S9. Authorization and freeze interactions

- **[FAKTA]** `requireAuth` for MPT assets recurses through vault
  pseudo-accounts to the underlying asset (depth cap 5,
  `tecINTERNAL` beyond), honours domain credentials, implicitly
  authorizes vault/loan-broker pseudo-accounts under
  SingleAssetVault, and otherwise requires an authorized MPToken
  when the issuance requires auth (View.cpp:3161-3255). For IOU
  assets, strong auth without a trust line is `tecNO_LINE`
  (View.cpp:3129-3159). Detail beyond the code paths exercised
  in `require_auth_and_domain_inputs` is documented-only.
- **[FAKTA]** Freeze checks distinguish IOU freeze (`tecFROZEN`)
  from MPT lock (`tecLOCKED`) throughout create/deposit/
  withdraw (checkFrozen, View.h:181-203; isFrozen including
  vault pseudo-account recursion, View.cpp:249-309).
- **[ANALISIS]** Non-transferable shares (no CanTransfer) can
  still move between holder and the issuing pseudo-account,
  because `canTransfer` exempts transfers involving the issuer
  (View.cpp:3358-3375); deposit, withdraw and clawback rely on
  exactly that exemption.

## What this does not prove

- **[ANALISIS]** Nothing about live amendment activation,
  configured reserves/fees, or any real vault's state.
- **[ANALISIS]** No invariant-checker, lending-protocol, RPC
  (`vault_info`), or amendment-upgrade behaviour; lending writes
  to AssetsAvailable/LossUnrealized are inputs here, not modelled.
- **[ANALISIS]** No proof that conversion rounding is safe at
  Number/STAmount representation extremes; overflow is
  `tecPATH_DRY` by catch block, boundaries unmodelled.
- **[ANALISIS]** Harness cases are a synthetic model of the cited
  branches, not execution of postfiatd; literal tables are
  self-consistency guards. CI in this repository reruns the
  harness, verifies the upstream pin by fetch, checks the
  manifest, detects one-byte tampering, and clean-clones at the
  exact commit; it does not build or run postfiatd.
