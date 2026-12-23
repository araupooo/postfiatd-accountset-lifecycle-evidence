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
echo "+ grep -n ttACCOUNT_SET include/xrpl/protocol/detail/transactions.macro"
grep -n "ttACCOUNT_SET" include/xrpl/protocol/detail/transactions.macro
echo "+ grep -n ltACCOUNT_ROOT include/xrpl/protocol/detail/ledger_entries.macro"
grep -n "ltACCOUNT_ROOT" include/xrpl/protocol/detail/ledger_entries.macro
echo "+ grep -n asfDisableMaster include/xrpl/protocol/TxFlags.h"
grep -n "asfDisableMaster" include/xrpl/protocol/TxFlags.h
echo "+ grep -n DepositAuth include/xrpl/protocol/detail/features.macro"
grep -n "DepositAuth" include/xrpl/protocol/detail/features.macro
echo "+ grep -n SetAccount::preflight src/xrpld/app/tx/detail/SetAccount.cpp"
grep -n "SetAccount::preflight" src/xrpld/app/tx/detail/SetAccount.cpp
echo "+ grep -n SetAccount::checkPermission src/xrpld/app/tx/detail/SetAccount.cpp"
grep -n "SetAccount::checkPermission" src/xrpld/app/tx/detail/SetAccount.cpp
echo "+ grep -n SetAccount::preclaim src/xrpld/app/tx/detail/SetAccount.cpp"
grep -n "SetAccount::preclaim" src/xrpld/app/tx/detail/SetAccount.cpp
echo "+ grep -n SetAccount::doApply src/xrpld/app/tx/detail/SetAccount.cpp"
grep -n "SetAccount::doApply" src/xrpld/app/tx/detail/SetAccount.cpp
echo "+ grep -n tecNO_ALTERNATIVE_KEY include/xrpl/protocol/TER.h"
grep -n "tecNO_ALTERNATIVE_KEY" include/xrpl/protocol/TER.h
echo "UPSTREAM PIN CHECK PASS"
