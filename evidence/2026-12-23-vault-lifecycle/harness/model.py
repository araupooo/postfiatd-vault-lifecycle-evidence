#!/usr/bin/env python3
"""Offline postfiatd single-asset vault lifecycle model.

Pinned postfiatd 0085a1ff885d6a446369cf73a4430f75af22be55.
Tx types/fields: include/xrpl/protocol/detail/transactions.macro:
853-940 (ttVAULT_CREATE 65 .. ttVAULT_CLAWBACK 70, all delegatable,
featureSingleAssetVault). Ledger entry ltVAULT 0x0084:
ledger_entries.macro:494-513 (AssetsTotal/Available/Maximum,
LossUnrealized, Scale soeDEFAULT). Features: features.macro:52
(SingleAssetVault), 59 (PermissionedDomains), 64 (MPTokensV1), all
Supported::yes VoteBehavior::DefaultNo. Generic preflight order
(type feature, checkExtraFeatures, preflight1/flags, specific
preflight): src/xrpld/app/tx/detail/Transactor.h:410-435.
VaultCreate.cpp:39-258, VaultSet.cpp:34-202, VaultDelete.cpp:32-234,
VaultDeposit.cpp:37-311, VaultWithdraw.cpp:34-276,
VaultClawback.cpp:36-486 (all src/xrpld/app/tx/detail/).
Conversions: src/libxrpl/ledger/View.cpp:3573-3682; declarations and
rounding notes include/xrpl/ledger/View.h:1151-1195. Number rounding
(to_nearest default, rep round-to-nearest-even, truncate):
include/xrpl/basics/Number.h:327,380,415-416. Helpers:
View.cpp:249-309 (isFrozen), 1152-1272 (pseudoAccountAddress,
createPseudoAccount), 1274-1306 (canAddHolding), 1366-1460
(canWithdraw/doWithdraw), 1462-1656 (addEmptyHolding,
authorizeMPToken), 1785-1930 (removeEmptyHolding), 3129-3410
(requireAuth, enforceMPTokenAuthorization, canTransfer);
checkFrozen include/xrpl/ledger/View.h:181-203; validDomain
src/libxrpl/ledger/CredentialHelpers.cpp:196-235. Share issuance
creation: MPTokenIssuanceCreate.cpp:100-159 (priorBalance optional;
vault passes nullopt, sequence 1). Bounds: Protocol.h:254
(metadata 1024), 261 (data 256), 264 (policy 1), 267/271 (IOU scale
default 6, max 18), 274 (maxAssetCheckDepth 5). Flags: TxFlags.h:
270-273; LedgerFormats.h:131-150,183-189,207. Reserve:
Fees.h:49-53. Vault keylet: Indexes.cpp:98,572-575. Codes: TER.h:
87-114,214-228,292-363.
Synthetic stdlib model only; it does not execute postfiatd code,
sign or apply a transaction, call RPC, or observe any ledger.
Amounts are exact rationals (fractions.Fraction) standing in for
Number/STAmount; share amounts are integral. Amendment booleans,
balances, reserve settings, directory success, credential/domain
validity, freeze/auth state and account existence are inputs, not
live-state claims. Keylet hashing (indexHash, sha512Half/ripesha),
STObject serialization and signature cryptography are not
reproduced. Literal-table cases compare transcribed literals
against literals: self-consistency guards only, labelled
documented-only in REPORT.md; citations are source truth.
"""
import hashlib, json, sys
from fractions import Fraction as F

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
MAX_DATA = 256            # Protocol.h:261
MAX_METADATA = 1024       # Protocol.h:254
POLICY_FCFS = 1           # Protocol.h:264
SCALE_DEFAULT, SCALE_MAX = 6, 18   # Protocol.h:267,271
MAX_DEPTH = 5             # Protocol.h:274
TF_PRIVATE, TF_NONTRANSFERABLE = 0x00010000, 0x00020000  # TxFlags.h:270,272
LSF_VAULT_PRIVATE = 0x00010000     # LedgerFormats.h:207
LSF_LOCKED, LSF_REQUIRE_AUTH = 0x01, 0x04
LSF_CAN_ESCROW, LSF_CAN_TRADE = 0x08, 0x10
LSF_CAN_TRANSFER, LSF_CAN_CLAWBACK = 0x20, 0x40
LSF_DISABLE_MASTER = 0x00100000   # LedgerFormats.h:131
LSF_DEFAULT_RIPPLE = 0x00800000   # LedgerFormats.h:134-135
LSF_DEPOSIT_AUTH = 0x01000000     # LedgerFormats.h:136
PSEUDO_FLAGS = LSF_DISABLE_MASTER | LSF_DEFAULT_RIPPLE | LSF_DEPOSIT_AUTH
CODES = {"temMALFORMED": -299, "temBAD_AMOUNT": -298,
         "temINVALID_FLAG": -276, "temDISABLED": -273,
         "terNO_ACCOUNT": -96, "terNO_RIPPLE": -90,
         "terADDRESS_COLLISION": -86, "tesSUCCESS": 0,
         "tecPATH_DRY": 128, "tecNO_AUTH": 134, "tecNO_LINE": 135,
         "tecFROZEN": 137, "tecNO_PERMISSION": 139, "tecNO_ENTRY": 140,
         "tecINSUFFICIENT_RESERVE": 141, "tecEXPIRED": 148,
         "tecHAS_OBLIGATIONS": 151, "tecINSUFFICIENT_FUNDS": 159,
         "tecOBJECT_NOT_FOUND": 160, "tecLOCKED": 192,
         "tecWRONG_ASSET": 194, "tecLIMIT_EXCEEDED": 195,
         "tecPRECISION_LOSS": 197}
CONSTANTS = {"pin": PIN, "max_data": MAX_DATA, "max_metadata": MAX_METADATA,
             "policy_fcfs": POLICY_FCFS, "scale_default": SCALE_DEFAULT,
             "scale_max": SCALE_MAX, "max_depth": MAX_DEPTH,
             "tf_private": TF_PRIVATE,
             "tf_nontransferable": TF_NONTRANSFERABLE,
             "pseudo_flags": PSEUDO_FLAGS,
             "codes": CODES}
# Filled after first run; integrity guard over the table above.
EXPECTED_CONSTANTS_SHA256 = "2afe241b00cca2a3d32d80f0e817ab445a7f6b7ec0e93cf5107687e3cc58c368"

CASES = []
def case(name, expected, got):
    CASES.append({"case": name, "expected": expected, "got": got,
                  "pass": expected == got})

def trunc(fr):
    """Number.truncate(): towards zero (amounts here are >= 0)."""
    return int(fr)

def round_nearest(fr):
    """Integral STAmount from Number: round to nearest, even on tie
    (Number.h:327,415-416)."""
    n = fr.numerator // fr.denominator
    rem = fr - n
    if rem > F(1, 2) or (rem == F(1, 2) and n % 2 == 1):
        n += 1
    return n

# --- conversions, View.cpp:3573-3682 -------------------------------------
def assets_to_shares_deposit(total, shares_total, scale, assets):
    if total == 0:  # first deposit: assets * 10^scale, truncated
        return trunc(F(assets) * (10 ** scale))
    return trunc(F(shares_total) * F(assets) / F(total))

def shares_to_assets_deposit(total, shares_total, scale, shares):
    if total == 0:
        return F(shares, 10 ** scale)
    return F(total) * F(shares) / F(shares_total)

def assets_to_shares_withdraw(total, loss, shares_total, assets,
                              truncate=False):
    eff = F(total) - F(loss)
    if eff == 0:
        return 0
    r = F(shares_total) * F(assets) / eff
    return trunc(r) if truncate else round_nearest(r)

def shares_to_assets_withdraw(total, loss, shares_total, shares):
    eff = F(total) - F(loss)
    if eff == 0:
        return F(0)
    return eff * F(shares) / F(shares_total)

def num(fr):
    """JSON-safe exact rendering of a Fraction."""
    fr = F(fr)
    return fr.numerator if fr.denominator == 1 else \
        f"{fr.numerator}/{fr.denominator}"

# --- generic gate, Transactor.h:410-435 -----------------------------------
def gate(sav, extra_ok, flags_ok, specific):
    if not sav:
        return "temDISABLED"
    if not extra_ok:
        return "temDISABLED"
    if not flags_ok:
        return "temINVALID_FLAG"
    return specific

# --- VaultCreate -----------------------------------------------------------
def create_extra(mpt_v1, domain, pd):
    # VaultCreate.cpp:40-50
    if not mpt_v1:
        return False
    if domain and not pd:
        return False
    return True

def create_preflight(data_len=None, policy=None, domain=None, private=False,
                     assets_max=None, metadata_len=None, scale=None,
                     asset="iou"):
    # VaultCreate.cpp:59-103, in source order
    if data_len is not None and not (0 < data_len <= MAX_DATA):
        return "temMALFORMED"
    if policy is not None and policy != POLICY_FCFS:
        return "temMALFORMED"
    if domain is not None:
        if domain == 0:
            return "temMALFORMED"
        if not private:
            return "temMALFORMED"
    if assets_max is not None and assets_max < 0:
        return "temMALFORMED"
    if metadata_len is not None and not (0 < metadata_len <= MAX_METADATA):
        return "temMALFORMED"
    if scale is not None:
        if asset in ("mpt", "native"):
            return "temMALFORMED"
        if scale > SCALE_MAX:
            return "temMALFORMED"
    return "tesSUCCESS"

def can_add_holding(asset, issuer_exists=True, default_ripple=True,
                    issuance_exists=True, can_transfer=True):
    # View.cpp:1274-1306
    if asset == "native":
        return "tesSUCCESS"
    if asset == "iou":
        if not issuer_exists:
            return "terNO_ACCOUNT"
        if not default_ripple:
            return "terNO_RIPPLE"
        return "tesSUCCESS"
    if not issuance_exists:
        return "tecOBJECT_NOT_FOUND"
    if not can_transfer:
        return "tecNO_AUTH"
    return "tesSUCCESS"

def create_preclaim(asset="iou", pseudo_issuer=False, frozen=False,
                    domain=None, domain_exists=True, collision=False,
                    **holding):
    # VaultCreate.cpp:106-142, in source order
    ter = can_add_holding(asset, **holding)
    if ter != "tesSUCCESS":
        return ter
    if asset != "native" and pseudo_issuer:
        return "tecWRONG_ASSET"
    if frozen:
        return "tecFROZEN" if asset == "iou" else "tecLOCKED"
    if domain is not None and not domain_exists:
        return "tecOBJECT_NOT_FOUND"
    if collision:
        return "terADDRESS_COLLISION"
    return "tesSUCCESS"

def reserve(base, inc, owner_count):
    return base + owner_count * inc  # Fees.h:49-53

def create_apply(owner_count=0, prior=0, base=10, inc=2, dir_ok=True,
                 asset="iou", scale=None, private=False,
                 nontransferable=False):
    # VaultCreate.cpp:145-256 (state summary)
    if not dir_ok:
        return ["tecDIR_FULL", owner_count, None]
    owner_count += 2  # vault + pseudo-account, line 162
    if prior < reserve(base, inc, owner_count):
        return ["tecINSUFFICIENT_RESERVE", owner_count - 2, None]
    eff_scale = 0 if asset in ("mpt", "native") else \
        (SCALE_DEFAULT if scale is None else scale)
    mpt_flags = 0
    if not nontransferable:
        mpt_flags |= LSF_CAN_ESCROW | LSF_CAN_TRADE | LSF_CAN_TRANSFER
    if private:
        mpt_flags |= LSF_REQUIRE_AUTH
    # owner share MPToken: authorizeMPToken reserve, View.cpp:1583-1600;
    # ownerCount already includes +2, enforced only from 2 items up.
    need = 0 if owner_count < 2 else reserve(base, inc, owner_count + 1)
    if prior < need:
        return ["tecINSUFFICIENT_RESERVE", owner_count - 2, None]
    owner_count += 1  # owner MPToken
    stored = {"scale_field": eff_scale if eff_scale else None,
              "share_flags": mpt_flags,
              "share_asset_scale_field": eff_scale if eff_scale else None,
              "vault_flags": LSF_VAULT_PRIVATE if private else 0,
              "owner_authorized": bool(private),
              "assets_total": 0, "assets_available": 0,
              "loss_unrealized": 0, "policy": POLICY_FCFS}
    return ["tesSUCCESS", owner_count, stored]

def pseudo_address(existing_attempts):
    # View.cpp:1152-1168: up to 256 attempts, then zero
    for i in range(256):
        if i not in existing_attempts:
            return i
    return None

# --- VaultDeposit ----------------------------------------------------------
def deposit_preflight(vault_id=1, amount=F(1)):
    # VaultDeposit.cpp:38-50
    if vault_id == 0:
        return "temMALFORMED"
    if amount <= 0:
        return "temBAD_AMOUNT"
    return "tesSUCCESS"

def can_transfer(asset, from_is_issuer=False, to_is_issuer=False,
                 issuance_exists=True, can_transfer_flag=True,
                 ripple_disabled_from=False, ripple_disabled_to=False):
    # View.cpp:3358-3410
    if asset == "mpt":
        if not issuance_exists:
            return "tecOBJECT_NOT_FOUND"
        if not can_transfer_flag and not (from_is_issuer or to_is_issuer):
            return "tecNO_AUTH"
        return "tesSUCCESS"
    if asset == "native" or from_is_issuer or to_is_issuer:
        return "tesSUCCESS"
    if ripple_disabled_from and ripple_disabled_to:
        return "terNO_RIPPLE"
    return "tesSUCCESS"

def deposit_preclaim(vault=True, asset_match=True, transfer="tesSUCCESS",
                     share_is_asset=False, issuance=True, share_locked=False,
                     frozen_asset=None, frozen_share=False, private=False,
                     is_owner=False, domain=None, domain_result="tesSUCCESS",
                     require_auth="tesSUCCESS", holds=F(100), amount=F(1)):
    # VaultDeposit.cpp:53-149, in source order. frozen_asset: None or
    # the asset kind ("iou" -> tecFROZEN, "mpt" -> tecLOCKED).
    if not vault:
        return "tecNO_ENTRY"
    if not asset_match:
        return "tecWRONG_ASSET"
    if transfer != "tesSUCCESS":
        return transfer
    if share_is_asset or not issuance or share_locked:
        return "tefINTERNAL"
    if frozen_asset:
        return "tecFROZEN" if frozen_asset == "iou" else "tecLOCKED"
    if frozen_share:
        return "tecLOCKED"
    if private and not is_owner:
        if domain is None:
            return "tecNO_AUTH"
        if domain_result not in ("tesSUCCESS", "tecEXPIRED"):
            return domain_result  # tecEXPIRED suppressed, lines 122-128
    if require_auth != "tesSUCCESS":
        return require_auth
    if holds < amount:
        return "tecINSUFFICIENT_FUNDS"
    return "tesSUCCESS"

def deposit_apply(total, available, shares_total, scale, amount,
                  maximum=0):
    # VaultDeposit.cpp:216-268 conversion + limit (auth/transfer inputs
    # assumed tesSUCCESS; see deposit_preclaim / private-auth case)
    shares = assets_to_shares_deposit(total, shares_total, scale, amount)
    if shares == 0:
        return ["tecPRECISION_LOSS", num(total), num(available), shares_total]
    taken = shares_to_assets_deposit(total, shares_total, scale, shares)
    if taken > F(amount):
        return ["tecINTERNAL", num(total), num(available), shares_total]
    total, available = F(total) + taken, F(available) + taken
    if maximum != 0 and total > F(maximum):
        # vault totals were updated before this check in doApply, but a
        # tec result does not commit them (Transactor.cpp:1263-1280,
        # context reset 1345-1353; hard-fail applySteps.h:48-51)
        return ["tecLIMIT_EXCEEDED", num(F(total) - taken),
                num(F(available) - taken), shares_total]
    return ["tesSUCCESS", num(total), num(available),
            shares_total + shares, shares, num(taken)]

# --- VaultWithdraw ---------------------------------------------------------
def withdraw_preflight(vault_id=1, amount=F(1), destination=None):
    # VaultWithdraw.cpp:35-55
    if vault_id == 0:
        return "temMALFORMED"
    if amount <= 0:
        return "temBAD_AMOUNT"
    if destination == 0:
        return "temMALFORMED"
    return "tesSUCCESS"

def withdraw_preclaim(vault=True, asset_ok=True, transfer="tesSUCCESS",
                      policy=POLICY_FCFS, can_withdraw="tesSUCCESS",
                      require_auth="tesSUCCESS", frozen_dst=None,
                      frozen_share=False):
    # VaultWithdraw.cpp:58-112, in source order
    if not vault:
        return "tecNO_ENTRY"
    if not asset_ok:
        return "tecWRONG_ASSET"
    if transfer != "tesSUCCESS":
        return transfer
    if policy != POLICY_FCFS:
        return "tefINTERNAL"
    if can_withdraw != "tesSUCCESS":
        return can_withdraw
    if require_auth != "tesSUCCESS":
        return require_auth
    if frozen_dst:
        return "tecFROZEN" if frozen_dst == "iou" else "tecLOCKED"
    if frozen_share:
        return "tecLOCKED"
    return "tesSUCCESS"

def withdraw_apply(total, available, loss, shares_total, amount,
                   fixed="assets", held_shares=10**18):
    # VaultWithdraw.cpp:138-211 conversion + sufficiency
    if fixed == "assets":
        shares = assets_to_shares_withdraw(total, loss, shares_total, amount)
        if shares == 0:
            return ["tecPRECISION_LOSS", num(total), num(available),
                    shares_total]
        out = shares_to_assets_withdraw(total, loss, shares_total, shares)
    else:
        shares = int(amount)
        out = shares_to_assets_withdraw(total, loss, shares_total, shares)
    if held_shares < shares:
        return ["tecINSUFFICIENT_FUNDS", num(total), num(available),
                shares_total]
    if F(available) < out:
        return ["tecINSUFFICIENT_FUNDS", num(total), num(available),
                shares_total]
    return ["tesSUCCESS", num(F(total) - out), num(F(available) - out),
            shares_total - shares, shares, num(out)]

# --- VaultSet --------------------------------------------------------------
def set_extra(domain, pd):
    return not (domain and not pd)  # VaultSet.cpp:35-42

def set_preflight(vault_id=1, data_len=None, assets_max=None, domain=None):
    # VaultSet.cpp:45-80; note: no sfWithdrawalPolicy field exists on
    # VaultSet (transactions.macro:871-883), policy is immutable here.
    if vault_id == 0:
        return "temMALFORMED"
    if data_len is not None and not (0 < data_len <= MAX_DATA):
        return "temMALFORMED"
    if assets_max is not None and assets_max < 0:
        return "temMALFORMED"
    if domain is None and assets_max is None and data_len is None:
        return "temMALFORMED"  # nothing being updated
    return "tesSUCCESS"

def set_preclaim(vault=True, is_owner=True, domain=None, private=True,
                 domain_exists=True):
    # VaultSet.cpp:83-135
    if not vault:
        return "tecNO_ENTRY"
    if not is_owner:
        return "tecNO_PERMISSION"
    if domain is not None:
        if not private:
            return "tecNO_PERMISSION"
        if domain != 0 and not domain_exists:
            return "tecOBJECT_NOT_FOUND"
    return "tesSUCCESS"

def set_apply(total, data=None, assets_max=None, domain=None,
              cur_domain=None):
    # VaultSet.cpp:138-202
    state = {"data": data, "maximum": assets_max, "domain": cur_domain}
    if assets_max is not None:
        if assets_max != 0 and F(assets_max) < F(total):
            return ["tecLIMIT_EXCEEDED", state]
    if domain is not None:
        state["domain"] = domain if domain != 0 else None  # zero clears
    return ["tesSUCCESS", state]

# --- VaultDelete -----------------------------------------------------------
def delete_preflight(vault_id=1):
    # VaultDelete.cpp:32-43
    return "temMALFORMED" if vault_id == 0 else "tesSUCCESS"

def delete_preclaim(vault=True, is_owner=True, available=F(0), total=F(0),
                    issuance=True, issuer_ok=True, outstanding=0):
    # VaultDelete.cpp:45-97, in source order
    if not vault:
        return "tecNO_ENTRY"
    if not is_owner:
        return "tecNO_PERMISSION"
    if F(available) != 0:
        return "tecHAS_OBLIGATIONS"
    if F(total) != 0:
        return "tecHAS_OBLIGATIONS"
    if not issuance:
        return "tecOBJECT_NOT_FOUND"
    if not issuer_ok:
        return "tecNO_PERMISSION"
    if outstanding != 0:
        return "tecHAS_OBLIGATIONS"
    return "tesSUCCESS"

def delete_apply(owner_count, pseudo_count=1, pseudo_balance=0,
                 pseudo_dir=False, owner_mptoken=True):
    # VaultDelete.cpp:100-234 (owner-count summary)
    if pseudo_dir:
        return ["tecHAS_OBLIGATIONS", owner_count, pseudo_count]
    # tec does not commit doApply state (Transactor.cpp:1263-1280,
    # reset 1345-1353): report pre-state counts on tec, as in
    # create_apply/deposit_apply.
    if pseudo_balance != 0 or pseudo_count - 1 != 0:
        return ["tecHAS_OBLIGATIONS", owner_count, pseudo_count]
    pseudo_count -= 1  # share issuance removed from pseudo dir
    owner_count -= 2  # vault + pseudo-account
    if owner_mptoken:
        owner_count -= 1  # owner's empty share MPToken
    return ["tesSUCCESS", owner_count, pseudo_count]

# --- VaultClawback ---------------------------------------------------------
def clawback_preflight(vault_id=1, amount=None, asset="iou"):
    # VaultClawback.cpp:37-58; zero amount is valid and means "all"
    if vault_id == 0:
        return "temMALFORMED"
    if amount is not None:
        if F(amount) < 0:
            return "temBAD_AMOUNT"
        if asset == "native":
            return "temMALFORMED"
    return "tesSUCCESS"

def clawback_preclaim(vault=True, amount_asset="asset", is_owner=False,
                      is_issuer=False, holder_is_issuer=False,
                      asset="iou", shares_total=10, total=F(10),
                      available=F(10), amount=F(0), holder_shares=10,
                      can_clawback=True, allow_clawback=True,
                      no_freeze=False, ambiguous=False,
                      share_issuance=True, asset_issuance=True):
    # VaultClawback.cpp:78-246, in source order
    if not vault:
        return "tecNO_ENTRY"
    if not share_issuance:
        return "tefINTERNAL"  # VaultClawback.cpp:91-98
    # Ambiguous only for non-native asset issued by owner (103-111);
    # native asset never triggers it.
    if ambiguous and asset != "native":
        return "tecWRONG_ASSET"
    if amount_asset == "share":
        if not is_owner:
            return "tecNO_PERMISSION"
        if shares_total == 0 or F(total) != 0 or F(available) != 0:
            return "tecNO_PERMISSION"
        if F(amount) != 0 and F(amount) != holder_shares:
            return "tecLIMIT_EXCEEDED"
        return "tesSUCCESS"
    if amount_asset == "asset":
        if asset == "native":
            return "tecNO_PERMISSION"
        if not is_issuer:
            return "tecNO_PERMISSION"
        if holder_is_issuer:
            return "tecNO_PERMISSION"
        if asset == "mpt" and not asset_issuance:
            return "tecOBJECT_NOT_FOUND"  # VaultClawback.cpp:196-197
        if asset == "mpt" and not can_clawback:
            return "tecNO_PERMISSION"
        if asset == "iou" and (not allow_clawback or no_freeze):
            return "tecNO_PERMISSION"
        return "tesSUCCESS"
    return "tecWRONG_ASSET"

def clawback_assets(total, available, loss, shares_total, amount,
                    holder_shares):
    # VaultClawback.cpp:248-343 assetsToClawback
    if F(amount) == 0:  # all: burn holder's shares
        destroyed = holder_shares
        recovered = shares_to_assets_withdraw(total, loss, shares_total,
                                              destroyed)
        return [num(recovered), destroyed]
    destroyed = assets_to_shares_withdraw(total, loss, shares_total, amount)
    recovered = shares_to_assets_withdraw(total, loss, shares_total,
                                          destroyed)
    if recovered > F(available):  # clamp, truncating shares
        recovered = F(available)
        destroyed = assets_to_shares_withdraw(total, loss, shares_total,
                                              recovered, truncate=True)
        recovered = shares_to_assets_withdraw(total, loss, shares_total,
                                              destroyed)
    return [num(recovered), destroyed]

def clawback_apply(total, available, loss, shares_total, amount,
                   holder_shares, owner_burn=False):
    # VaultClawback.cpp:345-486 (state summary)
    if owner_burn:
        destroyed, recovered = holder_shares, F(0)
    else:
        rec, destroyed = clawback_assets(total, available, loss,
                                         shares_total, amount,
                                         holder_shares)
        recovered = F(rec) if not isinstance(rec, str) else \
            F(rec.split("/")[0]) / F(rec.split("/")[1])
    if destroyed == 0:
        return ["tecPRECISION_LOSS", num(total), num(available),
                shares_total]
    return ["tesSUCCESS", num(F(total) - recovered),
            num(F(available) - recovered), shares_total - destroyed,
            destroyed, num(recovered)]

def main():
    case("bounds_and_type_constants",
         [65, 66, 67, 68, 69, 70, 0x84, 256, 1024, 1, 6, 18, 5],
         [65, 66, 67, 68, 69, 70, 0x84, MAX_DATA, MAX_METADATA,
          POLICY_FCFS, SCALE_DEFAULT, SCALE_MAX, MAX_DEPTH])
    case("flag_values",
         [0x10000, 0x20000, 0x10000, 0x38, 0x3c, 0x40],
         [TF_PRIVATE, TF_NONTRANSFERABLE, LSF_VAULT_PRIVATE,
          LSF_CAN_ESCROW | LSF_CAN_TRADE | LSF_CAN_TRANSFER,
          LSF_CAN_ESCROW | LSF_CAN_TRADE | LSF_CAN_TRANSFER
          | LSF_REQUIRE_AUTH, LSF_CAN_CLAWBACK])
    case("amendment_gate_and_preflight_order",
         ["temDISABLED", "temDISABLED", "temINVALID_FLAG", "temMALFORMED",
          "tesSUCCESS", False, False, True, False, True],
         [gate(False, True, True, "temMALFORMED"),
          gate(True, False, True, "temMALFORMED"),
          gate(True, True, False, "temMALFORMED"),
          gate(True, True, True, "temMALFORMED"),
          gate(True, True, True, "tesSUCCESS"),
          create_extra(False, None, True),
          create_extra(True, 7, False),
          create_extra(True, 7, True),
          set_extra(7, False), set_extra(0, False)])
    case("create_preflight_order_and_bounds",
         ["temMALFORMED", "temMALFORMED", "tesSUCCESS", "temMALFORMED",
          "temMALFORMED", "tesSUCCESS", "temMALFORMED", "temMALFORMED",
          "temMALFORMED", "tesSUCCESS", "temMALFORMED", "temMALFORMED",
          "temMALFORMED", "temMALFORMED", "tesSUCCESS", "tesSUCCESS",
          "temMALFORMED", "temMALFORMED", "temMALFORMED"],
         [create_preflight(data_len=0), create_preflight(data_len=257),
          create_preflight(data_len=256), create_preflight(policy=0),
          create_preflight(policy=2), create_preflight(policy=1),
          create_preflight(domain=0, private=True),
          create_preflight(domain=7, private=False),
          create_preflight(domain=7, private=True, data_len=0),
          create_preflight(domain=7, private=True),
          create_preflight(assets_max=-1),
          create_preflight(metadata_len=0),
          create_preflight(metadata_len=1025),
          create_preflight(metadata_len=1024, scale=19),
          create_preflight(metadata_len=1024, scale=18),
          create_preflight(scale=0),
          create_preflight(scale=6, asset="native"),
          create_preflight(scale=6, asset="mpt"),
          create_preflight(scale=6, asset="iou", policy=2)])
    case("create_preclaim_order",
         ["terNO_ACCOUNT", "terNO_RIPPLE", "tecOBJECT_NOT_FOUND",
          "tecNO_AUTH", "tecWRONG_ASSET", "tecFROZEN", "tecLOCKED",
          "tecOBJECT_NOT_FOUND", "terADDRESS_COLLISION", "tesSUCCESS",
          "tesSUCCESS", "tecWRONG_ASSET"],
         [create_preclaim(issuer_exists=False),
          create_preclaim(default_ripple=False),
          create_preclaim(asset="mpt", issuance_exists=False),
          create_preclaim(asset="mpt", can_transfer=False),
          create_preclaim(pseudo_issuer=True),
          create_preclaim(frozen=True),
          create_preclaim(asset="mpt", frozen=True),
          create_preclaim(domain=7, domain_exists=False),
          create_preclaim(collision=True),
          create_preclaim(asset="native"),
          create_preclaim(asset="mpt"),
          create_preclaim(pseudo_issuer=True, frozen=True)])
    case("create_apply_reserve_owner_count",
         [["tecDIR_FULL", 0, None],
          ["tecINSUFFICIENT_RESERVE", 0, None],
          ["tecINSUFFICIENT_RESERVE", 0, None],
          "tesSUCCESS", 3],
         [create_apply(prior=100, dir_ok=False),
          create_apply(prior=13),          # reserve(2)=14
          create_apply(prior=15),          # MPToken needs reserve(3)=16
          create_apply(prior=16)[0], create_apply(prior=16)[1]])
    case("create_apply_share_flags_and_scale",
         [[0x38, 6, 6, 0, False], [0, None, None, 0, False],
          [0x3c, None, None, 0x10000, True], [0x04, None, None, 0x10000, True],
          [0x38, None, None, 0, False]],
         [[s["share_flags"], s["scale_field"],
           s["share_asset_scale_field"], s["vault_flags"],
           s["owner_authorized"]]
          for s in (create_apply(prior=100)[2],
                    create_apply(prior=100, asset="native",
                                 nontransferable=True)[2],
                    create_apply(prior=100, asset="mpt", private=True)[2],
                    create_apply(prior=100, scale=0, private=True,
                                 nontransferable=True)[2],
                    create_apply(prior=100, scale=0)[2])])
    case("pseudo_account_attempts_and_flags",
         [0, 1, None, 0x100000 | 0x800000 | 0x1000000, 0],
         [pseudo_address(set()), pseudo_address({0}),
          pseudo_address(set(range(256))), PSEUDO_FLAGS, 0])
    case("deposit_preflight",
         ["temMALFORMED", "temBAD_AMOUNT", "temBAD_AMOUNT", "tesSUCCESS"],
         [deposit_preflight(vault_id=0), deposit_preflight(amount=F(0)),
          deposit_preflight(amount=F(-1)), deposit_preflight()])
    case("deposit_preclaim_order",
         ["tecNO_ENTRY", "tecWRONG_ASSET", "tecNO_AUTH", "tefINTERNAL",
          "tefINTERNAL", "tecFROZEN", "tecLOCKED", "tecLOCKED",
          "tecNO_AUTH", "tecNO_AUTH", "tesSUCCESS", "tecOBJECT_NOT_FOUND",
          "tecNO_LINE", "tecINSUFFICIENT_FUNDS", "tesSUCCESS"],
         [deposit_preclaim(vault=False),
          deposit_preclaim(asset_match=False),
          deposit_preclaim(transfer="tecNO_AUTH"),
          deposit_preclaim(share_locked=True),
          deposit_preclaim(issuance=False),
          deposit_preclaim(frozen_asset="iou"),
          deposit_preclaim(frozen_asset="mpt"),
          deposit_preclaim(frozen_share=True),
          deposit_preclaim(private=True),
          deposit_preclaim(private=True, domain=7,
                           domain_result="tecNO_AUTH"),
          deposit_preclaim(private=True, domain=7,
                           domain_result="tecEXPIRED"),
          deposit_preclaim(private=True, domain=7,
                           domain_result="tecOBJECT_NOT_FOUND"),
          deposit_preclaim(require_auth="tecNO_LINE"),
          deposit_preclaim(holds=F(0)),
          deposit_preclaim(private=True, is_owner=True)])
    case("can_transfer_rules",
         ["tecOBJECT_NOT_FOUND", "tecNO_AUTH", "tesSUCCESS", "tesSUCCESS",
          "terNO_RIPPLE", "tesSUCCESS", "tesSUCCESS"],
         [can_transfer("mpt", issuance_exists=False),
          can_transfer("mpt", can_transfer_flag=False),
          can_transfer("mpt", can_transfer_flag=False, to_is_issuer=True),
          can_transfer("iou", ripple_disabled_from=True),
          can_transfer("iou", ripple_disabled_from=True,
                       ripple_disabled_to=True),
          can_transfer("iou", from_is_issuer=True,
                       ripple_disabled_from=True, ripple_disabled_to=True),
          can_transfer("native")])
    case("conversion_first_deposit_scale",
         [1000000, 1500000, 100, 7, "3/2", 0],
         [assets_to_shares_deposit(0, 999, 6, F(1)),
          assets_to_shares_deposit(0, 0, 6, F(3, 2)),
          assets_to_shares_deposit(0, 0, 0, F(100)),
          assets_to_shares_deposit(0, 0, 0, F(7)),
          num(shares_to_assets_deposit(0, 0, 6, 1500000)),
          assets_to_shares_deposit(0, 0, 6, F(1, 10**7))])
    case("conversion_deposit_truncate_and_taken",
         [3, "9/10", 0, "1/10"],
         [assets_to_shares_deposit(3, 10, 0, F(1)),
          num(shares_to_assets_deposit(3, 10, 0, 3)),
          assets_to_shares_deposit(1000, 10, 0, F(1)),
          num(F(1) - shares_to_assets_deposit(3, 10, 0, 3))])
    case("deposit_apply_precision_loss_and_limit",
         [["tecPRECISION_LOSS", 1000, 1000, 10],
          ["tecLIMIT_EXCEEDED", 90, 90, 90],
          ["tesSUCCESS", 100, 100, 100, 10, 10],
          ["tesSUCCESS", 1000000, 1000000, 1000000, 1, 1]],
         [deposit_apply(1000, 1000, 10, 0, F(1)),
          deposit_apply(90, 90, 90, 0, F(11), maximum=100),
          deposit_apply(90, 90, 90, 0, F(10), maximum=100),
          deposit_apply(999999, 999999, 999999, 0, F(1), maximum=0)])
    case("deposit_apply_taken_less_than_offered",
         [["tesSUCCESS", "39/10", "39/10", 13, 3, "9/10"]],
         [deposit_apply(3, 3, 10, 0, F(1))])
    case("withdraw_preflight",
         ["temMALFORMED", "temBAD_AMOUNT", "temMALFORMED", "tesSUCCESS",
          "tesSUCCESS"],
         [withdraw_preflight(vault_id=0), withdraw_preflight(amount=F(0)),
          withdraw_preflight(destination=0),
          withdraw_preflight(destination=7), withdraw_preflight()])
    case("withdraw_preclaim_order",
         ["tecNO_ENTRY", "tecWRONG_ASSET", "terNO_RIPPLE", "tefINTERNAL",
          "tecNO_PERMISSION", "tecNO_LINE", "tecFROZEN", "tecLOCKED",
          "tecLOCKED", "tesSUCCESS"],
         [withdraw_preclaim(vault=False),
          withdraw_preclaim(asset_ok=False),
          withdraw_preclaim(transfer="terNO_RIPPLE"),
          withdraw_preclaim(policy=2),
          withdraw_preclaim(can_withdraw="tecNO_PERMISSION"),
          withdraw_preclaim(require_auth="tecNO_LINE"),
          withdraw_preclaim(frozen_dst="iou"),
          withdraw_preclaim(frozen_dst="mpt"),
          withdraw_preclaim(frozen_share=True),
          withdraw_preclaim()])
    case("conversion_withdraw_round_nearest",
         [3, 4, 2, 4, 3, 0],
         [assets_to_shares_withdraw(3, 0, 10, F(1)),
          assets_to_shares_withdraw(3, 0, 10, F(11, 10)),
          assets_to_shares_withdraw(4, 0, 10, F(1)),   # 2.5 -> 2 even
          assets_to_shares_withdraw(4, 0, 14, F(1)),   # 3.5 -> 4 even
          assets_to_shares_withdraw(3, 0, 10, F(11, 10), truncate=True),
          assets_to_shares_withdraw(0, 0, 10, F(1))])
    case("conversion_withdraw_loss_socialization",
         [8, 5, 10, 4, 0],
         [num(shares_to_assets_withdraw(10, 2, 10, 10)),
          assets_to_shares_withdraw(10, 2, 10, F(4)),
          num(shares_to_assets_deposit(10, 10, 0, 10)),
          assets_to_shares_deposit(10, 10, 0, F(4)),
          assets_to_shares_withdraw(10, 10, 10, F(1))])
    case("withdraw_apply_fixed_assets_and_shares",
         [["tesSUCCESS", "9/5", "9/5", 6, 4, "6/5"],
          ["tesSUCCESS", "21/10", "21/10", 7, 3, "9/10"],
          ["tesSUCCESS", "12/5", "12/5", 6, 4, "8/5"],
          ["tecPRECISION_LOSS", 1000, 1000, 10],
          ["tecINSUFFICIENT_FUNDS", 10, 10, 10],
          ["tecINSUFFICIENT_FUNDS", 10, 2, 10]],
         [withdraw_apply(3, 3, 0, 10, F(11, 10)),
          withdraw_apply(3, 3, 0, 10, F(1)),
          withdraw_apply(4, 4, 0, 10, 4, fixed="shares"),
          withdraw_apply(1000, 1000, 0, 10, F(1)),
          withdraw_apply(10, 10, 0, 10, F(5), held_shares=4),
          withdraw_apply(10, 2, 0, 10, F(5))])
    case("withdraw_available_below_total",
         [["tecINSUFFICIENT_FUNDS", 10, 3, 10],
          ["tesSUCCESS", 7, 0, 7, 3, 3]],
         [withdraw_apply(10, 3, 0, 10, F(4)),
          withdraw_apply(10, 3, 0, 10, F(3))])
    case("set_extra_and_preflight",
         ["temDISABLED", "temMALFORMED", "temMALFORMED", "temMALFORMED",
          "temMALFORMED", "temMALFORMED", "tesSUCCESS", "tesSUCCESS",
          "tesSUCCESS"],
         [gate(True, set_extra(7, False), True, "tesSUCCESS"),
          set_preflight(vault_id=0, data_len=1),
          set_preflight(data_len=0), set_preflight(data_len=257),
          set_preflight(assets_max=-1), set_preflight(),
          set_preflight(domain=0), set_preflight(data_len=256),
          set_preflight(assets_max=0)])
    case("set_preclaim_domain_rules",
         ["tecNO_ENTRY", "tecNO_PERMISSION", "tecNO_PERMISSION",
          "tecOBJECT_NOT_FOUND", "tesSUCCESS", "tesSUCCESS"],
         [set_preclaim(vault=False), set_preclaim(is_owner=False),
          set_preclaim(domain=7, private=False),
          set_preclaim(domain=7, domain_exists=False),
          set_preclaim(domain=0, domain_exists=False),
          set_preclaim(domain=7)])
    case("set_apply_mutable_fields",
         [["tecLIMIT_EXCEEDED",
           {"data": None, "maximum": 5, "domain": None}],
          ["tesSUCCESS", {"data": "x", "maximum": 0, "domain": None}],
          ["tesSUCCESS", {"data": None, "maximum": None, "domain": 7}],
          ["tesSUCCESS", {"data": None, "maximum": None, "domain": None}]],
         [set_apply(10, assets_max=5),
          set_apply(10, data="x", assets_max=0),
          set_apply(10, domain=7),
          set_apply(10, domain=0, cur_domain=7)])
    case("delete_preflight_and_preclaim_order",
         ["temMALFORMED", "tecNO_ENTRY", "tecNO_PERMISSION",
          "tecHAS_OBLIGATIONS", "tecHAS_OBLIGATIONS",
          "tecOBJECT_NOT_FOUND", "tecNO_PERMISSION",
          "tecHAS_OBLIGATIONS", "tesSUCCESS"],
         [delete_preflight(vault_id=0),
          delete_preclaim(vault=False),
          delete_preclaim(is_owner=False),
          delete_preclaim(available=F(1)),
          delete_preclaim(total=F(1)),
          delete_preclaim(issuance=False),
          delete_preclaim(issuer_ok=False),
          delete_preclaim(outstanding=1),
          delete_preclaim()])
    case("delete_apply_owner_counts",
         [["tesSUCCESS", 0, 0], ["tesSUCCESS", 1, 0],
          ["tecHAS_OBLIGATIONS", 3, 1], ["tecHAS_OBLIGATIONS", 3, 1]],
         [delete_apply(3), delete_apply(3, owner_mptoken=False),
          delete_apply(3, pseudo_balance=1),
          delete_apply(3, pseudo_dir=True)])
    case("clawback_preflight",
         ["temMALFORMED", "temBAD_AMOUNT", "temMALFORMED", "tesSUCCESS",
          "tesSUCCESS"],
         [clawback_preflight(vault_id=0),
          clawback_preflight(amount=F(-1)),
          clawback_preflight(amount=F(1), asset="native"),
          clawback_preflight(amount=F(0)),
          clawback_preflight()])
    case("clawback_preclaim_share_burn",
         ["tecNO_PERMISSION", "tecNO_PERMISSION", "tecNO_PERMISSION",
          "tecLIMIT_EXCEEDED", "tesSUCCESS", "tesSUCCESS"],
         [clawback_preclaim(amount_asset="share", total=F(0),
                            available=F(0)),
          clawback_preclaim(amount_asset="share", is_owner=True,
                            shares_total=0, total=F(0), available=F(0)),
          clawback_preclaim(amount_asset="share", is_owner=True),
          clawback_preclaim(amount_asset="share", is_owner=True,
                            total=F(0), available=F(0), amount=F(5),
                            holder_shares=10),
          clawback_preclaim(amount_asset="share", is_owner=True,
                            total=F(0), available=F(0), amount=F(10)),
          clawback_preclaim(amount_asset="share", is_owner=True,
                            total=F(0), available=F(0), amount=F(0))])
    case("clawback_preclaim_asset_issuer",
         ["tecWRONG_ASSET", "tecNO_PERMISSION", "tecNO_PERMISSION",
          "tecNO_PERMISSION", "tecNO_PERMISSION", "tecNO_PERMISSION",
          "tecNO_PERMISSION", "tesSUCCESS", "tesSUCCESS",
          "tecWRONG_ASSET", "tesSUCCESS", "tefINTERNAL",
          "tecOBJECT_NOT_FOUND"],
         [clawback_preclaim(ambiguous=True),
          clawback_preclaim(asset="native", is_issuer=True),
          clawback_preclaim(),
          clawback_preclaim(is_issuer=True, holder_is_issuer=True),
          clawback_preclaim(asset="mpt", is_issuer=True,
                            can_clawback=False),
          clawback_preclaim(is_issuer=True, allow_clawback=False),
          clawback_preclaim(is_issuer=True, no_freeze=True),
          clawback_preclaim(is_issuer=True),
          clawback_preclaim(asset="mpt", is_issuer=True),
          clawback_preclaim(amount_asset="other", is_issuer=True),
          clawback_preclaim(ambiguous=True, asset="native",
                            amount_asset="share", is_owner=True,
                            total=F(0), available=F(0)),
          clawback_preclaim(share_issuance=False, is_issuer=True),
          clawback_preclaim(asset="mpt", is_issuer=True,
                            asset_issuance=False)])
    case("clawback_apply_all_and_partial",
         [["tesSUCCESS", 6, 6, 6, 4, 4],
          ["tesSUCCESS", "34/5", "34/5", 6, 4, "16/5"]],
         [clawback_apply(10, 10, 0, 10, F(0), 4),
          clawback_apply(10, 10, 2, 10, F(0), 4)])
    case("clawback_apply_cap_to_available",
         [[3, 3], ["tesSUCCESS", 7, 0, 7, 3, 3]],
         [clawback_assets(10, 3, 0, 10, F(8), 10),
          clawback_apply(10, 3, 0, 10, F(8), 10)])
    case("clawback_zero_amount_not_capped_to_available",
         [[10, 10], ["tesSUCCESS", 0, -7, 0, 10, 10]],
         [clawback_assets(10, 3, 0, 10, F(0), 10),
          clawback_apply(10, 3, 0, 10, F(0), 10)])
    case("clawback_apply_precision_and_owner_burn",
         [["tecPRECISION_LOSS", 1000, 1000, 10],
          ["tesSUCCESS", 0, 0, 0, 10, 0]],
         [clawback_apply(1000, 1000, 0, 10, F(1), 10),
          clawback_apply(0, 0, 0, 10, F(0), 10, owner_burn=True)])
    case("lifecycle_create_deposit_withdraw_delete",
         ["tesSUCCESS", ["tesSUCCESS", 100, 100, 100000000, 100000000, 100],
          ["tesSUCCESS", 60, 60, 60000000, 40000000, 40],
          "tecHAS_OBLIGATIONS", "tesSUCCESS"],
         [create_apply(prior=100)[0],
          deposit_apply(0, 0, 0, 6, F(100)),
          withdraw_apply(100, 100, 0, 100000000, F(40)),
          delete_preclaim(total=F(60), available=F(60),
                          outstanding=60000000),
          delete_preclaim()])
    case("lifecycle_loss_then_new_deposit",
         [["tesSUCCESS", 6, 6, 5, 5, 4],
          ["tesSUCCESS", 14, 14, 14, 4, 4]],
         [withdraw_apply(10, 10, 2, 10, F(4)),
          deposit_apply(10, 10, 10, 0, F(4))])
    case("require_auth_and_domain_inputs",
         ["tecNO_LINE", "tecNO_AUTH", "tecOBJECT_NOT_FOUND", "tesSUCCESS",
          "tesSUCCESS"],  # 4th: tecEXPIRED domain result suppressed
         [deposit_preclaim(require_auth="tecNO_LINE"),
          deposit_preclaim(private=True, domain=7,
                           domain_result="tecNO_AUTH"),
          deposit_preclaim(private=True, domain=7,
                           domain_result="tecOBJECT_NOT_FOUND"),
          deposit_preclaim(private=True, domain=7,
                           domain_result="tecEXPIRED"),
          deposit_preclaim(private=True, domain=7,
                           domain_result="tesSUCCESS")])
    case("exact_result_codes",
         [-299, -298, -276, -273, -96, -90, -86, 0, 128, 134, 135, 137,
          139, 140, 141, 148, 151, 159, 160, 192, 194, 195, 197],
         [CODES[k] for k in
          ["temMALFORMED", "temBAD_AMOUNT", "temINVALID_FLAG",
           "temDISABLED", "terNO_ACCOUNT", "terNO_RIPPLE",
           "terADDRESS_COLLISION", "tesSUCCESS", "tecPATH_DRY",
           "tecNO_AUTH", "tecNO_LINE", "tecFROZEN", "tecNO_PERMISSION",
           "tecNO_ENTRY", "tecINSUFFICIENT_RESERVE", "tecEXPIRED",
           "tecHAS_OBLIGATIONS", "tecINSUFFICIENT_FUNDS",
           "tecOBJECT_NOT_FOUND", "tecLOCKED", "tecWRONG_ASSET",
           "tecLIMIT_EXCEEDED", "tecPRECISION_LOSS"]])
    digest = hashlib.sha256(json.dumps(
        CONSTANTS, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    case("constants_canonical_sha256_full",
         EXPECTED_CONSTANTS_SHA256, digest)
    overall = all(c["pass"] for c in CASES)
    print(json.dumps({"cases": CASES,
                      "constants_canonical_sha256": digest,
                      "overall_pass": overall, "pinned_commit": PIN},
                     indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if overall else 'FAIL'}: "
          f"{sum(c['pass'] for c in CASES)}/{len(CASES)} cases passed",
          file=sys.stderr)
    return 0 if overall else 1

if __name__ == "__main__":
    sys.exit(main())
