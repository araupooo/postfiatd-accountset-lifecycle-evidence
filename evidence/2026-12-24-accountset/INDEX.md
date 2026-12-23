# Claim index — AccountSet lifecycle

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, macros
`include/xrpl/protocol/detail/`, helpers as cited.

| Claim | Citation; harness case | Status |
|---|---|---|
| Tx type 3, 12 optional fields, notDelegatable, uint256{} feature, Custom consequences (A1) | transactions.macro:97-114; SetAccount.h:29-57; constants_and_types | documented-only |
| AccountRoot ltACCOUNT_ROOT 0x0061 required/optional/default (A1) | ledger_entries.macro:148-173; constants_and_types | documented-only |
| Field widths UINT8/UINT32/UINT128/UINT256/VL/ACCOUNT (A1) | sfields.macro:43,77,78,101,102,172,191,193,290,295,331,332,348 | documented-only |
| Legacy tf bits, universal pair, tfAccountSetMask static (A1) | TxFlags.h:60-74; SetAccount.cpp:62-66; flags_mask | verified |
| asf values 1-17, 11 reserved; lsf bits (A1,A3) | TxFlags.h:77-95; LedgerFormats.h:125-151; constants_and_types | verified |
| Feature defaults TokenEscrow/Clawback/DisallowIncoming/DepositAuth/NFTV1 (A1) | features.macro:47,86,92,124,141; constants_and_types | documented-only |
| Consequences blocker only auth/disable-master/account-txn-id (A1) | SetAccount.cpp:36-60; consequences_blocker_matrix | verified |
| Generic preflight order, no extra-features/sig-validated override (A1) | Transactor.h:410-435; SetAccount.h:29-55 | documented-only |
| Flag mask temINVALID_FLAG before specific preflight (A1) | Transactor.cpp:87-93; flags_mask | verified |
| Generic preclaim order seq/prior/sign/fee/permission/preclaim (A1) | applySteps.cpp:171-234 | documented-only |
| Same set+clear temINVALID_FLAG, 0/0 passes, unknown equal fails (A2) | SetAccount.cpp:79-83; preflight_same_set_clear | verified |
| RequireAuth tf/asf conflict matrix, same-side twice passes (A2) | SetAccount.cpp:88-97; preflight_requireauth_conflicts | verified |
| RequireDest tf/asf conflict matrix (A2) | SetAccount.cpp:102-111; preflight_dest_conflicts | verified |
| DisallowXRP tf/asf conflict matrix (A2) | SetAccount.cpp:116-125; preflight_disallowxrp_conflicts | verified |
| Preflight branch order conflicts before fields (A2) | SetAccount.cpp:68-189; preflight_conflict_order | verified |
| TransferRate 0 or [QUALITY_ONE, 2*QUALITY_ONE] (A2) | SetAccount.cpp:127-145; Quality.h:102; transfer_rate_bounds | verified |
| TickSize 0 or [3,16], 17 rejected (A2) | SetAccount.cpp:147-158; Quality.h:116-117; tick_size_bounds | verified |
| MessageKey 33-byte prefix shape only, telBAD_PUBLIC_KEY (A2) | SetAccount.cpp:160-167; PublicKey.cpp:223-236; message_key_validation | verified |
| Domain max 256, telBAD_DOMAIN, no syntax check (A2) | SetAccount.cpp:169-174; Protocol.h:235; domain_bounds | verified |
| NFTokenMinter pairing temMALFORMED only under NFTV1 (A2) | SetAccount.cpp:176-186; nft_minter_preflight_gate | verified |
| Preflight field order rate/tick/key/domain/minter (A2) | SetAccount.cpp:127-186; preflight_field_order | verified |
| Unknown asf 11/999 silently no-op success (A2,A3) | SetAccount.cpp:68-189,311-675; unknown_asf_noop | verified |
| Legacy three pairs set/clear in one tx (A3,A5) | SetAccount.cpp:356-396; legacy_flags_apply | verified |
| Legacy asf idempotent conditional on stored bit (A3) | SetAccount.cpp:356-396; asf_legacy_apply_idempotent | verified |
| DisableMaster master-sig then alternative guards (A5) | SetAccount.cpp:401-418; disable_master_guards | verified |
| DisableMaster already-set skips guards, clear unguarded (A5) | SetAccount.cpp:401-424; disable_master_already_and_clear | verified |
| DefaultRipple unconditional set/clear (A3) | SetAccount.cpp:429-438; default_ripple_set_clear | verified |
| NoFreeze master rule, disabled-master exception, no clear (A3,A5) | SetAccount.cpp:443-453; nofreeze_master_rule | verified |
| GlobalFreeze clear blocked by NoFreeze incl same tx (A5) | SetAccount.cpp:455-470; globalfreeze_and_nofreeze_clear_block | verified |
| AccountTxnID field presence, no lsf bit (A3) | SetAccount.cpp:475-485; account_txn_id_field | verified |
| DepositAuth gated silent no-op when off (A3) | SetAccount.cpp:490-502; deposit_auth_gate | verified |
| EmailHash/WalletLocator zero clears (A6) | SetAccount.cpp:507-540; email_wallet_clearing | verified |
| MessageKey/Domain empty clears (A6) | SetAccount.cpp:545-578; message_domain_clearing | verified |
| TransferRate 0/QUALITY_ONE clears; TickSize 0/16 clears (A6) | SetAccount.cpp:583-615; transfer_tick_clearing_semantics | verified |
| NFTokenMinter write/remove gated (A6) | SetAccount.cpp:617-626; nft_minter_apply_gate | verified |
| DisallowIncoming four flags gated (A3) | SetAccount.cpp:628-650; disallow_incoming_gate | verified |
| AllowTrustLineLocking TokenEscrow-gated (A3) | SetAccount.cpp:652-659; locking_tokenescrow_gate | verified |
| Clawback set-only, clear no-op, gated (A3) | SetAccount.cpp:661-667; clawback_set_only_irreversible | verified |
| Delegate any flag change refused, universal bits pass (A4) | SetAccount.cpp:191-217; check_permission_delegate_flags | verified |
| Delegate granular field permissions in order (A4) | SetAccount.cpp:219-241; check_permission_granular_fields | verified |
| Delegate wallet-locator/minter always refused; wallet-size/exclusion unchecked (A4) | SetAccount.cpp:223-225; check_permission_always_blocked_and_ignored | verified |
| Preclaim terNO_ACCOUNT, RequireAuth owners ter/tec (A4) | SetAccount.cpp:246-275; preclaim_no_account_and_requireauth_owners | verified |
| Preclaim clawback/NoFreeze mutual exclusion order (A4) | SetAccount.cpp:280-306; preclaim_clawback_order | verified |
| Early tec discards accumulated flags and field updates (A5) | SetAccount.cpp:311-453,669-674; doapply_branch_order_partial | verified |
| Combined field updates success (A6) | SetAccount.cpp:490-615; field_updates_combined_success | verified |
| WalletSize/Exclusion template fields never read (A6) | transactions.macro:103,111-112; SetAccount.cpp (no match); ignored_template_fields | verified |
| Regular-key removal alternative guard (A7) | SetRegularKey.cpp:51-62,78-86; regular_key_interaction | verified |
| Delete destination dest-tag/deposit-auth, signer non-obligation (A7) | DeleteAccount.cpp:201-226,241-260,330-362; account_delete_destination_and_signer | verified |
| Lifecycle configure/disable/re-enable/clear (A3-A6) | SetAccount.cpp:311-675; lifecycle_full | verified |
| Exact TER values (A8) | TER.h:53,55,87,107,111,118,173,217,220,244,290,296,298,305,308,309,317,364; exact_result_codes | documented-only |
| Constants digest full SHA-256 | harness/model.py; constants_canonical_sha256_full | verified |
