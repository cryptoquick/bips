```
  BIP: ?
  Layer: Consensus (soft fork)
  Title: MerkleScript: SegWit version 2 spending rules
  Authors: Hunter Beast <hunter@surmount.systems>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-3-Clause
  Requires: 341, 342, 360
```

## Abstract

This document specifies MerkleScript: SegWit version 2 spending rules. BIP 360 defines Pay-to-Merkle-Root outputs as SegWit version 2. Assigned script-path execution at leaf 0xc0 is Tapscript (BIP 342), on P2TR and on P2MR. MerkleScript is leaf version 0xc2 on P2MR, with MASS CHECKSIG-family opcodes. The QuBit PQ flag enables that leaf version plus the initial MASS algorithms. Depth-zero P2MR trees stay anyone-can-spend as assigned in BIP 360. MerkleScript OP_CAT is a separate flag at leaf 0xc2.

MerkleScript is BIP 342 opcode numbers at leaf `0xc2` on P2MR, with different CHECKSIG-family behavior than Tapscript leaf `0xc0`. It defines the witness field for a SegWit version 2 spend, that CHECKSIG-family overloading at `0xc2`, the classical and post-quantum opcode subsets, the explicit CompactSize type prefix, reconstruction of MASS encodings from 32-byte pushes, the BIP 342 common signature message, and the separate OP_CAT flag at leaf `0xc2`. The P2MR control byte for MerkleScript is `0xc3` (leaf version `0xc2` with parity bit 1).

## Copyright

This BIP is licensed under the BSD 3-clause license.

## Motivation

BIP 360 defines the P2MR output: the witness program (`OP_2` plus a 32-byte merkle root), the address format, and how leaves hash to that root. This document specifies the witness field (`txinwitness`) when spending that program, then MerkleScript execution at leaf `0xc2` so Multi Algorithm Signature Scheme (MASS) primitives can be checked. Assigned BIP 360 executes a leaf with version `0xc0` under BIP 342 Tapscript rules on P2TR and on P2MR, and skips script execution entirely at depth zero. Leaf `0xc2` is unknown until the QuBit PQ suite flag is active.

Tapscript leaf `0xc0` on P2TR and on P2MR is left unchanged. [BIP 341](bip-0341.mediawiki) recommends even leaf version values starting `0xc0`, `0xc2`, ... `0xfe`. Tapscript occupies `0xc0`. MerkleScript uses the next recommended even value, `0xc2`. P2MR control blocks keep parity bit 1, so the MerkleScript control byte is `0xc3`. P2TR and P2MR leaf `0xc0` keep BIP 342 size dispatch, disabled `OP_CHECKMULTISIG`, and OP_SUCCESS upgrade behavior.

Post-quantum public keys and signatures are larger than the historical 520-byte stack-element limit can hold in one push, and the Reduced Data Permanent Soft Fork (RDPS) caps pushes at 32 bytes. MerkleScript reconstructs MASS encodings by concatenating consecutive pushes rather than inventing new opcodes per scheme. `OP_CAT` remains a separate flag (Federalism/QuBit bit 7) at leaf `0xc2`, independently configurable like every other inventory bit, and does not turn on CAT for P2TR or for P2MR leaf `0xc0`.

## Relation to other BIPs

| BIP | Title | Relation |
|-----|-------|----------|
| [141](bip-0141.mediawiki) | Segregated Witness (Consensus layer) | SegWit version and witness field. P2MR is version 2. |
| [341](bip-0341.mediawiki) | Taproot: SegWit version 1 spending rules | Version-1 analogue. This document is the version-2 spend spec. |
| [342](bip-0342.mediawiki) | Validation of Taproot Scripts | Opcode baseline. Leaf `0xc0` remains Tapscript on P2TR and on P2MR. This document overloads CHECKSIG-family behavior at leaf `0xc2` on P2MR. |
| [347](bip-0347.mediawiki) | OP_CAT in Tapscript | Same opcode `0x7e`. This document's CAT flag is P2MR-only at leaf `0xc2` and independently configurable. BIP 347 is a citation, not a Requires dependency. |
| [348](bip-0348.md) | CHECKSIGFROMSTACK | One of the six classical signature-checking opcodes this document names. |
| [360](bip-0360.mediawiki) | Pay-to-Merkle-Root (P2MR) | Witness program and merkle-root construction. This document interprets the witness field when spending that program. |
| [449](bip-0449.md) | OP_TWEAKADD | secp-only. Not overloaded for PQ. |
| [MASS](bip-mass.md) | Multi Algorithm Signature Scheme | Algorithms and type bytes inside these leaves. Working title. |
| [RDPS](bip-reduced-data-permanent.md) | Reduced Data Permanent Soft Fork | 32-byte push cap that reconstruction uses. Working title. |
| [Protocol Federalism](bip-protocol-federalism.md) / [QuBit](bip-qubit.md) | Informational | Per-feature flags. Every inventory bit is independently configurable. |

## Specification

### Witness field

The **witness program** is the 32-byte merkle root in the `scriptPubKey`, as defined in [BIP 360](bip-0360.mediawiki). The **witness field** is the spending input's `txinwitness`. This document specifies the witness field. It does not redefine the witness program. The BIP 360 figure's top box is this document's witness field (`txinwitness`), and the `scriptPubKey` 32-byte push is the witness program defined in BIP 360.

A P2MR output is a native SegWit output (see [BIP 141](bip-0141.mediawiki)) with version 2 and a 32-byte witness program. The following rules interpret the witness field when that program is spent. Language follows the script-path spend in [BIP 341](bip-0341.mediawiki) as adapted for P2MR.

* Let *q* be the 32-byte array containing the witness program (the second push in the `scriptPubKey`) which represents the Merkle root of the script tree, as defined in BIP 360.
* Fail if the witness field does not have two or more elements.
* Fail if the witness field has exactly two elements and the first byte of the last element is `0x50`.
* If there are at least three witness field elements, and the first byte of the last element is `0x50`, this last element is called *annex a* and is removed from the witness field. The annex (or the lack thereof) is always covered by the signature and contributes to transaction weight, but is otherwise ignored during P2MR validation.
* There must be at least two witness field elements left.
    * Call the second-to-last element *s*, the leaf script (as defined in BIP 341).
    * The last element is called the control block *c*, and must have length `1 + 32 * m`, for a value of *m* that is an integer between 0 and 128, inclusive. Fail if it does not have such a length. The control block contains no internal key.
    * Let *v = c[0] & 0xfe* be the *leaf version* (as defined in BIP 341). To maintain leaf version encoding compatibility the last bit of *c[0]* is unused and must be 1 (parity bit 1).
    * Let *k<sub>0</sub> = hash<sub>TapLeaf</sub>(v || compact_size(size of s) || s)*; also call it the *leaf hash*. In SegWit v2 the object is a leaf; the tagged-hash tag remains `TapLeaf`.
    * For *j* in *[0,1,...,m-1]*:
        * Let *e<sub>j</sub> = c[1+32j:33+32j]*.
        * Let *k<sub>j+1</sub>* depend on whether *k<sub>j</sub> < e<sub>j</sub>* (lexicographically):
            * If *k<sub>j</sub> < e<sub>j</sub>*: *k<sub>j+1</sub> = hash<sub>TapBranch</sub>(k<sub>j</sub> || e<sub>j</sub>)*.
            * If *k<sub>j</sub> >= e<sub>j</sub>*: *k<sub>j+1</sub> = hash<sub>TapBranch</sub>(e<sub>j</sub> || k<sub>j</sub>)*.
    * Let *r = k<sub>m</sub>*.
    * If *q != r*, fail. The recovered root *r* is compared to the witness program *q* from BIP 360.
    * If *m = 0*, succeed immediately (anyone-can-spend after the commitment opens).
    * The remaining witness field elements, excluding the leaf script *s*, the control block *c*, and the annex *a* if present, are the initial stack.

The steps above follow the script path spend logic from BIP 341 with the following changes:

* The witness program is the Merkle root of the script tree and not a tweaked public key. This means that we skip directly to the BIP 341 script path validation. BIP 360 specifies that program.
* We compute the script tree Merkle root *r* and compare it directly to the witness program *q*.
* The control block is `1 + 32*m` bytes, instead of `33 + 32*m` bytes: parity bit 1 and no internal key.
* If the leaf script is at depth zero (*m = 0*), script execution is skipped and validation automatically succeeds.

If *m >= 1* and the leaf version is `0xc0`, execute the leaf script as BIP 342 Tapscript. Leaf `0xc0` on P2MR and on P2TR remains BIP 342; this document does not overload `0xc0`.
If *m >= 1* and the leaf version is `0xc2` and the QuBit PQ suite flag is active, execute the leaf script as MerkleScript as specified below. The P2MR control byte for that leaf is `0xc3` (leaf version `0xc2` with parity bit 1).
If *m >= 1* and the leaf version is `0xc2` and the QuBit PQ suite flag is inactive, the leaf is unknown: after the Merkle commitment is checked, script execution of that leaf must succeed.
Unknown even leaves other than `0xc0` and (after the PQ flag) `0xc2` stay the BIP 360 future-soft-fork success path: after the Merkle commitment is checked, script execution of those leaves must succeed.

### Applicability

The MerkleScript execution rules below apply only to a SegWit spend whose `scriptPubKey` is a P2MR witness program as defined in [BIP 360](bip-0360.mediawiki) (SegWit version 2, 32-byte witness program), whose witness field contains a valid control block that selects a leaf of version `0xc2` at Merkle depth `m >= 1`, and whose QuBit PQ suite flag is active. The control byte for that leaf is `0xc3` (parity bit 1).

They do not apply to:

* P2TR (SegWit version 1) spends, including Tapscript leaf `0xc0`.
* P2MR leaf `0xc0`, which remains BIP 342 Tapscript.
* P2MR leaves whose version is not `0xc2`.
* P2MR trees of depth zero (`m = 0`).
* P2MR leaf `0xc2` before the PQ suite flag is active (unknown leaf; succeed after the merkle check).

### Leaf version

The MerkleScript leaf version is `0xc2`. [BIP 341](bip-0341.mediawiki) recommends even leaf version values starting `0xc0`, `0xc2`, ... `0xfe`. Tapscript (BIP 342) occupies `0xc0`. MerkleScript uses the next recommended even value, `0xc2`. P2MR control blocks keep parity bit 1, so the MerkleScript control byte is `0xc3`.

Leaf `0xc0` on P2TR and on P2MR remains BIP 342 Tapscript. This document does not overload `0xc0`. Bindings vector `p2mr_single_leaf_script_tree` `leafVersion: 192` and `P2MR_LEAF_VERSION` in bitcoin-p2mr-pqc remain `0xc0` until a later bindings land outside this tree.

When the QuBit PQ suite flag is inactive, leaf `0xc2` is an unknown leaf: after the Merkle commitment is checked, script execution of that leaf must succeed. When that flag is active, leaf `0xc2` at `m >= 1` is MerkleScript as specified below.

Unknown even leaves other than `0xc0` and (after the PQ flag) `0xc2` stay the BIP 360 future-soft-fork success path: after the Merkle commitment is checked, script execution of those leaves must succeed.

### Depth zero

The witness field rules above succeed immediately when *m = 0* after the commitment opens. Assigned BIP 360, changelog 0.12.0 (2026-06-18), from [bitcoin/bips#2198](https://github.com/bitcoin/bips/pull/2198), records that depth-zero P2MR script trees are anyone-can-spend: if the leaf script is at depth zero, script execution is skipped and validation automatically succeeds.

MerkleScript therefore does not run at depth zero. MASS leaves need depth at least 1.

### Relation to BIP 342

When the QuBit PQ suite flag is active, a P2MR leaf `0xc2` is executed as BIP 342 Tapscript with the modifications in this document. Opcode numbers are not remapped. Overloading means the same opcode number has different behavior at MerkleScript leaf `0xc2` on P2MR than at Tapscript leaf `0xc0` on P2TR or on P2MR.

Unmodified BIP 342 rules that still apply include MINIMALIF, the tapscript sigops budget for executed signature opcodes with a non-empty signature, the 1000 combined stack and altstack element limit, and `OP_CODESEPARATOR` handling in the BIP 342 common signature message, except where RDPS or MASS reconstruction below replaces a size limit.

### Signature-checking opcodes

The six classical signature-checking opcodes in this tree, in historical order, are:

1. `OP_CHECKSIG` (`0xac`)
2. `OP_CHECKSIGVERIFY` (`0xad`)
3. `OP_CHECKMULTISIG` (`0xae`), which BIP 342 disabled in Tapscript; classical MerkleScript may use it on P2MR only
4. `OP_CHECKMULTISIGVERIFY` (`0xaf`), same P2MR-only re-enablement
5. `OP_CHECKSIGADD` (`0xba`), as introduced in BIP 342
6. `OP_CHECKSIGFROMSTACK` (`0xcc`), as introduced in [BIP 348](bip-0348.md)

`OP_CHECKSIGFROMSTACKVERIFY` is named in BIP 119 and is not an opcode BIP in this tree. MerkleScript does not add it.

#### Classical (elliptic-curve) schemes

When the CompactSize type prefix selects an elliptic-curve MASS type (secp256k1 Schnorr, secp160k1 canary Schnorr, or K-521 once MASS defines its domain parameters), all six opcodes above are defined.

`OP_CHECKMULTISIG` and `OP_CHECKMULTISIGVERIFY` use the pre-Tapscript stack layout, including the dummy element. This re-enablement is P2MR-only. P2TR Tapscript continues to disable those two opcodes as in BIP 342.

`OP_CHECKSIGADD` keeps BIP 342 add semantics for classical types.

`OP_CHECKSIGFROMSTACK` keeps BIP 348 stack layout (public key, message, signature) and verifies the reconstructed MASS signature against that message instead of the spending-transaction sighash. BIP 348 activation (QuBit bit 2) is independently configurable like every other inventory bit. When that CSFS flag is inactive, `0xcc` remains BIP 342 `OP_SUCCESS204`.

The secp160k1 abbreviated Schnorr CHECKSIG variant used by the QuBit canary is enabled only inside MerkleScript.

#### Post-quantum schemes

PQ MASS types (ML-DSA-44, ML-DSA-87, SLH-DSA-SHA2-128s, SLH-DSA-SHA2-256s, and later reserved hash-based identifiers in MASS) may be used only with:

* `OP_CHECKSIG`
* `OP_CHECKSIGVERIFY`
* `OP_CHECKSIGFROMSTACK`

They do not use `OP_CHECKMULTISIG`, `OP_CHECKMULTISIGVERIFY`, or linear aggregation (`OP_CHECKSIGADD`). A PQ type prefix on those three opcodes fails verification.

#### CompactSize type prefix

MerkleScript requires an explicit Bitcoin CompactSize type prefix on signature-checking opcodes. Implicit size dispatch (BIP 342: a 32-byte public key is Schnorr, any other non-zero length is an unknown public key type) is dropped on P2MR MerkleScript.

After the signature payload for an opcode is reconstructed as specified below, that payload begins with a Bitcoin CompactSize encoding of the MASS type integer. One CompactSize byte covers types `0x00` through `0xfc`. The remainder is the signature body. The public key is not inside the signature.

Dispatch is by that CompactSize type, not by the length of the public key or signature. The MASS document lists the type integers. Hybrid means enough public-key and signature pairs are present for the bits set in that type integer. There is no separate hybrid type.

Tapscript is unchanged: leaf `0xc0` on P2TR and on P2MR still uses BIP 342 size dispatch and does not require a CompactSize type prefix.

A CompactSize type integer that is not a MASS type defined at activation is an unknown type. Signature verification for an unknown type succeeds without checking a cryptographic signature, matching BIP 342 unknown public key types, so later MASS types can be added by soft fork. An empty signature is still the BIP 342 empty-signature path (CHECKSIG pushes 0; CHECKSIGVERIFY fails).

#### Reconstructing MASS encodings from 32-byte pushes

MASS public keys and signatures are reconstructed by concatenating consecutive stack pushes in stack order until the length defined for the selected type is reached. The last push may be shorter than the others. When RDPS is active, each of those pushes is at most 32 bytes.

This reconstruction is performed by the signature-checking opcode. It does not require `OP_CAT`.

Lengths cited from [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc) (accessed: 2026-12-03) headers:

| Scheme | Public key (bytes) | Signature (bytes) | Source |
|--------|--------------------|-------------------|--------|
| secp256k1 Schnorr | 32 | 64 | libbitcoinpqc README; BIP 340 |
| ML-DSA-44 | 1312 | 2420 | `include/libbitcoinpqc/ml_dsa.h` macros `ML_DSA_44_PUBLIC_KEY_SIZE` and `ML_DSA_44_SIGNATURE_SIZE` |
| SLH-DSA-SHA2-128s | 32 | 7856 | `include/libbitcoinpqc/slh_dsa.h` macros `SLH_DSA_SHA2_128S_PUBLIC_KEY_SIZE` and `SLH_DSA_SHA2_128S_SIGNATURE_SIZE` |

A 7856-byte SLH-DSA-SHA2-128s signature is 246 pushes under a 32-byte cap (245 pushes of 32 bytes and a final 16-byte push). An ML-DSA-44 public key is 41 pushes of 32 bytes. An ML-DSA-44 signature is 76 pushes (75 of 32 bytes and a final 20-byte push).

libbitcoinpqc on that access date implements ML-DSA-44 and SLH-DSA-SHA2-128s only. Encoding lengths for ML-DSA-87 and SLH-DSA-SHA2-256s follow FIPS 204 Table 2 and FIPS 205 until those macros exist in the library:

| Scheme | Public key (bytes) | Signature (bytes) | Source |
|--------|--------------------|-------------------|--------|
| ML-DSA-87 | 2592 | 4627 | [FIPS 204](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.204.pdf) Table 2 (accessed: 2026-12-03) |
| SLH-DSA-SHA2-256s | 64 | 29792 | [FIPS 205](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf) (accessed: 2026-12-03) |

secp160k1 and K-521 encodings are specified in MASS (20-byte X and 20-byte `s` for the canary curve; 66-byte X and 132-byte signature for K-521 once domain parameters exist).

If concatenation runs out of stack items before the selected type's length is reached, or if a push exceeds the active cap, the script fails.

### OP_TWEAKADD

[BIP 449](bip-0449.md) `OP_TWEAKADD` stays secp256k1 only. It is not defined for secp160k1, K-521, or any PQ MASS type.

### OP_CAT

Federalism/QuBit bit 7 is MerkleScript OP_CAT. Every inventory bit (0-7) is independently configurable (TA/CA/AR). Mixed configurations are permitted. One example: a node can accept P2MR MASS spends without concatenation, or enable CAT without the rest of the PQ suite. Each feature has its own BIP 8 version bit, its own TA/CA/AR, and its own config bits.

When bit 7 is active, opcode `0x7e` (BIP 347 / `OP_SUCCESS126`) becomes `OP_CAT` at leaf `0xc2` on P2MR. Semantics match [BIP 347](bip-0347.mediawiki): pop the top two stack values, push their concatenation in stack order, and fail if fewer than two values are on the stack or if the concatenated value would exceed 520 bytes.

This flag does not turn on CAT for P2TR or for P2MR leaf `0xc0`. P2TR `0x7e` remains BIP 342 `OP_SUCCESS126` unless a separate Tapscript CAT deployment (BIP 347 itself) is active. Leaf `0xc0` on P2MR does not gain CAT from this flag.

When bit 7 is inactive, `0x7e` stays BIP 342 `OP_SUCCESS` on P2MR leaf `0xc2`, except that RDPS makes `OP_SUCCESS` illegal even unexecuted if RDPS is also active. In that inactive-CAT plus active-RDPS combination, a P2MR MerkleScript that contains `0x7e` anywhere is invalid even if that opcode is in an unexecuted branch. When bit 7 and RDPS are both active, `0x7e` is `OP_CAT` and is therefore not an `OP_SUCCESS`.

### Resource limits

Unless RDPS replaces them, BIP 342 resource limits apply: no 10000-byte script size limit, no 201 non-push opcode limit, the tapscript per-input sigops budget, 1000 stack plus altstack elements, and 520 bytes per stack element.

When RDPS is active, witness field and push payloads used to reconstruct MASS encodings are capped at 32 bytes as specified above. Executing a signature opcode with a non-empty reconstructed signature still decrements the BIP 342 sigops budget by 50.

### Common Signature Message

The common signature message construction for P2MR outputs is exactly the same procedure as defined in [BIP 342 Common Signature Message Extension](bip-0342.mediawiki#user-content-Common_Signature_Message_Extension). This document is the spend-side home for that rule. It does not invent a new sighash.

For secp256k1 Schnorr types, the signature message is that BIP 342 extension of the [BIP 341 common signature message](bip-0341.mediawiki#common-signature-message). MASS defines encodings, endianness, and verification for the other types, including the secp160k1 canary.

## Rationale

Separating P2MR output structure (BIP 360: the witness program) from spending rules (this document: the witness field, then leaf `0xc2` execution) mirrors the BIP 341 / BIP 342 split. [BIP 341](bip-0341.mediawiki) recommends even leaf versions `0xc0`, `0xc2`, ... `0xfe`. Tapscript occupies `0xc0` on P2TR and on P2MR. MerkleScript uses `0xc2` on P2MR only, so a mixed tree can contain both script types. The PQ suite flag enables `0xc2` as MerkleScript. Before that flag, `0xc2` is an unknown leaf and succeeds after the merkle check, so a pre-activation `0xc2` leaf is anyone-can-spend once the commitment opens.

Overloading CHECKSIG-family opcodes is the same opcode number used differently at MerkleScript leaf `0xc2` on P2MR than at Tapscript leaf `0xc0` on P2TR or on P2MR. Re-enabling `OP_CHECKMULTISIG` and `OP_CHECKMULTISIGVERIFY` for classical MerkleScript is P2MR-only. BIP 342 disabled those opcodes in Tapscript because they are incompatible with batch verification. P2TR nodes that never enforce MerkleScript keep that disablement. PQ schemes skip MULTISIG and `OP_CHECKSIGADD` because those constructions assume small, linearly combinable elliptic-curve results that ML-DSA and SLH-DSA do not provide.

BIP 342 dispatches on public-key length so a 32-byte key is Schnorr and any other length is a soft-fork hook. MASS types include 32-byte public keys that are not secp256k1 (SLH-DSA-SHA2-128s is 32 bytes; secp160k1 is 20). Implicit size dispatch cannot tell those apart. An explicit CompactSize type prefix removes that collision. Tapscript keeps size dispatch so leaf `0xc0` on P2TR and on P2MR is unchanged.

RDPS rule 6 bans `OP_SUCCESS` even when unexecuted. That closes the BIP 342 upgrade path while RDPS is active, including opcode `0x7e`, unless the MerkleScript OP_CAT flag is also active. The interesting combinations are:

* CAT inactive, RDPS inactive: `0x7e` is `OP_SUCCESS126` as in BIP 342.
* CAT inactive, RDPS active: `0x7e` is illegal even unexecuted.
* CAT active, RDPS inactive or active: `0x7e` is `OP_CAT` at P2MR leaf `0xc2` only.

CAT is bit 7, not part of the PQ suite flag, so a node can accept P2MR MASS spends without enabling concatenation, and can enable concatenation without enabling PQ types.

Reconstruction by consecutive 32-byte pushes exists because SLH-DSA-SHA2-128s signatures are 7856 bytes (246 chunks of at most 32 bytes) and because CAT must not be a hidden dependency of MASS. The opcode concatenates; CAT remains a general-purpose stack tool.

Depth-zero P2MR trees are anyone-can-spend after the commitment opens, as specified in the witness field rules (assigned BIP 360 changelog 0.12.0), so a single-leaf tree cannot lock funds to MerkleScript or MASS. Putting a MASS script at depth zero would not run. Wallets that want MerkleScript must use depth at least 1.

`OP_TWEAKADD` is a secp256k1 group operation (order `n`, generator `G`). Defining it on a toy 160-bit curve or on a lattice scheme would not be the same operation, so it stays secp256k1 only.

## Backward Compatibility

Non-upgraded nodes treat SegWit version 2 witness programs as anyone-can-spend and generally will not relay them. Upgraded nodes that have not activated the PQ suite flag execute P2MR leaf `0xc0` as BIP 342 Tapscript and treat leaf `0xc2` as an unknown leaf that succeeds after the merkle check.

P2TR Tapscript is unchanged: leaf `0xc0` on SegWit version 1 still uses BIP 342, including disabled `OP_CHECKMULTISIG`, implicit 32-byte key dispatch, and `OP_SUCCESS126` at `0x7e` unless BIP 347 is separately active. P2MR leaf `0xc0` is the same BIP 342 Tapscript.

Re-enabling `OP_CHECKMULTISIG` on P2MR does not re-enable it on P2TR.

MerkleScript OP_CAT does not redefine `0x7e` on P2TR or on P2MR leaf `0xc0`.

Depth-zero P2MR anyone-can-spend behavior is already assigned in BIP 360 and is not altered here.

## Deployment

The QuBit PQ suite flag (Federalism/QuBit bit 3) enables MerkleScript at P2MR leaf `0xc2` and the initial MASS algorithms. MerkleScript OP_CAT is Federalism/QuBit bit 7, a separate BIP 8 version bit with its own TA/CA/AR and config bits, and applies at leaf `0xc2` only. Exact `nVersion` bit numbers are the Protocol Federalism Open Question (lowest free bits after csv bit 0 and segwit bit 1).

## Reference Implementation

Builds on the BIP 360 Python reference implementation and test vectors in the bitcoin/bips repository (`bip-0360/ref-impl`). MASS primitives and the sizes cited above are in [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc) (accessed: 2026-12-03). Bitcoin Inquisition provides a base for experimental script opcode testing. Full MerkleScript execution, CompactSize dispatch, and 32-byte reconstruction will be integrated with that library.

## Open Questions

* Discussion URL is omitted until the author pastes one.
* Whether a CAT result is also bound by the RDPS 32-byte stack-element cap is specified in the Reduced Data Permanent Soft Fork document.
* K-521 domain parameters `p`, `n`, and `G` remain a named Open Question in MASS. Type `0x02` is reserved until those parameters exist.

## References

[BIP 141](bip-0141.mediawiki), [BIP 340](bip-0340.mediawiki), [BIP 341](bip-0341.mediawiki), [BIP 342](bip-0342.mediawiki), [BIP 347](bip-0347.mediawiki), [BIP 348](bip-0348.md), [BIP 360](bip-0360.mediawiki), [BIP 449](bip-0449.md), [MASS](bip-mass.md), [QuBit](bip-qubit.md), [Protocol Federalism](bip-protocol-federalism.md), [Reduced Data Permanent Soft Fork](bip-reduced-data-permanent.md).

[libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc) (accessed: 2026-12-03).
[FIPS 204](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.204.pdf) (accessed: 2026-12-03).
[FIPS 205](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.205.pdf) (accessed: 2026-12-03).
[bitcoin/bips#2198](https://github.com/bitcoin/bips/pull/2198) (depth-zero anyone-can-spend, BIP 360 0.12.0).
