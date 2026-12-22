#!/usr/bin/env bash
# Fetch postfiatd at the pinned commit, verify HEAD, and grep anchor
# symbols as spot checks. The greps below are anchors only: they do
# not verify every line cited in REPORT.md.
set -euo pipefail
PIN=0085a1ff885d6a446369cf73a4430f75af22be55
WORK="$(mktemp -d)"
echo "+ git init $WORK && cd $WORK"
git init -q "$WORK" && cd "$WORK"
echo "+ git remote add origin https://github.com/postfiatorg/postfiatd.git"
git remote add origin https://github.com/postfiatorg/postfiatd.git
echo "+ git fetch --depth 1 origin $PIN"
git fetch -q --depth 1 origin "$PIN"
echo "+ git checkout FETCH_HEAD"
git checkout -q FETCH_HEAD
echo "+ git rev-parse HEAD"
HEAD_SHA="$(git rev-parse HEAD)"
echo "$HEAD_SHA"
test "$HEAD_SHA" = "$PIN"
echo "PIN VERIFIED: HEAD == $PIN"
echo "+ grep -n vaultStrategyFirstComeFirstServe include/xrpl/protocol/Protocol.h"
grep -n "vaultStrategyFirstComeFirstServe" include/xrpl/protocol/Protocol.h
echo "+ grep -n vaultMaximumIOUScale include/xrpl/protocol/Protocol.h"
grep -n "vaultMaximumIOUScale" include/xrpl/protocol/Protocol.h
echo "+ grep -n ttVAULT_CREATE include/xrpl/protocol/detail/transactions.macro"
grep -n "ttVAULT_CREATE" include/xrpl/protocol/detail/transactions.macro
echo "+ grep -n ltVAULT include/xrpl/protocol/detail/ledger_entries.macro"
grep -n "ltVAULT" include/xrpl/protocol/detail/ledger_entries.macro
echo "+ grep -n VaultCreate::preflight src/xrpld/app/tx/detail/VaultCreate.cpp"
grep -n "VaultCreate::preflight" src/xrpld/app/tx/detail/VaultCreate.cpp
echo "+ grep -n VaultDeposit::preclaim src/xrpld/app/tx/detail/VaultDeposit.cpp"
grep -n "VaultDeposit::preclaim" src/xrpld/app/tx/detail/VaultDeposit.cpp
echo "+ grep -n VaultWithdraw::doApply src/xrpld/app/tx/detail/VaultWithdraw.cpp"
grep -n "VaultWithdraw::doApply" src/xrpld/app/tx/detail/VaultWithdraw.cpp
echo "+ grep -n VaultSet::preclaim src/xrpld/app/tx/detail/VaultSet.cpp"
grep -n "VaultSet::preclaim" src/xrpld/app/tx/detail/VaultSet.cpp
echo "+ grep -n VaultDelete::preclaim src/xrpld/app/tx/detail/VaultDelete.cpp"
grep -n "VaultDelete::preclaim" src/xrpld/app/tx/detail/VaultDelete.cpp
echo "+ grep -n VaultClawback::preclaim src/xrpld/app/tx/detail/VaultClawback.cpp"
grep -n "VaultClawback::preclaim" src/xrpld/app/tx/detail/VaultClawback.cpp
echo "+ grep -n assetsToSharesDeposit src/libxrpl/ledger/View.cpp"
grep -n "assetsToSharesDeposit" src/libxrpl/ledger/View.cpp
echo "+ grep -n sharesToAssetsWithdraw src/libxrpl/ledger/View.cpp"
grep -n "sharesToAssetsWithdraw" src/libxrpl/ledger/View.cpp
echo "+ grep -n pseudoAccountAddress src/libxrpl/ledger/View.cpp"
grep -n "pseudoAccountAddress" src/libxrpl/ledger/View.cpp
echo "+ grep -n tecLIMIT_EXCEEDED include/xrpl/protocol/TER.h"
grep -n "tecLIMIT_EXCEEDED" include/xrpl/protocol/TER.h
echo "UPSTREAM PIN CHECK PASS"
