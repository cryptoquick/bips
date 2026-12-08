```
  BIP: ?
  Layer: Consensus (soft fork)
  Title: Reduced Data Permanent Soft Fork
  Authors: Hunter Beast <hunter@surmount.systems>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-3-Clause
  Requires: 110
```

## Abstract

This BIP permanently limits the size of data fields at the consensus level. It is a standing restriction, not a one-year temporary fork. The seven spend and output rules below are adapted from [BIP 110](bip-0110.mediawiki) (Reduced Data Temporary Softfork, Status: Closed), with tighter push limits, no OP_RETURN exception, no BIP16 redeemScript exception, Pay-to-Merkle-Root on the defined-versions list, and no expiry. An eighth rule, not grandfathered, caps a transaction at two inputs that spend using legacy sigops accounting.

BIP 360 defines Pay-to-Merkle-Root outputs as SegWit version 2. Assigned script-path execution at leaf 0xc0 is Tapscript (BIP 342), on P2TR and on P2MR. MerkleScript is leaf version 0xc2 on P2MR, with MASS CHECKSIG-family opcodes. The QuBit PQ flag enables that leaf version plus the initial MASS algorithms. Depth-zero P2MR trees stay anyone-can-spend as assigned in BIP 360. MerkleScript OP_CAT is a separate flag at leaf 0xc2.

Once editors assign a number, this document is intended as the successor of BIP 110's reduced-data rules. BIP 110's Proposed-Replacement header should then list that number. This draft does not invent a BIP number.

## Copyright

This BIP is licensed under the 3-clause BSD license.

## Motivation

Bitcoin's intended function is money. Embedding arbitrary data in transactions imposes a perpetual cost on node operators, who did not receive the fee, and it competes with payments for block space. BIP 110 stated that case as a one-year temporary soft fork and is now Closed after a chain split with stalled mining. A temporary expiry re-opens the same data vectors the day the rules stop. This proposal keeps the restriction in force for as long as the chain enforces it.

The rules here are stricter than BIP 110 where BIP 110 left holes that a permanent deployment cannot afford:

* OP_RETURN is data storage. An 83-byte exception would standardize that use case forever.
* A 256-byte push is large enough for compressed images and far larger than a 32-byte commitment. MASS public keys and signatures reconstruct by concatenating 32-byte pushes, so the consensus cap and the MerkleScript reconstruction rule are the same number.
* Exempting the BIP16 redeemScript push leaves a large contiguous payload in scriptSig. A permanent rule does not keep that exemption.

P2MR (SegWit version 2), Tapscript at leaf `0xc0`, and MerkleScript at leaf `0xc2` are defined spending paths. Without listing them, rule 3 would make those outputs unspendable after activation. QuBit is the name for P2MR SegWit v2 plus MASS spending rules plus [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc).

Legacy inputs still use pre-segwit sigops accounting. A single transaction that spends many such inputs can approach pathological validation cost even after BIP 54's per-transaction sigops cap. The anti-PBA rule limits that shape: at most two legacy-sigops inputs per transaction. Remaining spends are later transactions, mined in the same block or in later blocks.

## Specification

After activation, every block is checked with the seven rules in this section and with the anti-PBA rule. The seven rules are grandfathered for UTXOs created before activation. The anti-PBA rule is not.

### Seven consensus rules

1. New output scriptPubKeys exceeding 34 bytes are invalid, with no exception for OP_RETURN.
2. OP_PUSHDATA* payloads and script argument witness items exceeding 32 bytes are invalid, with no exception for the redeemScript push in BIP16 scriptSigs.
3. Spending undefined witness (or leaf) versions is invalid. Creating those outputs stays valid.
4. Witness stacks with a Taproot annex are invalid.
5. Taproot/P2MR control blocks larger than 257 bytes are invalid.
6. Tapscripts/MerkleScripts including OP_SUCCESS* opcodes anywhere (even unexecuted) are invalid. This closes the BIP 342 upgrade path while RDPS is active, including `0x7e` unless the MerkleScript OP_CAT flag is also active.
7. Tapscripts/MerkleScripts executing OP_IF or OP_NOTIF are invalid.

### UTXO grandfathering

Inputs spending UTXOs that were created before the activation height are exempt from the seven rules above. This grandfathering ensures that no existing coins can be frozen or rendered unspendable by this soft fork: any UTXO confirmed before activation can be spent under the pre-activation script and witness rules, subject only to the anti-PBA rule below. The seven rules apply to UTXOs created at or after the activation height.

Grandfathering does not expire. There is no EXPIRED state and no `active_duration`. This is a permanent deployment.

### Anti-PBA rule (not grandfathered)

A transaction may have at most two inputs that spend using legacy sigops accounting. Further such spends must be later transactions, mined in parallel or in series.

This rule is not grandfathered. It applies to every non-coinbase transaction in a block at or after the activation height, including transactions that spend UTXOs created before activation.

An input spends using legacy sigops accounting when the spent scriptPubKey is not a native witness program as defined in [BIP 141](bip-0141.mediawiki) (a version byte in `0..16` followed by a program of 2 to 40 bytes). Bare and P2SH spends, including P2SH-wrapped witness, use that legacy accounting. Native P2WPKH, P2WSH, P2TR, P2A, and P2MR spends do not. The coinbase transaction is not subject to this cap.

"Mined in parallel or in series" means the remaining legacy-sigops spends are in other transactions. Those other transactions may appear in the same block or in later blocks. The cap is per transaction, not per block.

### Script argument witness items

Script argument witness items are the witness stack elements that are placed on the script interpreter's stack as inputs before the script is executed: the witness equivalent of data pushes in scriptSigs.

The following witness stack elements are not script argument witness items, and are excluded from rule 2 (some are limited or invalidated by other rules):

* Witness scripts, Tapscripts, and MerkleScripts (leaf scripts). These are scripts, not data. Their interior OP_PUSHDATA* payloads are still subject to rule 2 during execution.
* Control blocks (limited by rule 5).
* Annexes (invalidated by rule 4).
* Taproot key-path signatures (limited to exactly 64 or 65 bytes by BIP 341; P2MR has no key-path spend).
* Witness stacks in spends of undefined witness versions (invalidated by rule 3).

All other witness stack elements are script argument witness items, and are limited to 32 bytes by rule 2.

The BIP16 redeemScript push in scriptSig is an OP_PUSHDATA* payload. It is not exempt. A redeemScript longer than 32 bytes cannot be pushed after activation except when spending a grandfathered UTXO.

### 32-byte pushes and MASS reconstruction

Rule 2's 32-byte cap is the same cap MerkleScript uses to reconstruct MASS public keys and signatures. MerkleScript concatenates consecutive stack pushes in stack order until the length defined for the selected MASS type is reached. The last push may be shorter than 32 bytes. That reconstruction is performed by the signature-checking opcode. It does not require `OP_CAT`.

When RDPS is active, each of those pushes is at most 32 bytes. A 7856-byte SLH-DSA-SHA2-128s signature is 246 pushes under this cap. Lengths are specified in MASS and in MerkleScript, citing [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc).

### OP_CAT results

Rule 2 applies to OP_PUSHDATA* payloads and script argument witness items. It does not apply to the value produced by `OP_CAT`. When the MerkleScript OP_CAT flag (Federalism/QuBit bit 7) is active, opcode `0x7e` at P2MR leaf `0xc2` is `OP_CAT` as in [BIP 347](bip-0347.mediawiki): concatenation fails if it would exceed 520 bytes. That 520-byte BIP 347 limit is the CAT-result limit while both flags are active.

When bit 7 is inactive and RDPS is active, `0x7e` remains BIP 342 `OP_SUCCESS126` and is therefore illegal even unexecuted (rule 6). When bit 7 and RDPS are both active, `0x7e` is `OP_CAT` and is not an `OP_SUCCESS`. Other `OP_SUCCESS*` opcodes remain illegal even unexecuted. MerkleScript OP_CAT does not redefine `0x7e` on P2TR. On P2TR, `0x7e` stays `OP_SUCCESS126` unless a separate Tapscript CAT deployment is active, and rule 6 still applies.

### Defined witness versions

For the purposes of rule 3, these are the witness versions and leaf versions that are defined as of this BIP:

* Witness v0 with a 20-byte program (P2WPKH) or a 32-byte program (P2WSH), as defined in [BIP 141](bip-0141.mediawiki). Other v0 program lengths are already invalid under BIP 141 itself.
* Witness v1 with a 32-byte program (Taproot/P2TR), as defined in [BIP 341](bip-0341.mediawiki). In a script path spend, the only defined leaf version is `0xc0` (Tapscript), as defined in [BIP 342](bip-0342.mediawiki).
* Witness v1 with the 2-byte program `0x4e73` (P2A, as defined in [BIP 433](bip-0433.mediawiki)), and only when spent with an empty witness stack.
* Witness v2 with a 32-byte program (P2MR), as defined in [BIP 360](bip-0360.mediawiki). In a script path spend, the defined leaf versions are `0xc0` (Tapscript, as defined in [BIP 342](bip-0342.mediawiki)) and `0xc2` (MerkleScript). English in this SegWit v2 context is "leaf", not a Taproot-only name. Depth-zero P2MR trees stay anyone-can-spend as assigned in BIP 360 after the commitment opens. MerkleScript at leaf `0xc2` does not run at depth zero.

Creating an output with any other witness version or leaf version remains valid. Spending it is invalid unless that version is added by a later soft fork that also amends this list.

### Control block size

A Taproot (P2TR) control block is `33 + 32 * m` bytes ([BIP 341](bip-0341.mediawiki)). A P2MR control block is `1 + 32 * m` bytes ([BIP 360](bip-0360.mediawiki)), because P2MR omits the internal key. Rule 5 caps both at 257 bytes:

* P2TR: `m <= 7` (128 scripts).
* P2MR: `m <= 8` (256 scripts).

Depth-zero P2MR (`m = 0`) has a 1-byte control block and is under this cap.

### Applicability of rules 6 and 7

Rules 6 and 7 apply to Tapscript at P2TR leaf `0xc0`, to Tapscript at P2MR leaf `0xc0`, and to MerkleScript at P2MR leaf `0xc2` (Merkle depth `m >= 1`). They do not apply to BIP 141 witness scripts or to legacy/P2SH scripts. Depth-zero P2MR skips script execution as assigned in BIP 360, so those two rules do not run at depth zero.

## Rationale

### Permanent, not one-year

BIP 110 used a one-year `active_duration` so that blunt limits could expire while a longer-term design was written. That expiry is the problem this document refuses. Data storage that is invalid for a year and valid the next year is still a supported use case with a calendar. BIP 110 is Closed following a chain split with stalled mining. A permanent reduced-data rule does not restore those vectors by timeout.

Upgrade hooks (undefined witness versions, annex, `OP_SUCCESS*`) stay closed while RDPS is active. Because this deployment does not expire, later upgrades that need those hooks must activate as explicit exceptions (as MerkleScript OP_CAT does for `0x7e` at P2MR leaf `0xc2`) or must replace this BIP. That is stricter than BIP 110, which treated the closed hooks as a one-year pause. It is the cost of not re-opening unlimited witness data.

### Why 34-byte scriptPubKeys, and why no OP_RETURN exception

Unspent scriptPubKeys must live in the UTXO set on fast media. Modern monetary outputs are 34 bytes or smaller: the scriptPubKey is a version byte plus a 32-byte commitment, or a 20-byte hash in older types. Larger scriptPubKeys are a UTXO-bloat vector and a poison-block vector.

BIP 110 allowed OP_RETURN up to 83 bytes because those outputs are unspendable and historically tolerated. A permanent rule that keeps that exception is a permanent OP_RETURN data product. This BIP does not ship that product. A 34-byte scriptPubKey can still hold `OP_RETURN` plus a 32-byte push (`0x6a 0x20` and 32 bytes), which is a hash-sized commitment. Anything larger, including the old 83-byte policy shape, is invalid for new outputs.

### Why 32-byte pushes, and why no redeemScript exception

BIP 110 used 256 bytes, enough to keep typical cryptographic material and small enough to break contiguous image payloads. A permanent cap can be tighter. 32 bytes is the size of a SHA-256 digest, a secp256k1 x-only public key, and the MerkleScript reconstruction chunk. MASS encodings larger than 32 bytes are not a single push. They are a sequence of 32-byte pushes that the CHECKSIG-family opcode concatenates. MerkleScript cites this cap. The consensus limit and the reconstruction rule share one number so PQ signatures do not need a hidden `OP_CAT` dependency.

BIP 110 exempted the BIP16 redeemScript push because "scripts are not data." The redeemScript is still a contiguous scriptSig payload that can be tens of kilobytes. P2SH is not how new monetary scripts should be published. Native witness and P2MR leaf scripts remain exempt from rule 2 as scripts; their interior pushes are not. Removing only the redeemScript exemption closes the legacy contiguous hole without capping MerkleScript bodies.

Witness scripts, Tapscripts, and MerkleScripts stay exempt from rule 2 because they are the program. Capping those at 32 bytes would make MerkleScript and ordinary P2WSH unusable. Interior OP_PUSHDATA* still hits the 32-byte cap.

### Why undefined witness and leaf versions cannot be spent

Undefined versions currently accept any witness, which is an unbounded data field. Creating those outputs stays valid so a later soft fork can assign them without a migration of already-sent coins. Spending them stays invalid until this list is amended. Rule 3 uses English "leaf" for SegWit v2 (P2MR) and for the P2TR script-path version byte. The tagged-hash tag in BIP 360 remains `TapLeaf`. This document does not rename that tag.

Witness v2 P2MR leaves `0xc0` (Tapscript) and `0xc2` (MerkleScript) are on the defined list so those spends, including QuBit/MASS at `0xc2`, are not classified as undefined. Depth-zero P2MR remains the assigned anyone-can-spend path. Unknown leaves other than `0xc0` and `0xc2` on P2MR are undefined for rule 3 while RDPS is active, which closes the BIP 360 future-leaf success path the same way rule 6 closes `OP_SUCCESS*`.

### Why the annex is invalid

The annex is undefined and unlimited. It has no monetary use today. A permanent RDPS does not leave an unlimited witness suffix.

### Why control blocks stop at 257 bytes

The control block is a leaf version byte, a Merkle path, and (on P2TR) an internal key. 257 bytes is BIP 110's cap: a P2TR tree of 128 scripts. P2MR omits the internal key, so the same byte cap allows one extra Merkle level (256 scripts). That is still a small tree by BitVM standards. The tradeoff is the same one BIP 110 accepted, without an expiry that would later restore 128-level trees. Non-script uses of a tree can still nest extra hashes inside a leaf.

### Why OP_SUCCESS* is illegal even unexecuted, including 0x7e unless CAT is active

`OP_SUCCESS*` is the BIP 342 upgrade path. Any script that contains those opcodes, even in an untaken branch, is an unlimited-data container today because execution never reaches a well-defined check. Rule 6 closes that path while RDPS is active.

Opcode `0x7e` is BIP 342 `OP_SUCCESS126` and BIP 347 `OP_CAT`. The interesting combinations, matching MerkleScript, are:

* CAT inactive, RDPS inactive: `0x7e` is `OP_SUCCESS126` as in BIP 342.
* CAT inactive, RDPS active: `0x7e` is illegal even unexecuted.
* CAT active, RDPS inactive or active: `0x7e` is `OP_CAT` at P2MR leaf `0xc2` only.

CAT is Federalism/QuBit bit 7, not part of the PQ suite flag (bit 3). An operator can accept P2MR MASS spends without enabling concatenation, and can enable concatenation without enabling PQ types. CAT results are not rule-2 pushes. BIP 347's 520-byte concatenation limit applies. Operators who do not want 520-byte assembled stack values keep bit 7 off. That is the data-reduction control; it is not smuggled into rule 2.

### Why executing OP_IF and OP_NOTIF is invalid

With Taproot and P2MR, conditions belong in the tree, not in executed `OP_IF`. `OP_IF` is also how some inscription-style payloads skip execution. Rule 7 invalidates executing `OP_IF` and `OP_NOTIF` regardless of result. Unexecuted copies of those opcodes are not by themselves a rule-7 failure; they are unreachable in practice if every executed `OP_IF` fails. Miniscript that habitually emits `OP_IF` must use other leaves or pre-activation UTXOs.

### Why grandfathering exists, and why anti-PBA does not use it

The seven rules can make a particular script or witness illegal. Coins that already exist must remain spendable as they were, or this fork confiscates. Grandfathering by output height is the BIP 110 answer and is kept.

The anti-PBA rule does not confiscate. It only splits spends across transactions. A pre-activation P2PKH UTXO is still spendable; a transaction may simply not bundle more than two such inputs. Further spends are later transactions, mined in parallel (same block) or in series (later blocks). Pathological validation cost is a property of the spending transaction's shape, not of the old UTXO. Grandfathering that shape would leave the attack in place for every pre-activation coin forever.

"Legacy sigops accounting" is the pre-segwit counter (scriptSig, scriptPubKey, P2SH redeemScript) that BIP 54 still uses for its 2500-per-transaction cap. Native witness spends use BIP 141 or BIP 342 budgets instead. Two legacy-sigops inputs per transaction is a stricter shape limit than BIP 54's 2500-sigops budget. BIP 54 remains a separate Federalism/QuBit bit (bit 0). This rule does not replace BIP 54.

### Why the proposal stays simple

The seven numbered rules are BIP 110's list with the permanent deltas called out in place. Reviewers who already read BIP 110 can diff this document against that one. A more elaborate "good" limit (weighted witness, annex length, per-item pricing) can still be proposed later as a replacement of this BIP. This document does not wait on that design.

### Tradeoffs

The same classes of tradeoff BIP 110 named still apply, and they no longer expire:

1. Control-block depth. BitVM-style trees that need more than 128 P2TR scripts or 256 P2MR scripts cannot publish that path on L1 while RDPS is active. They can wait, use a leaf that commits to a deeper structure off the consensus control block, or use another layer.
2. Upgrade hooks. Undefined versions, annex, and `OP_SUCCESS*` are not available except for the explicit MerkleScript OP_CAT exception at `0x7e`. Later opcode soft forks need a new exception or a replacement of this BIP.
3. Miniscript `OP_IF`. Compilers that emit `OP_IF` in Tapscript or MerkleScript must stop doing so for new outputs.
4. P2SH redeemScripts larger than 32 bytes cannot be pushed for new P2SH coins. New monetary scripts should be native witness or P2MR.
5. CAT can assemble up to 520 contiguous bytes if bit 7 is on. That is an explicit flag, not a silent hole in rule 2.
6. Two legacy-sigops inputs per transaction increases the number of transactions needed to consolidate old P2PKH/P2SH coins. Fees for that consolidation rise. Native witness consolidation is unaffected.

Funds are at risk only in the same narrow pre-signed, NUMS-locked, deep-leaf or `OP_IF` constructions BIP 110 described, and only for UTXOs created at or after activation. Pre-activation UTXOs remain spendable under the seven-rule grandfather. The anti-PBA rule can delay consolidation. It does not freeze those coins.

## Backward Compatibility

This is a soft fork. Non-upgraded nodes accept blocks that follow these rules. They will not reject spends that upgraded nodes reject.

P2TR Tapscript is unchanged except for the restrictions in the seven rules: leaf `0xc0` on witness version 1 still uses BIP 342, including disabled `OP_CHECKMULTISIG`, implicit 32-byte key dispatch, and `OP_SUCCESS126` at `0x7e` unless BIP 347 is separately active. MerkleScript OP_CAT does not redefine `0x7e` on P2TR.

P2MR Tapscript spends at leaf `0xc0` and MerkleScript spends at leaf `0xc2` remain valid defined spends. Depth-zero P2MR anyone-can-spend behavior is already assigned in BIP 360 and is not altered here.

New outputs with scriptPubKeys larger than 34 bytes, including typical 83-byte OP_RETURN, are invalid. Wallets and protocols that still emit those outputs must stop.

BIP16 redeemScripts larger than 32 bytes cannot be pushed when spending post-activation P2SH outputs. Migrate those coins before creating new P2SH UTXOs that need a larger redeemScript, or spend them with at most two legacy-sigops inputs per transaction if they already exist.

Miniscript compilers must not emit executed `OP_IF`/`OP_NOTIF` in Tapscript or MerkleScript for outputs created after activation.

Users storing arbitrary data in the Bitcoin blockchain should use other networks. This chain does not support that use case.

There is no expiry that restores BIP 110-era or pre-BIP-110 behavior.

## Deployment

This feature is Federalism/QuBit bit 6. Activation uses the Protocol Federalism mechanism: an independent BIP 8 version bit, independent Threshold Activated / Canary Activated / Activation Rejected choice, and independent config bits. Exact `nVersion` bit numbers are the Protocol Federalism Open Question (lowest free bits after csv bit 0 and segwit bit 1). Shared start height and timeout are specified in Protocol Federalism. A canary is not proposed in this document. Stakeholders may define one.

This deployment is permanent. Once ACTIVE, the rules remain enforced. There is no `active_duration`, no EXPIRED state, and no one-year timeout of the consensus limits.

GBT deployment naming follows the implementation that ships Federalism/QuBit knobs. This document does not reuse BIP 110's modified BIP 9 parameters (`bit` 4, 55 percent, `max_activation_height`, `active_duration`).

## Reference Implementation

None yet for these permanent rules. Earlier reduced-data work for the temporary BIP 110 rule set lives on the Bitcoin Knots / dathonohm `uasf-modified-bip9` branch cited by BIP 110. MerkleScript reconstruction under the 32-byte cap is specified in the MerkleScript BIP and implemented toward [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc). Protocol Federalism knobs are specified in the Protocol Federalism BIP.

## Open Questions

* Discussion URL is omitted until the author pastes one.
* Exact BIP 8 `nVersion` bit for this feature (Protocol Federalism Open Question).
* Whether stakeholders will propose a Canary construction for bit 6.
* Once editors assign a number, BIP 110 should list that number in Proposed-Replacement. This draft does not edit `bip-0110.mediawiki`.

## References

[BIP 110](bip-0110.mediawiki) (Reduced Data Temporary Softfork; Closed), [BIP 141](bip-0141.mediawiki), [BIP 16](bip-0016.mediawiki), [BIP 54](bip-0054.md), [BIP 341](bip-0341.mediawiki), [BIP 342](bip-0342.mediawiki), [BIP 347](bip-0347.mediawiki), [BIP 360](bip-0360.mediawiki), [BIP 433](bip-0433.mediawiki), MerkleScript, MASS, QuBit, Protocol Federalism.

[libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc).

## Credits

The seven-rule structure, UTXO grandfathering, defined-versions list, and much of the data-storage motivation are adapted from BIP 110 by Dathon Ohm, with original draft and advice from Luke-Jr. Permanent deployment, the 32-byte cap, removal of the OP_RETURN and redeemScript exceptions, witness v2 P2MR leaves `0xc0` (Tapscript) and `0xc2` (MerkleScript), English "leaf" in SegWit v2, MerkleScript/`OP_CAT` interaction, and the anti-PBA rule are this document.
