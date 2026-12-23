#!/usr/bin/env python3
"""Offline postfiatd AccountSet lifecycle model.

Pinned postfiatd 0085a1ff885d6a446369cf73a4430f75af22be55.
Tx type (include/xrpl/protocol/detail/transactions.macro:97-114):
ttACCOUNT_SET 3, Delegation::notDelegatable, uint256{} feature
field, noPriv; optional sfEmailHash, sfWalletLocator,
sfWalletSize, sfMessageKey, sfDomain, sfTransferRate, sfSetFlag,
sfClearFlag, sfTickSize, sfNFTokenMinter, sfExclusionAdd,
sfExclusionRemove. Entry ltACCOUNT_ROOT 0x0061
(include/xrpl/protocol/detail/ledger_entries.macro:148-173):
sfAccount/sfSequence/sfBalance/sfOwnerCount/sfPreviousTxnID/
sfPreviousTxnLgrSeq required; sfAccountTxnID, sfRegularKey,
sfEmailHash, sfWalletLocator, sfWalletSize, sfMessageKey,
sfTransferRate, sfDomain, sfTickSize, sfTicketCount,
sfNFTokenMinter optional.
Legacy tx flags and asf values: include/xrpl/protocol/TxFlags.h
:60-95 (tfFullyCanonicalSig 0x80000000, tfInnerBatchTxn
0x40000000, tfRequireDestTag 0x00010000, tfOptionalDestTag
0x00020000, tfRequireAuth 0x00040000, tfOptionalAuth 0x00080000,
tfDisallowXRP 0x00100000, tfAllowXRP 0x00200000, tfAccountSetMask
:72-74; asfRequireDest 1 .. asfAllowTrustLineLocking 17, with
asfTshCollect 11 reserved/commented :87-89). Ledger flags:
include/xrpl/protocol/LedgerFormats.h:125-151.
Transactor: src/xrpld/app/tx/detail/SetAccount.cpp (677 lines;
makeTxConsequences :36-60, getFlagsMask :62-66, preflight
:68-189, checkPermission :191-244, preclaim :246-309, doApply
:311-675) and SetAccount.h:29-57 (ConsequencesFactory Custom
:32, alias AccountSet :57). Bounds: QUALITY_ONE 1000000000
include/xrpl/protocol/Quality.h:102, minTickSize 3 / maxTickSize
16 :116-117, maxDomainLength 256
include/xrpl/protocol/Protocol.h:235. publicKeyType: 33 bytes,
prefix 0xED ed25519 or 0x02/0x03 secp256k1, else nullopt
(src/libxrpl/protocol/PublicKey.cpp:223-236). Fields
(include/xrpl/protocol/detail/sfields.macro): sfTickSize UINT8
:43, sfTransferRate UINT32 :77, sfWalletSize UINT32 :78,
sfSetFlag UINT32 :101, sfClearFlag UINT32 :102, sfEmailHash
UINT128 :172, sfWalletLocator UINT256 :191, sfAccountTxnID
UINT256 :193, sfMessageKey VL :290, sfDomain VL :295,
sfRegularKey ACCOUNT :331, sfNFTokenMinter ACCOUNT :332,
sfExclusionAdd ACCOUNT :348.
Features (include/xrpl/protocol/detail/features.macro):
TokenEscrow :47 DefaultNo; Clawback :86, DisallowIncoming :92,
DepositAuth :124, all Supported::yes VoteBehavior::DefaultYes;
NonFungibleTokensV1 :141 Supported::yes VoteBehavior::Obsolete.
Generic order: Transactor.h:410-435 invokePreflight (tx-type
feature, checkExtraFeatures, preflight1 with getFlagsMask,
specific preflight, preflight2, preflightSigValidated);
preflight0 flag-mask rejection temINVALID_FLAG
Transactor.cpp:87-93; applySteps.cpp:171-234 invoke_preclaim
(checkSeqProxy, checkPriorTxAndLastLedger, checkSign, checkFee,
checkPermission, specific preclaim).
Regular key: SetRegularKey.cpp:51-62 preflight, :64-91 doApply
(remove guard :78-86). Account delete destination flags:
DeleteAccount.cpp:241-260; non-obligation deleters incl.
ltSIGNER_LIST :201-226, obligation scan :330-362.
This model is synthetic: it does not execute postfiatd code.
"""
import copy
import hashlib
import json
import sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"

TF = {"fully_canonical": 0x80000000, "inner_batch": 0x40000000,
      "require_dest": 0x00010000, "optional_dest": 0x00020000,
      "require_auth": 0x00040000, "optional_auth": 0x00080000,
      "disallow_xrp": 0x00100000, "allow_xrp": 0x00200000}
TF_UNIVERSAL = TF["fully_canonical"] | TF["inner_batch"]
TF_ACCOUNTSET_MASK = ~(TF_UNIVERSAL | TF["require_dest"] |
                       TF["optional_dest"] | TF["require_auth"] |
                       TF["optional_auth"] | TF["disallow_xrp"] |
                       TF["allow_xrp"]) & 0xFFFFFFFF
ASF = {"require_dest": 1, "require_auth": 2, "disallow_xrp": 3,
       "disable_master": 4, "account_txn_id": 5, "no_freeze": 6,
       "global_freeze": 7, "default_ripple": 8, "deposit_auth": 9,
       "authorized_nft_minter": 10, "tsh_collect_reserved": 11,
       "disallow_incoming_nft_offer": 12,
       "disallow_incoming_check": 13,
       "disallow_incoming_paychan": 14,
       "disallow_incoming_trustline": 15,
       "allow_trustline_clawback": 16,
       "allow_trustline_locking": 17}
LSF = {"password_spent": 0x00010000, "require_dest": 0x00020000,
       "require_auth": 0x00040000, "disallow_xrp": 0x00080000,
       "disable_master": 0x00100000, "no_freeze": 0x00200000,
       "global_freeze": 0x00400000, "default_ripple": 0x00800000,
       "deposit_auth": 0x01000000,
       "disallow_incoming_nft_offer": 0x04000000,
       "disallow_incoming_check": 0x08000000,
       "disallow_incoming_paychan": 0x10000000,
       "disallow_incoming_trustline": 0x20000000,
       "allow_trustline_locking": 0x40000000,
       "allow_trustline_clawback": 0x80000000}
CODES = {"telBAD_DOMAIN": -398, "telBAD_PUBLIC_KEY": -396,
         "temMALFORMED": -299, "temBAD_TRANSFER_RATE": -280,
         "temINVALID_FLAG": -276, "temBAD_TICK_SIZE": -269,
         "tefINTERNAL": -192, "terNO_ACCOUNT": -96,
         "terOWNERS": -93, "tesSUCCESS": 0,
         "tecNO_ALTERNATIVE_KEY": 130, "tecOWNERS": 132,
         "tecNO_PERMISSION": 139, "tecNEED_MASTER_KEY": 142,
         "tecDST_TAG_NEEDED": 143, "tecHAS_OBLIGATIONS": 151,
         "tecNO_DST": 124, "tecNO_DELEGATE_PERMISSION": 198}
CONSTANTS = {"pin": PIN, "tx_type": 3, "entry_type": 0x0061,
             "tf": TF, "tf_accountset_mask": TF_ACCOUNTSET_MASK,
             "asf": ASF, "lsf": LSF, "codes": CODES,
             "quality_one": 1000000000, "min_tick": 3,
             "max_tick": 16, "max_domain": 256}
EXPECTED_CONSTANTS_SHA256 = "752c968fac8495bb0d2aa9b432e63dbb7b6ce04d70898722d48c1dff30c75e44"

ALL_RULES = {"deposit_auth": True, "nft_v1": True,
             "disallow_incoming": True, "token_escrow": True,
             "clawback": True}
NO_RULES = {k: False for k in ALL_RULES}


def tx(**kw):
    base = {"flags": 0, "set_flag": 0, "clear_flag": 0, "fields": {}}
    base.update(kw)
    return base


def state(flags=0, fields=None, regular_key=False, signer_list=False,
          owner_dir_empty=True, exists=True):
    return {"flags": flags, "fields": dict(fields or {}),
            "regular_key": regular_key, "signer_list": signer_list,
            "owner_dir_empty": owner_dir_empty, "exists": exists}


def consequences(t):
    # SetAccount.cpp:36-60
    if t["flags"] & (TF["require_auth"] | TF["optional_auth"]):
        return "blocker"
    for v in (t["set_flag"], t["clear_flag"]):
        if v in (ASF["require_auth"], ASF["disable_master"],
                 ASF["account_txn_id"]):
            return "blocker"
    return "normal"


def public_key_type(b):
    # PublicKey.cpp:223-236: shape only, no curve-point check
    if len(b) == 33 and b[0] in (0xED, 0x02, 0x03):
        return True
    return False


def preflight(t, rules=ALL_RULES):
    # SetAccount.cpp:68-189, branch order preserved
    f, s, c, fields = t["flags"], t["set_flag"], t["clear_flag"], t["fields"]
    if s != 0 and s == c:
        return "temINVALID_FLAG"
    if ((f & TF["require_auth"]) or s == ASF["require_auth"]) and \
       ((f & TF["optional_auth"]) or c == ASF["require_auth"]):
        return "temINVALID_FLAG"
    if ((f & TF["require_dest"]) or s == ASF["require_dest"]) and \
       ((f & TF["optional_dest"]) or c == ASF["require_dest"]):
        return "temINVALID_FLAG"
    if ((f & TF["disallow_xrp"]) or s == ASF["disallow_xrp"]) and \
       ((f & TF["allow_xrp"]) or c == ASF["disallow_xrp"]):
        return "temINVALID_FLAG"
    if "transfer_rate" in fields:
        r = fields["transfer_rate"]
        if (r and r < 1000000000) or r > 2000000000:
            return "temBAD_TRANSFER_RATE"
    if "tick_size" in fields:
        v = fields["tick_size"]
        if v and (v < 3 or v > 16):
            return "temBAD_TICK_SIZE"
    if "message_key" in fields:
        mk = fields["message_key"]
        if len(mk) and not public_key_type(mk):
            return "telBAD_PUBLIC_KEY"
    if "domain" in fields and len(fields["domain"]) > 256:
        return "telBAD_DOMAIN"
    if rules["nft_v1"]:
        if s == ASF["authorized_nft_minter"] and \
                "nft_minter" not in fields:
            return "temMALFORMED"
        if c == ASF["authorized_nft_minter"] and \
                "nft_minter" in fields:
            return "temMALFORMED"
    return "tesSUCCESS"


def check_permission(t, delegate=None, granular=()):
    # SetAccount.cpp:191-244; delegate None = no sfDelegate,
    # False = delegate field but no entry, True = entry exists
    if delegate is None:
        return "tesSUCCESS"
    if delegate is False:
        return "tecNO_DELEGATE_PERMISSION"
    if t["set_flag"] != 0 or t["clear_flag"] != 0 or \
            t["flags"] & (~TF_UNIVERSAL & 0xFFFFFFFF):
        return "tecNO_DELEGATE_PERMISSION"
    fields = t["fields"]
    if "email_hash" in fields and "email" not in granular:
        return "tecNO_DELEGATE_PERMISSION"
    if "wallet_locator" in fields or "nft_minter" in fields:
        return "tecNO_DELEGATE_PERMISSION"
    if "message_key" in fields and "message_key" not in granular:
        return "tecNO_DELEGATE_PERMISSION"
    if "domain" in fields and "domain" not in granular:
        return "tecNO_DELEGATE_PERMISSION"
    if "transfer_rate" in fields and "transfer_rate" not in granular:
        return "tecNO_DELEGATE_PERMISSION"
    if "tick_size" in fields and "tick_size" not in granular:
        return "tecNO_DELEGATE_PERMISSION"
    return "tesSUCCESS"


def preclaim(st, t, rules=ALL_RULES, retry=False):
    # SetAccount.cpp:246-309
    if not st["exists"]:
        return "terNO_ACCOUNT"
    s = t["set_flag"]
    b_set_auth = bool(t["flags"] & TF["require_auth"]) or \
        s == ASF["require_auth"]
    if b_set_auth and not st["flags"] & LSF["require_auth"]:
        if not st["owner_dir_empty"]:
            return "terOWNERS" if retry else "tecOWNERS"
    if rules["clawback"]:
        if s == ASF["allow_trustline_clawback"]:
            if st["flags"] & LSF["no_freeze"]:
                return "tecNO_PERMISSION"
            if not st["owner_dir_empty"]:
                return "tecOWNERS"
        elif s == ASF["no_freeze"]:
            if st["flags"] & LSF["allow_trustline_clawback"]:
                return "tecNO_PERMISSION"
    return "tesSUCCESS"


def do_apply(st, t, rules=ALL_RULES, sig="master"):
    # SetAccount.cpp:311-675. sig: master|regular|multisig.
    # sigWithMaster :340-351 is true only for a valid-shaped
    # SigningPubKey whose account id equals the account.
    st = copy.deepcopy(st)
    if not st["exists"]:
        return "tefINTERNAL", st
    flags_in = st["flags"]
    out = flags_in
    f, s, c, fields = t["flags"], t["set_flag"], t["clear_flag"], t["fields"]
    sig_master = sig == "master"
    pairs = [("require_auth", TF["require_auth"], TF["optional_auth"]),
             ("require_dest", TF["require_dest"], TF["optional_dest"]),
             ("disallow_xrp", TF["disallow_xrp"], TF["allow_xrp"])]
    # legacy pairs applied in auth, dest, xrp order :356-396;
    # each conditional on current stored bit (idempotent)
    for name, tf_set, tf_clear in pairs:
        if ((f & tf_set) or s == ASF[name]) and not flags_in & LSF[name]:
            out |= LSF[name]
        if ((f & tf_clear) or c == ASF[name]) and flags_in & LSF[name]:
            out &= ~LSF[name]
    if s == ASF["disable_master"] and not flags_in & LSF["disable_master"]:
        if not sig_master:
            return "tecNEED_MASTER_KEY", _discard(st, flags_in)
        if not st["regular_key"] and not st["signer_list"]:
            return "tecNO_ALTERNATIVE_KEY", _discard(st, flags_in)
        out |= LSF["disable_master"]
    if c == ASF["disable_master"] and flags_in & LSF["disable_master"]:
        out &= ~LSF["disable_master"]
    if s == ASF["default_ripple"]:
        out |= LSF["default_ripple"]
    elif c == ASF["default_ripple"]:
        out &= ~LSF["default_ripple"]
    if s == ASF["no_freeze"]:
        if not sig_master and not flags_in & LSF["disable_master"]:
            return "tecNEED_MASTER_KEY", _discard(st, flags_in)
        out |= LSF["no_freeze"]
    # no clear branch for no_freeze exists in the source
    if s == ASF["global_freeze"]:
        out |= LSF["global_freeze"]
    if s != ASF["global_freeze"] and c == ASF["global_freeze"] and \
            not out & LSF["no_freeze"]:
        out &= ~LSF["global_freeze"]
    if s == ASF["account_txn_id"] and "account_txn_id" not in st["fields"]:
        st["fields"]["account_txn_id"] = 0
    if c == ASF["account_txn_id"] and "account_txn_id" in st["fields"]:
        del st["fields"]["account_txn_id"]
    if rules["deposit_auth"]:
        if s == ASF["deposit_auth"]:
            out |= LSF["deposit_auth"]
        elif c == ASF["deposit_auth"]:
            out &= ~LSF["deposit_auth"]
    for name in ("email_hash", "wallet_locator"):
        if name in fields:
            if not fields[name]:
                st["fields"].pop(name, None)
            else:
                st["fields"][name] = fields[name]
    for name in ("message_key", "domain"):
        if name in fields:
            if len(fields[name]) == 0:
                st["fields"].pop(name, None)
            else:
                st["fields"][name] = fields[name]
    if "transfer_rate" in fields:
        r = fields["transfer_rate"]
        if r == 0 or r == 1000000000:
            st["fields"].pop("transfer_rate", None)
        else:
            st["fields"]["transfer_rate"] = r
    if "tick_size" in fields:
        v = fields["tick_size"]
        if v == 0 or v == 16:
            st["fields"].pop("tick_size", None)
        else:
            st["fields"]["tick_size"] = v
    if rules["nft_v1"]:
        if s == ASF["authorized_nft_minter"]:
            st["fields"]["nft_minter"] = fields.get("nft_minter")
        if c == ASF["authorized_nft_minter"] and \
                "nft_minter" in st["fields"]:
            del st["fields"]["nft_minter"]
    if rules["disallow_incoming"]:
        for name in ("disallow_incoming_nft_offer",
                     "disallow_incoming_check",
                     "disallow_incoming_paychan",
                     "disallow_incoming_trustline"):
            if s == ASF[name]:
                out |= LSF[name]
            elif c == ASF[name]:
                out &= ~LSF[name]
    if rules["token_escrow"]:
        if s == ASF["allow_trustline_locking"]:
            out |= LSF["allow_trustline_locking"]
        elif c == ASF["allow_trustline_locking"]:
            out &= ~LSF["allow_trustline_locking"]
    if rules["clawback"] and s == ASF["allow_trustline_clawback"]:
        out |= LSF["allow_trustline_clawback"]
    # no clear branch for clawback exists in the source
    st["flags"] = out
    return "tesSUCCESS", st


def _discard(st, flags_in):
    # Early tec returns happen before any sle field mutation and
    # before sfFlags is written (:669-672), so the modelled
    # stored state is unchanged.
    st = copy.deepcopy(st)
    st["flags"] = flags_in
    return st


def remove_regular_key(st):
    # SetRegularKey.cpp:78-86
    if st["flags"] & LSF["disable_master"] and not st["signer_list"]:
        return "tecNO_ALTERNATIVE_KEY"
    return "tesSUCCESS"


def delete_destination(dst_flags, has_tag, rules=ALL_RULES,
                       preauthed=False):
    # DeleteAccount.cpp:241-260 destination checks only
    if dst_flags & LSF["require_dest"] and not has_tag:
        return "tecDST_TAG_NEEDED"
    if rules["deposit_auth"] and dst_flags & LSF["deposit_auth"] \
            and not preauthed:
        return "tecNO_PERMISSION"
    return "tesSUCCESS"


CASES = []


def case(name, expected, actual):
    CASES.append({"case": name, "expected": expected,
                  "actual": actual, "pass": expected == actual})


def main():
    case("constants_and_types",
         [3, 0x0061, 1, 17, 0x80000000, 256, 1000000000],
         [CONSTANTS["tx_type"], CONSTANTS["entry_type"],
          ASF["require_dest"], ASF["allow_trustline_locking"],
          LSF["allow_trustline_clawback"], CONSTANTS["max_domain"],
          CONSTANTS["quality_one"]])
    case("flags_mask",
         [0, 0, 0x00400000, 0],
         [TF["require_auth"] & TF_ACCOUNTSET_MASK,
          TF_UNIVERSAL & TF_ACCOUNTSET_MASK,
          0x00400000 & TF_ACCOUNTSET_MASK,
          0x00080000 & TF_ACCOUNTSET_MASK])
    case("consequences_blocker_matrix",
         ["blocker", "blocker", "blocker", "blocker", "normal",
          "normal", "normal"],
         [consequences(tx(flags=TF["require_auth"])),
          consequences(tx(flags=TF["optional_auth"])),
          consequences(tx(set_flag=ASF["disable_master"])),
          consequences(tx(clear_flag=ASF["account_txn_id"])),
          consequences(tx(flags=TF["require_dest"])),
          consequences(tx(set_flag=ASF["deposit_auth"])),
          consequences(tx())])
    case("preflight_same_set_clear",
         ["temINVALID_FLAG", "tesSUCCESS", "temINVALID_FLAG"],
         [preflight(tx(set_flag=8, clear_flag=8)),
          preflight(tx(set_flag=0, clear_flag=0)),
          preflight(tx(set_flag=999, clear_flag=999))])
    case("preflight_requireauth_conflicts",
         ["temINVALID_FLAG"] * 4 + ["tesSUCCESS"],
         [preflight(tx(flags=TF["require_auth"] | TF["optional_auth"])),
          preflight(tx(flags=TF["require_auth"],
                       clear_flag=ASF["require_auth"])),
          preflight(tx(flags=TF["optional_auth"],
                       set_flag=ASF["require_auth"])),
          preflight(tx(set_flag=ASF["require_auth"],
                       clear_flag=ASF["require_auth"])),
          preflight(tx(flags=TF["require_auth"],
                       set_flag=ASF["require_auth"]))])
    case("preflight_dest_conflicts",
         ["temINVALID_FLAG", "temINVALID_FLAG", "tesSUCCESS"],
         [preflight(tx(flags=TF["require_dest"] | TF["optional_dest"])),
          preflight(tx(flags=TF["optional_dest"],
                       set_flag=ASF["require_dest"])),
          preflight(tx(flags=TF["require_dest"],
                       set_flag=ASF["require_dest"]))])
    case("preflight_disallowxrp_conflicts",
         ["temINVALID_FLAG", "temINVALID_FLAG", "tesSUCCESS"],
         [preflight(tx(flags=TF["disallow_xrp"] | TF["allow_xrp"])),
          preflight(tx(flags=TF["allow_xrp"],
                       set_flag=ASF["disallow_xrp"])),
          preflight(tx(flags=TF["disallow_xrp"],
                       set_flag=ASF["disallow_xrp"]))])
    case("preflight_conflict_order",
         ["temINVALID_FLAG", "temINVALID_FLAG"],
         [preflight(tx(set_flag=8, clear_flag=8,
                       fields={"transfer_rate": 1})),
          preflight(tx(flags=TF["require_auth"] | TF["optional_auth"] |
                       TF["require_dest"] | TF["optional_dest"]))])
    case("transfer_rate_bounds",
         ["tesSUCCESS", "temBAD_TRANSFER_RATE", "tesSUCCESS",
          "tesSUCCESS", "tesSUCCESS", "temBAD_TRANSFER_RATE"],
         [preflight(tx(fields={"transfer_rate": v}))
          for v in (0, 999999999, 1000000000, 1000000001,
                    2000000000, 2000000001)])
    case("tick_size_bounds",
         ["tesSUCCESS", "temBAD_TICK_SIZE", "temBAD_TICK_SIZE",
          "tesSUCCESS", "tesSUCCESS", "tesSUCCESS",
          "temBAD_TICK_SIZE"],
         [preflight(tx(fields={"tick_size": v}))
          for v in (0, 1, 2, 3, 15, 16, 17)])
    case("message_key_validation",
         ["tesSUCCESS", "tesSUCCESS", "tesSUCCESS",
          "telBAD_PUBLIC_KEY", "telBAD_PUBLIC_KEY"],
         [preflight(tx(fields={"message_key": b""})),
          preflight(tx(fields={"message_key": bytes([0xED]) + b"\x00" * 32})),
          preflight(tx(fields={"message_key": bytes([0x02]) + b"\xff" * 32})),
          preflight(tx(fields={"message_key": bytes([0x04]) + b"\x00" * 32})),
          preflight(tx(fields={"message_key": bytes([0xED]) + b"\x00" * 31}))])
    case("domain_bounds",
         ["tesSUCCESS", "tesSUCCESS", "telBAD_DOMAIN"],
         [preflight(tx(fields={"domain": b""})),
          preflight(tx(fields={"domain": b"a" * 256})),
          preflight(tx(fields={"domain": b"a" * 257}))])
    case("nft_minter_preflight_gate",
         ["temMALFORMED", "temMALFORMED", "tesSUCCESS",
          "tesSUCCESS", "tesSUCCESS"],
         [preflight(tx(set_flag=10)),
          preflight(tx(clear_flag=10, fields={"nft_minter": "x"})),
          preflight(tx(set_flag=10, fields={"nft_minter": "x"})),
          preflight(tx(set_flag=10), NO_RULES),
          preflight(tx(clear_flag=10, fields={"nft_minter": "x"}),
                    NO_RULES)])
    case("preflight_field_order",
         ["temBAD_TRANSFER_RATE", "temBAD_TICK_SIZE",
          "telBAD_PUBLIC_KEY", "telBAD_DOMAIN"],
         [preflight(tx(fields={"transfer_rate": 1, "tick_size": 1})),
          preflight(tx(fields={"tick_size": 1,
                               "message_key": b"\x04"})),
          preflight(tx(fields={"message_key": b"\x04",
                               "domain": b"a" * 300})),
          preflight(tx(set_flag=10, fields={"domain": b"a" * 300}))])
    r, st = do_apply(state(), tx(set_flag=999))
    r2, st2 = do_apply(state(flags=LSF["default_ripple"]),
                       tx(clear_flag=11))
    case("unknown_asf_noop",
         ["tesSUCCESS", 0, "tesSUCCESS", LSF["default_ripple"]],
         [r, st["flags"], r2, st2["flags"]])
    _, st = do_apply(state(), tx(flags=TF["require_dest"] |
                                 TF["require_auth"] |
                                 TF["disallow_xrp"]))
    _, st2 = do_apply(st, tx(flags=TF["optional_dest"] |
                             TF["optional_auth"] | TF["allow_xrp"]))
    case("legacy_flags_apply",
         [LSF["require_dest"] | LSF["require_auth"] |
          LSF["disallow_xrp"], 0],
         [st["flags"], st2["flags"]])
    _, st = do_apply(state(flags=LSF["require_auth"]),
                     tx(set_flag=ASF["require_auth"]))
    _, st2 = do_apply(state(), tx(clear_flag=ASF["require_auth"]))
    case("asf_legacy_apply_idempotent",
         [LSF["require_auth"], 0], [st["flags"], st2["flags"]])
    case("disable_master_guards",
         ["tecNEED_MASTER_KEY", "tecNO_ALTERNATIVE_KEY",
          "tesSUCCESS", "tesSUCCESS", "tecNEED_MASTER_KEY"],
         [do_apply(state(regular_key=True),
                   tx(set_flag=4), sig="regular")[0],
          do_apply(state(), tx(set_flag=4), sig="master")[0],
          do_apply(state(regular_key=True),
                   tx(set_flag=4), sig="master")[0],
          do_apply(state(signer_list=True),
                   tx(set_flag=4), sig="master")[0],
          do_apply(state(signer_list=True),
                   tx(set_flag=4), sig="multisig")[0]])
    case("disable_master_already_and_clear",
         [["tesSUCCESS", LSF["disable_master"]],
          ["tesSUCCESS", 0], ["tesSUCCESS", 0]],
         [list(do_apply(state(flags=LSF["disable_master"],
                              regular_key=True),
                        tx(set_flag=4), sig="regular")[0:1]) +
          [do_apply(state(flags=LSF["disable_master"],
                          regular_key=True),
                    tx(set_flag=4), sig="regular")[1]["flags"]],
          [do_apply(state(flags=LSF["disable_master"],
                          regular_key=True),
                    tx(clear_flag=4), sig="regular")[0],
           do_apply(state(flags=LSF["disable_master"],
                          regular_key=True),
                    tx(clear_flag=4), sig="regular")[1]["flags"]],
          [do_apply(state(), tx(clear_flag=4))[0],
           do_apply(state(), tx(clear_flag=4))[1]["flags"]]])
    _, st = do_apply(state(), tx(set_flag=8))
    _, st2 = do_apply(st, tx(clear_flag=8))
    case("default_ripple_set_clear",
         [LSF["default_ripple"], 0], [st["flags"], st2["flags"]])
    case("nofreeze_master_rule",
         ["tecNEED_MASTER_KEY", "tesSUCCESS", "tesSUCCESS",
          "tecNEED_MASTER_KEY"],
         [do_apply(state(regular_key=True), tx(set_flag=6),
                   sig="regular")[0],
          do_apply(state(), tx(set_flag=6), sig="master")[0],
          do_apply(state(flags=LSF["disable_master"],
                         regular_key=True), tx(set_flag=6),
                   sig="regular")[0],
          do_apply(state(signer_list=True), tx(set_flag=6),
                   sig="multisig")[0]])
    _, st = do_apply(state(flags=LSF["global_freeze"] |
                           LSF["no_freeze"]), tx(clear_flag=7))
    _, st2 = do_apply(state(flags=LSF["global_freeze"]),
                      tx(set_flag=6, clear_flag=7))
    _, st3 = do_apply(state(flags=LSF["no_freeze"]),
                      tx(clear_flag=6))
    _, st4 = do_apply(state(flags=LSF["global_freeze"]),
                      tx(clear_flag=7))
    case("globalfreeze_and_nofreeze_clear_block",
         [LSF["global_freeze"] | LSF["no_freeze"], LSF["no_freeze"] |
          LSF["global_freeze"], LSF["no_freeze"], 0],
         [st["flags"], st2["flags"], st3["flags"], st4["flags"]])
    _, st = do_apply(state(), tx(set_flag=5))
    _, st2 = do_apply(st, tx(set_flag=5))
    _, st3 = do_apply(st2, tx(clear_flag=5))
    case("account_txn_id_field",
         [True, True, False],
         ["account_txn_id" in st["fields"],
          "account_txn_id" in st2["fields"],
          "account_txn_id" in st3["fields"]])
    _, st = do_apply(state(), tx(set_flag=9), NO_RULES)
    _, st2 = do_apply(state(), tx(set_flag=9), ALL_RULES)
    _, st3 = do_apply(st2, tx(clear_flag=9), ALL_RULES)
    case("deposit_auth_gate",
         [0, LSF["deposit_auth"], 0],
         [st["flags"], st2["flags"], st3["flags"]])
    _, st = do_apply(state(fields={"email_hash": 7,
                                   "wallet_locator": 9}),
                     tx(fields={"email_hash": 0,
                                "wallet_locator": 0}))
    _, st2 = do_apply(state(), tx(fields={"email_hash": 7,
                                          "wallet_locator": 9}))
    case("email_wallet_clearing",
         [{}, {"email_hash": 7, "wallet_locator": 9}],
         [st["fields"], st2["fields"]])
    mk = bytes([0xED]) + b"\x01" * 32
    _, st = do_apply(state(fields={"message_key": mk,
                                   "domain": b"x.io"}),
                     tx(fields={"message_key": b"", "domain": b""}))
    _, st2 = do_apply(state(), tx(fields={"message_key": mk,
                                          "domain": b"x.io"}))
    case("message_domain_clearing",
         [{}, True, "x.io"],
         [st["fields"], st2["fields"]["message_key"] == mk,
          st2["fields"]["domain"].decode()])
    outs = []
    for fields in ({"transfer_rate": 0}, {"transfer_rate": 1000000000},
                   {"transfer_rate": 2000000000}, {"tick_size": 0},
                   {"tick_size": 16}, {"tick_size": 3}):
        _, s_ = do_apply(state(fields={"transfer_rate": 1500000000,
                                       "tick_size": 5}),
                         tx(fields=fields))
        outs.append(s_["fields"])
    case("transfer_tick_clearing_semantics",
         [{"tick_size": 5}, {"tick_size": 5},
          {"transfer_rate": 2000000000, "tick_size": 5},
          {"transfer_rate": 1500000000},
          {"transfer_rate": 1500000000},
          {"transfer_rate": 1500000000, "tick_size": 3}],
         outs)
    _, st = do_apply(state(), tx(set_flag=10,
                                 fields={"nft_minter": "m"}), NO_RULES)
    _, st2 = do_apply(state(), tx(set_flag=10,
                                  fields={"nft_minter": "m"}))
    _, st3 = do_apply(st2, tx(clear_flag=10))
    case("nft_minter_apply_gate",
         [{}, {"nft_minter": "m"}, {}],
         [st["fields"], st2["fields"], st3["fields"]])
    outs = []
    for asf in (12, 13, 14, 15):
        _, s_ = do_apply(state(), tx(set_flag=asf), ALL_RULES)
        _, s2_ = do_apply(state(), tx(set_flag=asf), NO_RULES)
        outs.append([s_["flags"], s2_["flags"]])
    case("disallow_incoming_gate",
         [[LSF["disallow_incoming_nft_offer"], 0],
          [LSF["disallow_incoming_check"], 0],
          [LSF["disallow_incoming_paychan"], 0],
          [LSF["disallow_incoming_trustline"], 0]], outs)
    _, st = do_apply(state(), tx(set_flag=17), NO_RULES)
    _, st2 = do_apply(state(), tx(set_flag=17), ALL_RULES)
    _, st3 = do_apply(st2, tx(clear_flag=17), ALL_RULES)
    case("locking_tokenescrow_gate",
         [0, LSF["allow_trustline_locking"], 0],
         [st["flags"], st2["flags"], st3["flags"]])
    _, st = do_apply(state(), tx(set_flag=16), ALL_RULES)
    _, st2 = do_apply(st, tx(clear_flag=16), ALL_RULES)
    _, st3 = do_apply(state(), tx(set_flag=16), NO_RULES)
    case("clawback_set_only_irreversible",
         [LSF["allow_trustline_clawback"],
          LSF["allow_trustline_clawback"], 0],
         [st["flags"], st2["flags"], st3["flags"]])
    case("check_permission_delegate_flags",
         ["tesSUCCESS", "tecNO_DELEGATE_PERMISSION",
          "tecNO_DELEGATE_PERMISSION",
          "tecNO_DELEGATE_PERMISSION", "tesSUCCESS"],
         [check_permission(tx(set_flag=8)),
          check_permission(tx(set_flag=8), delegate=False),
          check_permission(tx(set_flag=8), delegate=True),
          check_permission(tx(flags=TF["require_dest"]),
                           delegate=True),
          check_permission(tx(flags=TF_UNIVERSAL), delegate=True)])
    case("check_permission_granular_fields",
         ["tecNO_DELEGATE_PERMISSION", "tesSUCCESS",
          "tecNO_DELEGATE_PERMISSION", "tesSUCCESS"],
         [check_permission(tx(fields={"domain": b"x"}), True),
          check_permission(tx(fields={"domain": b"x"}), True,
                           granular=("domain",)),
          check_permission(tx(fields={"email_hash": 1,
                                       "tick_size": 5}), True,
                           granular=("email",)),
          check_permission(tx(fields={"email_hash": 1,
                                       "tick_size": 5}), True,
                           granular=("email", "tick_size"))])
    case("check_permission_always_blocked_and_ignored",
         ["tecNO_DELEGATE_PERMISSION",
          "tecNO_DELEGATE_PERMISSION", "tesSUCCESS", "tesSUCCESS"],
         [check_permission(tx(fields={"wallet_locator": 1}), True,
                           granular=("domain",)),
          check_permission(tx(fields={"nft_minter": "m"}), True),
          check_permission(tx(fields={"wallet_size": 5}), True),
          check_permission(tx(fields={"exclusion_add": "a"}), True)])
    case("preclaim_no_account_and_requireauth_owners",
         ["terNO_ACCOUNT", "tecOWNERS", "terOWNERS", "tesSUCCESS",
          "tesSUCCESS"],
         [preclaim(state(exists=False), tx()),
          preclaim(state(owner_dir_empty=False),
                   tx(set_flag=ASF["require_auth"])),
          preclaim(state(owner_dir_empty=False),
                   tx(set_flag=ASF["require_auth"]), retry=True),
          preclaim(state(flags=LSF["require_auth"],
                         owner_dir_empty=False),
                   tx(set_flag=ASF["require_auth"])),
          preclaim(state(owner_dir_empty=False),
                   tx(clear_flag=ASF["require_auth"]))])
    case("preclaim_clawback_order",
         ["tecNO_PERMISSION", "tecOWNERS", "tecNO_PERMISSION",
          "tesSUCCESS", "tesSUCCESS"],
         [preclaim(state(flags=LSF["no_freeze"],
                         owner_dir_empty=False), tx(set_flag=16)),
          preclaim(state(owner_dir_empty=False), tx(set_flag=16)),
          preclaim(state(flags=LSF["allow_trustline_clawback"]),
                   tx(set_flag=6)),
          preclaim(state(flags=LSF["no_freeze"]), tx(set_flag=16),
                   NO_RULES),
          preclaim(state(flags=LSF["allow_trustline_clawback"]),
                   tx(clear_flag=16))])
    r, st = do_apply(state(fields={"domain": b"old"}),
                     tx(flags=TF["require_dest"], set_flag=4,
                        fields={"domain": b"new"}), sig="regular")
    r2, st2 = do_apply(state(), tx(set_flag=6, clear_flag=8),
                       sig="regular")
    case("doapply_branch_order_partial",
         [["tecNEED_MASTER_KEY", 0, "old"],
          ["tecNEED_MASTER_KEY", 0]],
         [[r, st["flags"], st["fields"]["domain"].decode()],
          [r2, st2["flags"]]])
    r, st = do_apply(state(regular_key=True),
                     tx(set_flag=9, fields={
                         "domain": b"x.io", "email_hash": 3,
                         "transfer_rate": 1500000000,
                         "tick_size": 5,
                         "message_key": bytes([0x02]) + b"\x00" * 32}))
    case("field_updates_combined_success",
         ["tesSUCCESS", LSF["deposit_auth"], "x.io", 1500000000, 5],
         [r, st["flags"], st["fields"]["domain"].decode(),
          st["fields"]["transfer_rate"], st["fields"]["tick_size"]])
    _, st = do_apply(state(), tx(fields={"wallet_size": 5,
                                         "exclusion_add": "a",
                                         "exclusion_remove": "b"}))
    case("ignored_template_fields", [{}, 0], [st["fields"], st["flags"]])
    case("regular_key_interaction",
         ["tecNO_ALTERNATIVE_KEY", "tesSUCCESS", "tesSUCCESS"],
         [remove_regular_key(state(flags=LSF["disable_master"])),
          remove_regular_key(state(flags=LSF["disable_master"],
                                   signer_list=True)),
          remove_regular_key(state())])
    case("account_delete_destination_and_signer",
         ["tecDST_TAG_NEEDED", "tesSUCCESS",
          "tecNO_PERMISSION", "tesSUCCESS", "tesSUCCESS"],
         [delete_destination(LSF["require_dest"], False),
          delete_destination(LSF["require_dest"], True),
          delete_destination(LSF["deposit_auth"], True),
          delete_destination(LSF["deposit_auth"], True,
                             rules=NO_RULES),
          delete_destination(LSF["deposit_auth"], True,
                             preauthed=True)])
    # lifecycle: configure, disable master, re-enable, clear
    st = state(regular_key=True)
    _, st = do_apply(st, tx(set_flag=ASF["require_dest"]))
    _, st = do_apply(st, tx(set_flag=ASF["deposit_auth"],
                            fields={"domain": b"x.io"}))
    r1, st = do_apply(st, tx(set_flag=ASF["disable_master"]),
                      sig="master")
    r2, st = do_apply(st, tx(clear_flag=ASF["disable_master"]),
                      sig="regular")
    _, st = do_apply(st, tx(clear_flag=ASF["require_dest"]))
    _, st = do_apply(st, tx(clear_flag=ASF["deposit_auth"],
                            fields={"domain": b""}))
    case("lifecycle_full",
         ["tesSUCCESS", "tesSUCCESS", 0, {}],
         [r1, r2, st["flags"], st["fields"]])
    case("exact_result_codes",
         [-398, -396, -299, -280, -276, -269, -192, -96, -93, 0,
          124, 130, 132, 139, 142, 143, 151, 198],
         [CODES[k] for k in
          ["telBAD_DOMAIN", "telBAD_PUBLIC_KEY", "temMALFORMED",
           "temBAD_TRANSFER_RATE", "temINVALID_FLAG",
           "temBAD_TICK_SIZE", "tefINTERNAL", "terNO_ACCOUNT",
           "terOWNERS", "tesSUCCESS", "tecNO_DST",
           "tecNO_ALTERNATIVE_KEY", "tecOWNERS", "tecNO_PERMISSION",
           "tecNEED_MASTER_KEY", "tecDST_TAG_NEEDED",
           "tecHAS_OBLIGATIONS", "tecNO_DELEGATE_PERMISSION"]])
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
