# Postfiatd AccountSet lifecycle: source-traced evidence

Pinned upstream: postfiatorg/postfiatd
`0085a1ff885d6a446369cf73a4430f75af22be55`. All file:line
citations below were verified by grep/direct reads on a local
checkout of that commit. Labels: [FAKTA] verified in source,
[ESTIMASI] modelled/reported number, [ANALISIS] interpretation.
Harness: `harness/model.py`, 44 cases, synthetic stdlib model;
it does not execute postfiatd code or observe any ledger.
Transactor paths below are `src/xrpld/app/tx/detail/` and macro
paths `include/xrpl/protocol/detail/` unless given in full.
SetAccount.cpp is 677 lines; SetAccount.h declares the class at
SetAccount.h:29-55, ConsequencesFactory Custom at :32, aliased
AccountSet at :57.

## A1. Type, entry, fields, gates, generic order

[FAKTA] ttACCOUNT_SET is type 3 (transactions.macro:97-114):
Delegation::notDelegatable, noPriv, and the feature field is
`uint256{}`, unlike feature-gated types that name an amendment
there [ANALISIS: no tx-type feature gate; every gate below is
inside the transactor branches]. All twelve template fields are
soeOPTIONAL: sfEmailHash, sfWalletLocator, sfWalletSize,
sfMessageKey, sfDomain, sfTransferRate, sfSetFlag, sfClearFlag,
sfTickSize, sfNFTokenMinter, sfExclusionAdd, sfExclusionRemove
(transactions.macro:101-112). An AccountSet with no optional
field at all is therefore template-valid [ANALISIS: it applies
as a no-op success, A5].
[FAKTA] ltACCOUNT_ROOT is 0x0061 (ledger_entries.macro:
148-173): sfAccount, sfSequence, sfBalance, sfOwnerCount,
sfPreviousTxnID, sfPreviousTxnLgrSeq soeREQUIRED; sfAccountTxnID,
sfRegularKey, sfEmailHash, sfWalletLocator, sfWalletSize,
sfMessageKey, sfTransferRate, sfDomain, sfTickSize,
sfTicketCount, sfNFTokenMinter, sfFirstNFTokenSequence,
sfExclusionList, sfAMMID, sfVaultID, sfLoanBrokerID soeOPTIONAL;
sfMintedNFTokens and sfBurnedNFTokens soeDEFAULT. Every field
AccountSet writes (A6) is an optional AccountRoot field, so
clearing is represented by field absence, not a zero value
[ANALISIS].
[FAKTA] Field widths (sfields.macro): sfTickSize UINT8 :43,
sfTransferRate UINT32 :77, sfWalletSize UINT32 :78, sfSetFlag
UINT32 :101, sfClearFlag UINT32 :102, sfEmailHash UINT128 :172,
sfWalletLocator UINT256 :191, sfAccountTxnID UINT256 :193,
sfMessageKey VL :290, sfDomain VL :295, sfRegularKey ACCOUNT
:331, sfNFTokenMinter ACCOUNT :332, sfExclusionAdd ACCOUNT
:348. SetFlag/ClearFlag are therefore full uint32 values, not
an enum checked by the template [ANALISIS: range behaviour is
entirely the transactor's, A3/A5].
[FAKTA] Legacy transaction flags (include/xrpl/protocol/
TxFlags.h:60-74): tfFullyCanonicalSig 0x80000000,
tfInnerBatchTxn 0x40000000, tfUniversal is their union,
tfUniversalMask its complement; tfRequireDestTag 0x00010000,
tfOptionalDestTag 0x00020000, tfRequireAuth 0x00040000,
tfOptionalAuth 0x00080000, tfDisallowXRP 0x00100000,
tfAllowXRP 0x00200000; tfAccountSetMask (:72-74) excludes the
universal pair and the six legacy flags. SetAccount::
getFlagsMask returns tfAccountSetMask unconditionally
(SetAccount.cpp:62-66), with no feature-dependent variant
[ANALISIS: unlike transactors whose mask depends on a fix
amendment, the allowed flag set here is static].
[FAKTA] SetFlag/ClearFlag values (TxFlags.h:77-95):
asfRequireDest 1, asfRequireAuth 2, asfDisallowXRP 3,
asfDisableMaster 4, asfAccountTxnID 5, asfNoFreeze 6,
asfGlobalFreeze 7, asfDefaultRipple 8, asfDepositAuth 9,
asfAuthorizedNFTokenMinter 10, asfDisallowIncomingNFTokenOffer
12, asfDisallowIncomingCheck 13, asfDisallowIncomingPayChan 14,
asfDisallowIncomingTrustline 15, asfAllowTrustLineClawback 16,
asfAllowTrustLineLocking 17. Value 11, asfTshCollect, exists
only inside a comment marked reserved for the Hooks amendment
(:87-89). Ledger bits (include/xrpl/protocol/LedgerFormats.h:
125-151): lsfPasswordSpent 0x00010000, lsfRequireDestTag
0x00020000, lsfRequireAuth 0x00040000, lsfDisallowXRP
0x00080000, lsfDisableMaster 0x00100000, lsfNoFreeze
0x00200000, lsfGlobalFreeze 0x00400000, lsfDefaultRipple
0x00800000, lsfDepositAuth 0x01000000,
lsfDisallowIncomingNFTokenOffer 0x04000000,
lsfDisallowIncomingCheck 0x08000000,
lsfDisallowIncomingPayChan 0x10000000,
lsfDisallowIncomingTrustline 0x20000000,
lsfAllowTrustLineLocking 0x40000000, lsfAllowTrustLineClawback
0x80000000; lsfTshCollect 0x02000000 is likewise commented out.
[ANALISIS] The legacy tf bits and the lsf bits are offset by
one position for the three legacy pairs (tfRequireDestTag
0x00010000 vs lsfRequireDestTag 0x00020000), so the two flag
spaces must not be conflated; harness case constants_and_types
pins both.
[FAKTA] Features read by this transactor (features.macro):
TokenEscrow :47 Supported::yes VoteBehavior::DefaultNo;
Clawback :86, DisallowIncoming :92, DepositAuth :124, all
Supported::yes VoteBehavior::DefaultYes; NonFungibleTokensV1
:141 Supported::yes VoteBehavior::Obsolete. [ANALISIS]
Supported/vote values are source defaults only; activation on
any live network is not claimed here, and every gated branch
below is reported for both states. TokenEscrow's DefaultNo and
NonFungibleTokensV1's Obsolete vote are the two defaults that
differ from the rest.
[FAKTA] Consequences: makeTxConsequences (SetAccount.cpp:
36-60) returns blocker only when tfRequireAuth or
tfOptionalAuth is set, or SetFlag/ClearFlag is asfRequireAuth,
asfDisableMaster, or asfAccountTxnID; every other AccountSet,
including require-destination-tag, deposit-auth, freeze, and
clawback changes, is normal. The set/clear test reads the
optional fields with `tx[~sfSetFlag]`, so an absent field and a
present zero are both non-blocker here [ANALISIS].
[FAKTA] Generic order: invokePreflight (Transactor.h:410-435)
runs the tx-type feature check and checkExtraFeatures
(temDISABLED), then preflight1 with T::getFlagsMask, then the
specific preflight, then preflight2, then
preflightSigValidated. SetAccount overrides neither
checkExtraFeatures nor preflightSigValidated (SetAccount.h:
29-55 lists only makeTxConsequences, getFlagsMask, preflight,
checkPermission, preclaim, doApply), so the base defaults
apply. The flag-mask rejection itself is temINVALID_FLAG in
preflight0 (Transactor.cpp:87-93) when `tx.getFlags() &
flagMask` is nonzero: any bit outside the universal pair plus
the six legacy flags is rejected before the specific preflight
runs [ANALISIS: harness case flags_mask]. invoke_preclaim
(applySteps.cpp:171-234) runs checkSeqProxy,
checkPriorTxAndLastLedger, checkSign, then checkFee,
checkPermission, and only then the specific preclaim.
[ANALISIS] AccountSet's own checks therefore split across three
stages with different result classes: malformed/local in
preflight (A2), delegate permission as a tec in
checkPermission (A4), owner-directory state as ter/tec in
preclaim (A4), and key guards as tec in doApply (A5).

## A2. Preflight: conflicts, bounds, branch order

[FAKTA] SetAccount::preflight (SetAccount.cpp:68-189) reads
uTxFlags, uSetFlag, uClearFlag via getFieldU32, so absent
SetFlag/ClearFlag read as 0. Branch order is fixed:
(1) same-flag, (2) RequireAuth conflict, (3) RequireDest
conflict, (4) DisallowXRP conflict, (5) TransferRate,
(6) TickSize, (7) MessageKey, (8) Domain, (9) NFTokenMinter
pairing. The first failing branch decides the result; harness
cases preflight_conflict_order and preflight_field_order pin
the order at the seams.
[FAKTA] Same-flag: `(uSetFlag != 0) && (uSetFlag == uClearFlag)`
returns temINVALID_FLAG (:79-83). SetFlag 0 with ClearFlag 0
passes, and an unknown value such as 999 set and cleared
together also returns temINVALID_FLAG, because the test is
pure equality [ANALISIS: harness preflight_same_set_clear].
[FAKTA] The three legacy pairs each merge the tf bit and the
asf value into one set-side and one clear-side boolean
(:88-125): RequireAuth tfRequireAuth/asfRequireAuth vs
tfOptionalAuth/clear asfRequireAuth; RequireDest
tfRequireDestTag/asfRequireDest vs tfOptionalDestTag/clear;
DisallowXRP tfDisallowXRP/asfDisallowXRP vs tfAllowXRP/clear.
Both sides true returns temINVALID_FLAG. Setting the same side
twice (tfRequireAuth plus SetFlag asfRequireAuth) is not a
conflict and passes [ANALISIS: harness
preflight_requireauth_conflicts, preflight_dest_conflicts,
preflight_disallowxrp_conflicts]. No other asf value has a
legacy tf counterpart, so no other pair can conflict this way;
in particular SetFlag asfDisableMaster with ClearFlag
asfDefaultRipple, or any set/clear combination of distinct
non-legacy values, passes preflight.
[FAKTA] TransferRate (:127-145): only checked when the field
is present. A nonzero rate below QUALITY_ONE (1000000000,
include/xrpl/protocol/Quality.h:102) returns
temBAD_TRANSFER_RATE, and a rate above 2*QUALITY_ONE returns
the same. Valid present values are therefore 0, and
[1000000000, 2000000000] inclusive at both ends [ANALISIS:
harness transfer_rate_bounds; the clearing meaning of 0 and
QUALITY_ONE is doApply behaviour, A6].
[FAKTA] TickSize (:147-158): only checked when present; a
nonzero value below Quality::minTickSize 3 or above
Quality::maxTickSize 16 (Quality.h:116-117) returns
temBAD_TICK_SIZE. Valid present values are 0 and [3, 16]
[ANALISIS: harness tick_size_bounds; 16 passes preflight and
clears in doApply, A6].
[FAKTA] MessageKey (:160-167): a present, nonempty value must
satisfy publicKeyType, else telBAD_PUBLIC_KEY. publicKeyType
(src/libxrpl/protocol/PublicKey.cpp:223-236) accepts exactly
33 bytes whose first byte is 0xED (ed25519) or 0x02/0x03
(secp256k1) and nothing else; it performs no curve-point
validation [ANALISIS: a 33-byte 0x02-prefixed value of all
0xFF passes preflight; harness message_key_validation. The
result is a tel (local) code, not tem, so this rejection is
local-processing only by class, A8].
[FAKTA] Domain (:169-174): a present value longer than
maxDomainLength 256 (include/xrpl/protocol/Protocol.h:235)
returns telBAD_DOMAIN; exactly 256 passes and empty passes.
No character-set or syntax validation exists in this branch
[ANALISIS: harness domain_bounds].
[FAKTA] NFTokenMinter pairing (:176-186) runs only when
featureNonFungibleTokensV1 is enabled: SetFlag
asfAuthorizedNFTokenMinter without sfNFTokenMinter present
returns temMALFORMED, and ClearFlag asfAuthorizedNFTokenMinter
with sfNFTokenMinter present returns temMALFORMED. With the
feature disabled both shapes pass preflight and are ignored in
doApply (A6) [ANALISIS: harness nft_minter_preflight_gate;
this is the only feature-gated preflight branch].
[FAKTA] Preflight performs no range check on SetFlag/ClearFlag
values themselves, no check on sfWalletSize, sfEmailHash,
sfWalletLocator, sfExclusionAdd, or sfExclusionRemove, and no
check that any requested change differs from stored state.
Unknown asf values (11, 18 and above, up to 4294967295) pass
preflight [ANALISIS: harness unknown_asf_noop, A5].

## A3. Flag pairs and what each value does

[FAKTA] The full set/clear matrix, from doApply
(SetAccount.cpp:311-675) read with preclaim (:246-309):
asfRequireDest, asfRequireAuth, asfDisallowXRP set and clear
their lsf bits, also driven by the legacy tf pairs (:356-396),
each conditional on the stored bit, so re-setting a set bit or
clearing a clear bit is a no-op success. asfDisableMaster sets
lsfDisableMaster under two guards and clears it unconditionally
when stored (:401-424, A5). asfAccountTxnID makes sfAccountTxnID
present or absent; there is no lsf bit for it (:475-485).
asfNoFreeze sets lsfNoFreeze under a master-key guard and has
no clear branch anywhere in the file (:443-453). asfGlobalFreeze
sets lsfGlobalFreeze for any authorized signer, and clears it
only when lsfNoFreeze is absent from the outgoing flags
(:455-470). asfDefaultRipple sets/clears unconditionally
(:429-438). asfDepositAuth sets/clears only under
featureDepositAuth (:490-502). asfAuthorizedNFTokenMinter
writes/removes sfNFTokenMinter only under
featureNonFungibleTokensV1 (:617-626). The four
asfDisallowIncoming* values set/clear their bits only under
featureDisallowIncoming (:628-650). asfAllowTrustLineLocking
sets/clears only under featureTokenEscrow (:652-659).
asfAllowTrustLineClawback sets lsfAllowTrustLineClawback only
under featureClawback and has no clear branch (:661-667).
[ANALISIS] Two flags are therefore one-way through AccountSet:
lsfNoFreeze and lsfAllowTrustLineClawback can be set but never
cleared by this transaction type; harness cases
globalfreeze_and_nofreeze_clear_block and
clawback_set_only_irreversible pin the clear-side no-ops.
[FAKTA] Feature-off behaviour is silent, not an error: with
featureDepositAuth, featureDisallowIncoming,
featureTokenEscrow, featureClawback, or
featureNonFungibleTokensV1 disabled, the corresponding
SetFlag/ClearFlag is simply not acted on and the transaction
still returns tesSUCCESS; no branch returns temDISABLED for a
gated flag [ANALISIS: harness deposit_auth_gate,
disallow_incoming_gate, locking_tokenescrow_gate,
clawback_set_only_irreversible, nft_minter_apply_gate. A
submitter cannot distinguish "applied" from "ignored because
the amendment is off" from the result code alone].
[FAKTA] Only one SetFlag and one ClearFlag exist per
transaction (single UINT32 fields, sfields.macro:101-102), so
at most two asf changes, plus the three legacy tf pairs, plus
field updates, can ride one AccountSet. The legacy pairs are
the only way to change three account flags in one transaction
[ANALISIS: harness legacy_flags_apply sets all three at once;
lifecycle_full shows a multi-transaction sequence].

## A4. checkPermission and preclaim

[FAKTA] checkPermission (SetAccount.cpp:191-244) overrides the
base delegate handling even though the type is notDelegatable:
with no sfDelegate it returns tesSUCCESS immediately; with a
delegate whose delegate entry does not exist it returns
tecNO_DELEGATE_PERMISSION (:196-204). Granular permissions for
ttACCOUNT_SET are loaded from the delegate entry (:206-207).
Any flag change by a delegate is refused: uSetFlag != 0,
uClearFlag != 0, or `uTxFlags & tfUniversalMask` nonzero
returns tecNO_DELEGATE_PERMISSION (:209-217). Because
tfUniversalMask is the complement of the universal pair, the
six legacy tf flags all trip this test, while
tfFullyCanonicalSig/tfInnerBatchTxn alone do not [ANALISIS:
harness check_permission_delegate_flags].
[FAKTA] Field-level delegate rules, in branch order
(:219-241): sfEmailHash needs AccountEmailHashSet;
sfWalletLocator or sfNFTokenMinter present is always refused,
with no granular permission that allows it; sfMessageKey needs
AccountMessageKeySet; sfDomain needs AccountDomainSet;
sfTransferRate needs AccountTransferRateSet; sfTickSize needs
AccountTickSizeSet. sfWalletSize, sfExclusionAdd, and
sfExclusionRemove are not tested at all, so a delegate may
include them and still pass checkPermission [ANALISIS: they
are also ignored in doApply, A6; harness
check_permission_granular_fields and
check_permission_always_blocked_and_ignored].
[FAKTA] preclaim (SetAccount.cpp:246-309): a missing account
entry returns terNO_ACCOUNT (:253-255). Setting RequireAuth
(by tf or asf) when lsfRequireAuth is not already stored
requires an empty owner directory; a nonempty directory returns
terOWNERS when the tapRETRY flag is set and tecOWNERS
otherwise (:262-275). Already-stored RequireAuth, clearing
RequireAuth, and every other flag skip this test [ANALISIS:
harness preclaim_no_account_and_requireauth_owners].
[FAKTA] Clawback preclaim, only under featureClawback
(:280-306): SetFlag asfAllowTrustLineClawback with lsfNoFreeze
stored returns tecNO_PERMISSION, tested before the
owner-directory test, which returns tecOWNERS (no terOWNERS
retry variant here) when the directory is nonempty. SetFlag
asfNoFreeze with lsfAllowTrustLineClawback stored returns
tecNO_PERMISSION. Clearing either flag is not tested, and with
the feature off neither test runs [ANALISIS: harness
preclaim_clawback_order. The mutual exclusion is thus enforced
at set time in both directions, but only while the amendment
is enabled; a stored lsfNoFreeze from before activation still
blocks a later clawback set].
[FAKTA] preclaim tests nothing else: no balance/reserve test,
no DisableMaster alternative-key test, no freeze test. Those
guards live in doApply and therefore surface as tec results
after fee/sequence handling in the generic order (A1)
[ANALISIS].

## A5. doApply flag logic and key guards

[FAKTA] doApply (SetAccount.cpp:311-675) peeks the account
entry and returns tefINTERNAL if it is absent (:314-316),
reads uFlagsIn, and accumulates uFlagsOut locally; sfFlags is
written only at the end and only if changed, then the entry is
updated unconditionally (:669-672) before tesSUCCESS (:674).
sigWithMaster (:340-351) is true only when the SigningPubKey
has a valid publicKeyType shape and calcAccountID of it equals
the account; a regular-key signature and a multi-signature
(empty SigningPubKey) both make it false [ANALISIS].
[FAKTA] Branch order in doApply: legacy RequireAuth,
RequireDestTag, DisallowXRP pairs (:356-396); DisableMaster
set/clear (:401-424); DefaultRipple (:429-438); NoFreeze set
(:443-453); GlobalFreeze set then conditional clear
(:456-470); AccountTxnID field (:475-485); DepositAuth
(:490-502); EmailHash, WalletLocator, MessageKey, Domain,
TransferRate, TickSize fields (:507-615); NFTokenMinter
(:617-626); DisallowIncoming four (:628-650);
AllowTrustLineLocking (:652-659); AllowTrustLineClawback set
(:661-667); flag write and update (:669-674).
[FAKTA] DisableMaster set, only when lsfDisableMaster is not
already stored: without sigWithMaster it returns
tecNEED_MASTER_KEY (:403-407), tested before the alternative
test; with neither sfRegularKey present nor a signer list
entry (keylet::signers peek, :409-414) it returns
tecNO_ALTERNATIVE_KEY. A regular key alone or a signer list
alone each satisfy the alternative test; a multi-signed
AccountSet can never set it because sigWithMaster is false
[ANALISIS: harness disable_master_guards]. When
lsfDisableMaster is already stored, SetFlag asfDisableMaster
skips both guards and succeeds as a no-op, including when
signed by the regular key. ClearFlag asfDisableMaster clears
the bit with no master-signature and no alternative test
(:420-424) [ANALISIS: harness disable_master_already_and_clear;
re-enabling the master key is authorized by whoever can sign
while it is disabled, i.e. the regular key or signer list,
under the generic checkSign rules, not by this transactor].
[FAKTA] NoFreeze set: `if (!sigWithMaster && !(uFlagsIn &
lsfDisableMaster))` returns tecNEED_MASTER_KEY (:445-449).
Unlike DisableMaster there is no already-stored exemption, so
re-setting lsfNoFreeze still needs the master key, unless the
master key is already disabled, in which case any authorized
signer (regular or multi-sign) may set it [ANALISIS: harness
nofreeze_master_rule; the exception exists so an account that
disabled its master key is not locked out of NoFreeze].
[FAKTA] GlobalFreeze: anyone authorized may set it (:455-460
comment and code). The clear branch requires
`uSetFlag != asfGlobalFreeze`, ClearFlag asfGlobalFreeze, and
lsfNoFreeze absent from uFlagsOut (:465-470); the first
condition is redundant given the preflight same-flag rejection
[ANALISIS]. Because the test reads uFlagsOut, setting
asfNoFreeze and clearing asfGlobalFreeze in one transaction
sets NoFreeze and leaves GlobalFreeze stored [ANALISIS:
harness globalfreeze_and_nofreeze_clear_block; this is the
anti-strategic-freeze rule stated in the comment at :462-464].
[FAKTA] AccountTxnID: SetFlag makes sfAccountTxnID present if
absent, ClearFlag makes it absent if present (:475-485); the
stored value is managed by the generic transactor machinery,
not written here [ANALISIS: harness account_txn_id_field].
[FAKTA] Early tec returns (tecNEED_MASTER_KEY,
tecNO_ALTERNATIVE_KEY) happen before any AccountRoot field
mutation and before the sfFlags write, so the legacy-pair and
DefaultRipple changes accumulated in uFlagsOut are discarded
with the return; no field update in the same transaction is
applied either, because field branches run later [ANALISIS:
harness doapply_branch_order_partial. Whether a tec outcome
commits fee/sequence effects is a framework property outside
this file]. After the two guard branches, no later branch in
doApply returns an error: every remaining path reaches
tesSUCCESS.

## A6. Field updates and clearing semantics

[FAKTA] Each field branch runs only when the field is present
in the transaction, in the order EmailHash (:507-521),
WalletLocator (:526-540), MessageKey (:545-559), Domain
(:564-578), TransferRate (:583-597), TickSize (:602-615).
Clearing is by sentinel value, and the sentinel differs per
field: sfEmailHash zero (UINT128) makes the field absent, any
nonzero hash is stored; sfWalletLocator zero (UINT256) clears,
nonzero stored; sfMessageKey empty blob clears, nonempty
stored as given; sfDomain empty blob clears, nonempty stored
as given; sfTransferRate 0 or QUALITY_ONE clears, any other
preflight-valid rate is stored, including 2000000000;
sfTickSize 0 or Quality::maxTickSize 16 clears, 3-15 stored.
[ANALISIS] Harness cases email_wallet_clearing,
message_domain_clearing, transfer_tick_clearing_semantics,
field_updates_combined_success. Note the asymmetry: the
maximum tick size is the clearing sentinel, so tick size 16
can never be stored explicitly; it is the implicit default
the absence represents. Likewise transfer rate QUALITY_ONE
(1.0) is absence, not a stored value.
[FAKTA] sfNFTokenMinter is written from the transaction field
on SetFlag asfAuthorizedNFTokenMinter and removed on ClearFlag
when present, both only under featureNonFungibleTokensV1
(:617-626); the preflight pairing (A2) guarantees the field is
present exactly on the set side while the feature is on.
[FAKTA] sfWalletSize, sfExclusionAdd, and sfExclusionRemove
are in the transaction template (transactions.macro:103,
111-112) but SetAccount.cpp never reads them: a grep of the
file for WalletSize/Exclusion returns no match at the pinned
commit [ANALISIS: harness ignored_template_fields; including
them changes nothing and returns tesSUCCESS. sfExclusionList
on the AccountRoot is likewise untouched by this transactor].
[FAKTA] No field branch validates against stored state: domain
and message key overwrite unconditionally, email hash and
wallet locator overwrite unconditionally, and there is no
reserve or owner-count change for any AccountSet field or flag
in this file [ANALISIS: AccountSet never creates or deletes a
ledger entry; it only mutates the AccountRoot in place].

## A7. Regular-key, signer-list, and account-delete interaction

[FAKTA] The alternative-key test for DisableMaster accepts
sfRegularKey presence or a signer list entry interchangeably
(SetAccount.cpp:409-414). The mirror guard is in
SetRegularKey::doApply (SetRegularKey.cpp:78-86): removing the
regular key while lsfDisableMaster is stored and no signer
list exists returns tecNO_ALTERNATIVE_KEY. SetRegularKey
preflight (:51-62) rejects a regular key equal to the account
itself as temBAD_REGKEY under fixMasterKeyAsRegularKey
[ANALISIS: harness regular_key_interaction. Together the two
guards keep at least one non-master signing route whenever the
master key is disabled, but neither guard re-checks the other
route's validity beyond presence].
[FAKTA] AccountSet itself never creates, modifies, or deletes
a signer list or regular key; it only reads their presence.
Clearing lsfDisableMaster does not remove either route
[ANALISIS].
[FAKTA] Account-delete interaction is destination-side and
obligation-side, not flag-side: DeleteAccount::preclaim
(DeleteAccount.cpp:241-260) returns tecDST_TAG_NEEDED when the
destination has lsfRequireDestTag and no DestinationTag is
given, and tecNO_PERMISSION when the destination has
lsfDepositAuth under featureDepositAuth without a deposit
preauthorization (credentials path aside). The deleter's own
AccountSet flags do not block deletion; what blocks it is the
owner-directory obligation scan (:330-362), where ltSIGNER_LIST
is a non-obligation deletable type (:201-226) and any
non-deletable entry returns tecHAS_OBLIGATIONS [ANALISIS:
harness account_delete_destination_and_signer. An account
that set RequireAuth with an empty directory (A4) can still
accumulate obligations afterwards; the empty-directory test is
a set-time test only].

## A8. Exact result codes

[FAKTA] Codes reachable from the cited branches, with values
from include/xrpl/protocol/TER.h: telBAD_DOMAIN -398 (:53),
telBAD_PUBLIC_KEY -396 (:55), temMALFORMED -299 (:87),
temBAD_TRANSFER_RATE -280 (:107), temINVALID_FLAG -276 (:111),
temBAD_TICK_SIZE -269 (:118), tefINTERNAL -192 (:173),
terNO_ACCOUNT -96 (:217), terOWNERS -93 (:220), tesSUCCESS 0
(:244), tecNO_DST 124 (:290), tecNO_ALTERNATIVE_KEY 130 (:296),
tecOWNERS 132 (:298), tecNO_PERMISSION 139 (:305),
tecNEED_MASTER_KEY 142 (:308), tecDST_TAG_NEEDED 143 (:309),
tecHAS_OBLIGATIONS 151 (:317), tecNO_DELEGATE_PERMISSION 198
(:364). [ESTIMASI] Harness constants digest
`752c968fac8495bb0d2aa9b432e63dbb7b6ce04d70898722d48c1dff30c75e44`
is the SHA-256 of the canonical JSON of the harness CONSTANTS
object; it is a model fingerprint, not a source value.
[ANALISIS] The two tel codes (domain, message key) are the
only local-class rejections in preflight; every other
preflight rejection is tem (malformed), every preclaim/
permission/guard rejection is ter or tec. A domain or message
key rejection therefore does not have the same forwarding
semantics as a flag conflict, by result class.

## Negative cases summary

[FAKTA] Set and clear the same flag, including an unknown
value, temINVALID_FLAG; legacy tf/asf contradictory pairs for
RequireAuth, RequireDest, DisallowXRP, temINVALID_FLAG;
transfer rate in (0, QUALITY_ONE) or above 2*QUALITY_ONE,
temBAD_TRANSFER_RATE; tick size 1, 2, or above 16,
temBAD_TICK_SIZE; nonempty message key that is not 33 bytes
with an 0xED/0x02/0x03 prefix, telBAD_PUBLIC_KEY; domain over
256 bytes, telBAD_DOMAIN; NFTokenMinter set without the field
or clear with it, temMALFORMED while the amendment is on;
delegate flag change, missing delegate entry, wallet-locator/
minter field, or missing granular permission,
tecNO_DELEGATE_PERMISSION; missing account, terNO_ACCOUNT;
RequireAuth set with nonempty owner directory, terOWNERS on
retry else tecOWNERS; clawback set over NoFreeze or NoFreeze
set over clawback, tecNO_PERMISSION; clawback set with
nonempty directory, tecOWNERS; disable master without the
master signature, tecNEED_MASTER_KEY, tested before the
alternative test; disable master with no regular key and no
signer list, tecNO_ALTERNATIVE_KEY; NoFreeze set by a
non-master signer while the master key is enabled,
tecNEED_MASTER_KEY; GlobalFreeze clear while NoFreeze is
stored or set in the same transaction, silently not cleared;
NoFreeze and clawback clears, silently ignored; unknown asf
values and feature-off gated flags, silently ignored with
tesSUCCESS; WalletSize/Exclusion fields, silently ignored;
remove regular key with master disabled and no signer list,
tecNO_ALTERNATIVE_KEY; delete to a RequireDestTag destination
without a tag, tecDST_TAG_NEEDED; delete to a DepositAuth
destination without preauthorization, tecNO_PERMISSION. Each
is a harness case or a documented-only row in INDEX.md.

## What this does not prove

[ANALISIS] This pack traces source at one pinned commit and
models branch order in Python. It does not execute postfiatd,
does not observe any ledger or live amendment activation
state, and does not prove fee, sequence, load, or consensus
behaviour beyond the cited generic order. Signature validity,
calcAccountID, keylet derivation, owner-directory mechanics,
and the generic checkSign routing for master/regular/multi-sign
are documented from their call sites, not re-derived; the
harness sig parameter is an abstract stand-in for
sigWithMaster. Whether a tec outcome commits fee/sequence
effects, and whether early-return discards are observable
outside the apply view, are framework properties this pack
does not establish. Amendment Supported/vote defaults are
source defaults, not activation claims; gated branches are
reported for both states. Delegate granular-permission loading
and the PermissionedDomains/credentials paths that share
DeleteAccount preclaim are cited only where they intersect
AccountSet flags. Invariant checks on the AccountRoot entry,
if any, were not traced and are not claimed either way.
