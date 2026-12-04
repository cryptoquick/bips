  BIP: ?
  Layer: Consensus (soft fork)
  Title: Multi Algorithm Signature Scheme (MASS)
  Authors: Hunter Beast <hunter@surmount.systems>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-3-Clause
  Requires: 360

## Abstract

MASS specifies the cryptographic signature schemes that may be used inside Pay-to-Merkle-Root (P2MR) MerkleScript leaves. It covers post-quantum schemes and Schnorr signatures over multiple elliptic curves.

BIP 360 defines Pay-to-Merkle-Root outputs as SegWit version 2. Assigned script-path execution at leaf 0xc0 is Tapscript (BIP 342), on P2TR and on P2MR. MerkleScript is leaf version 0xc2 on P2MR, with MASS CHECKSIG-family opcodes. The QuBit PQ flag enables that leaf version plus the initial MASS algorithms. Depth-zero P2MR trees stay anyone-can-spend as assigned in BIP 360. MerkleScript OP_CAT is a separate flag at leaf 0xc2.

In the QuBit deployment a single PQ activation flag (governed by Protocol Federalism) enables P2MR together with the initial MASS suite. Later reserved identifiers in this document are names only. They do not receive type integers in this version.

## Copyright

This BIP is licensed under the BSD 3-clause license.

## Motivation

P2MR removes the key-path spend so that no elliptic-curve public key is exposed until spend time. MASS provides the concrete algorithms that may appear in the script path, allowing multi-algorithm agility without a separate activation bit for each scheme.

A type integer selects one or more of those algorithms. Hybrid spends set bits in that same integer and present one public-key and signature pair per set bit. There is no separate hybrid type and no extra activation bit for combinations.

The secp160k1 scheme exists so the canary leaf commitment can be a small discrete-log bounty. K-521 exists so a 521-bit Koblitz curve can be specified on K-256 design decisions rather than on P-521. The post-quantum identifiers exist so lattice and hash-based NIST schemes can share the same MerkleScript CHECKSIG overloading.

## Specification

### Relationship to BIP 360, MerkleScript, and QuBit

BIP 360 defines Pay-to-Merkle-Root outputs as SegWit version 2. Assigned script-path execution at leaf 0xc0 is Tapscript (BIP 342), on P2TR and on P2MR. MerkleScript is leaf version 0xc2 on P2MR, with MASS CHECKSIG-family opcodes. The QuBit PQ flag enables that leaf version plus the initial MASS algorithms. Depth-zero P2MR trees stay anyone-can-spend as assigned in BIP 360. MerkleScript OP_CAT is a separate flag at leaf 0xc2.

English in SegWit v2 spending rules and in this document uses "leaf".

MASS algorithms are available only inside MerkleScript. MerkleScript is leaf version `0xc2` on P2MR, with MASS CHECKSIG-family opcodes, as specified in the MerkleScript BIP. MASS algorithms run at that leaf. MASS leaves need depth at least 1. Depth-zero P2MR script trees are anyone-can-spend after the commitment opens, as assigned in BIP 360 changelog 0.12.0 (2026-06-18). Script execution is skipped at depth zero, so MASS verification does not run there.

Unknown non-`0xc0`/`0xc2` leaves stay the BIP 360 future-soft-fork success path. Tapscript (BIP 342) at leaf `0xc0` on P2TR and on P2MR is unchanged.

### Type prefix

Every MASS public key and every MASS signature is prefixed by a Bitcoin CompactSize encoding of a type integer. One CompactSize byte covers type integers `0x00` through `0xfc`. MerkleScript requires this explicit type prefix. Tapscript is unchanged.

The public key is not inside the signature. The type prefix is not a substitute for the public key. A CHECKSIG-family opcode that consumes a MASS public key and a MASS signature MUST see the same type integer on both, except that a hybrid type integer (below) is matched by presenting one pair per set bit.

### Initial type identifiers

The initial, specified-now identifiers are:

| Type integer | Algorithm |
| --- | --- |
| `0x00` | secp256k1 Schnorr |
| `0x01` | secp160k1 canary Schnorr |
| `0x02` | K-521 |
| `0x03` | ML-DSA-44 |
| `0x04` | ML-DSA-87 |
| `0x05` | SLH-DSA-SHA2-128s |
| `0x06` | SLH-DSA-SHA2-256s |

Do not assign further type integers in this version. Type `0x02` is named K-521. Verification of `0x02` is not defined until the K-521 domain parameters in Open Questions exist.

If the type integer `t` is exactly one of `0x00` through `0x06`, verification uses that one algorithm. The spend MUST present exactly one public key and exactly one signature for that identifier. Type `0x02` without published domain parameters is invalid.

### Reserved identifiers

These names are reserved for later specification. They have no type integer in this version:

* WOTS+C
* FORS
* XMSS
* SHRINCS

Until a later MASS revision assigns type integers and encodings, a spend that needs a hash-based post-quantum algorithm uses an SLH-DSA identifier from the initial set (`0x05` or `0x06`). SLH-DSA-SHA2-128s already includes FORS and WOTS+ as internal components of FIPS 205. XMSS is the stateful component contemplated under SHRINCS. None of those internal components is a MASS type in this version.

### Hybrid spends

There is no separate hybrid type identifier.

If the type integer `t` is not exactly one of `0x00` through `0x06`, `t` is a bitfield over the initial identifiers. For each bit `i` in `0` through `6` that is set in `t`, algorithm identifier `i` is required. The spend MUST present one public-key and one signature pair for each such `i`, in increasing `i`. Verification fails if any set bit lacks a matching pair, if a pair is present for a bit that is not set, or if any required pair fails verification.

Bits 7 and above are not assigned. A type integer with any of those bits set is invalid. Type `0x02` as a set bit is invalid until K-521 domain parameters exist.

Hybrid therefore means enough public-key and signature pairs are present for the bits set in that type integer.

### Common Schnorr rules (BIP 340 extension)

Schnorr for QuBit / SegWit v2 is a MASS extension of BIP 340. It applies to types `0x00`, `0x01`, and `0x02` (the last only once K-521 domain parameters exist).

* Encoding of field elements and scalars uses BIP 340 `bytes()`: most-significant-byte first.
* The public key is x-only: a single `bytes(x)` of the curve's field size, with the even-Y convention of BIP 340 `lift_x`.
* The signature is `bytes(R.x) || bytes(s)` of two field/scalar widths. The public key is not concatenated into the signature.
* `s` MUST be in `1..n-1`. There is no extra low-S rule.
* `R` is the even-Y lift of `R.x`. Failure to lift is invalid.

### secp256k1 Schnorr (`0x00`)

This is BIP 340 on secp256k1, with the MASS type prefix and with the public key kept out of the signature.

* Public key: 32-byte x-only `X`.
* Signature: 32-byte `R.x` || 32-byte `s` (64 bytes).

Verification is BIP 340 verification of `(X, R.x || s)` over the MerkleScript message. The CompactSize type prefix is stripped before that check.

### secp160k1 canary Schnorr (`0x01`)

secp160k1 is a canary toy curve. SEC 2 specifies secp160k1. Encoding:

* Public key: 20-byte x-only `X`.
* Signature: 20-byte `R.x` || 20-byte `s` (40 bytes).

`s` is in `1..n-1` for that curve's order `n`. `bytes()` is most-significant-byte first. Even-Y `lift_x` is the 160-bit analogue of BIP 340. Bias from reducing a 160-bit hash into this group is accepted for the canary.

The canary leaf commitment in this document is how a secp160k1 public key is derived from a block hash. Older canary outputs that used a different recipe remain spendable as separate bounties.

### K-521 (`0x02`)

K-521 is this document's own 521-bit Koblitz variant. It is not SEC 2 `secp521r1` (P-521). Design decisions prefer K-256 over P-521. The rationale for not treating P-521 as the 521-bit choice is the joint statement from ONCD, NSA, and CISA on recent advances in cryptographic and related technologies:

https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662453/joint-statement-from-oncd-nsa-and-cisa-on-recent-advances-in-cryptographic-and/

(accessed: 2026-12-03).

Domain parameters `p`, `n`, and `G` are a named Open Question. SEC 2 specifies secp521r1 only. Until those K-521 parameters exist, type `0x02` is named and is not verifiable.

Once those parameters exist, encoding is BIP 340-style even-Y x-only:

* Public key: 66-byte `X`.
* Signature: 66-byte `R.x` || 66-byte `s` (132 bytes).

`bytes()` remains most-significant-byte first. `s` remains in `1..n-1`. The public key remains outside the signature.

### ML-DSA (`0x03`, `0x04`)

Verification follows NIST FIPS 204. The public key is not inside the signature.

* `0x03` ML-DSA-44: public key 1312 bytes, signature 2420 bytes.
* `0x04` ML-DSA-87: public key 2592 bytes, signature 4627 bytes.

Those sizes are from [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc). ML-DSA-44 matches `include/libbitcoinpqc/ml_dsa.h` macros `ML_DSA_44_PUBLIC_KEY_SIZE` and `ML_DSA_44_SIGNATURE_SIZE`. ML-DSA-87 matches the vendored Dilithium5 macros in `dilithium/ref/api.h`: `pqcrystals_dilithium5_PUBLICKEYBYTES` 2592 and `pqcrystals_dilithium5_BYTES` 4627. Dilithium5 is the FIPS 204 ML-DSA-87 parameter set.

### SLH-DSA (`0x05`, `0x06`)

Verification follows NIST FIPS 205. The public key is not inside the signature. Pure mode with empty context, matching libbitcoinpqc.

* `0x05` SLH-DSA-SHA2-128s: public key 32 bytes, signature 7856 bytes.
* `0x06` SLH-DSA-SHA2-256s: public key 64 bytes, signature 29792 bytes.

Those sizes are from [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc). SLH-DSA-SHA2-128s matches `include/libbitcoinpqc/slh_dsa.h` macros `SLH_DSA_SHA2_128S_PUBLIC_KEY_SIZE` and `SLH_DSA_SHA2_128S_SIGNATURE_SIZE`. SLH-DSA-SHA2-256s matches `sphincsplus/ref/params/params-sphincs-sha2-256s.h`: `SPX_N` 32 so `SPX_PK_BYTES` is `2 * SPX_N` = 64, and `SPX_BYTES` evaluates to 29792.

A 7856-byte SLH-DSA-SHA2-128s signature occupies 246 concatenating 32-byte pushes. A 29792-byte SLH-DSA-SHA2-256s signature occupies 931 such pushes. Reconstruction by concatenation is specified by the Reduced Data Permanent Soft Fork when that feature is active. MASS verification runs on the concatenated public key and signature.

### Size summary

| Identifier | Algorithm | Public key (bytes) | Signature (bytes) |
| --- | --- | ---: | ---: |
| `0x00` | secp256k1 Schnorr | 32 | 64 |
| `0x01` | secp160k1 canary Schnorr | 20 | 40 |
| `0x02` | K-521 | 66 | 132 |
| `0x03` | ML-DSA-44 | 1312 | 2420 |
| `0x04` | ML-DSA-87 | 2592 | 4627 |
| `0x05` | SLH-DSA-SHA2-128s | 32 | 7856 |
| `0x06` | SLH-DSA-SHA2-256s | 64 | 29792 |

K-521 sizes apply only after domain parameters exist. Public-key and signature sizes do not include the CompactSize type prefix.

### Canary leaf commitment

The canary is the leaf commitment. English in SegWit v2 and MASS uses "leaf".

This recipe replaces pre-DA double HASH160.

1. Let `prev_block_hash` be the 32-byte hash of the previous block (the last block).
2. `mid = SHA256(prev_block_hash)` (32 bytes). Hash the last block hash first so the NUMS mix cannot be computed before that block exists.
3. `preimage = mid || NUMS_X` (64 bytes, 512 bits). `NUMS_X` is BIP 341 `0x50929b74c1a04954b78b4b6035e97a5e078a5a0f28ec96d547bfee9ace803ac0`, used as a hardcoded salt hashed separately from the block hash.
4. `x = HASH160(preimage)` (20 bytes, secp160k1 field).
5. `P = lift_x(x)`. If lift fails, clear the least significant bit of the HASH160 integer (BIP 340 `bytes()` is most-significant-byte first, so the low bit of the last byte) and retry.

The resulting x-only public key is a type-`0x01` MASS key. A canary spend is a MerkleScript spend of a leaf that commits to that key, at depth at least 1.

Older canary outputs remain spendable as separate bounties. Red teams work the earliest remaining canary first.

Canary lock-in relative to reorgs and activation depth is specified by Protocol Federalism, not by this document. This document only defines how the canary public key is derived.

### Integration

The QuBit PQ flag enables MerkleScript at leaf `0xc2` plus the initial MASS algorithms in this document. Adding a later reserved name requires an update to this document and a type integer assigned in that update. It does not require a new activation bit per algorithm.

MASS does not change Tapscript. MASS does not assign BIP numbers. MASS does not define Protocol Federalism knobs.

## Rationale

A single updatable algorithm list avoids a combinatorial explosion of activation bits. The QuBit PQ flag turns on the initial set together. New schemes are added by revising this document.

The type prefix is an explicit CompactSize so MerkleScript CHECKSIG overloading can select an algorithm without relying on public-key length alone. ML-DSA-44 and ML-DSA-87 have different lengths, but SLH-DSA-SHA2-128s public keys are 32 bytes, the same width as secp256k1 x-only keys. Length is not a reliable discriminator. Tapscript stays on BIP 340 without this prefix.

The public key stays out of the signature so the signature encoding matches how Script already separates pubkey and signature arguments. Schnorr on QuBit / SegWit v2 is therefore a MASS extension of BIP 340, not a new Schnorr object that concatenates `P` into `sig`. `bytes()` is most-significant-byte first because BIP 340 already defined that. `s` in `1..n-1` rejects zero and rejects `s = 0 mod n` without importing BIP 66 low-S, which is a DER rule and not a BIP 340 rule.

Hybrid is a bitfield of the same type integer rather than a new type so combinations do not consume identifier space and do not need their own activation bits. Values `0x00` through `0x06` stay single-algorithm identifiers so the initial map is stable. A hybrid uses a type integer outside that range with the corresponding bits set. There is no hybrid type byte.

secp160k1 is a toy curve for the canary. 20-byte x-only keys and 20-byte scalars keep the bounty small. HASH160 of a 64-byte preimage produces exactly that field width.

The canary hashes `prev_block_hash` with SHA256 before mixing `NUMS_X` so the NUMS salt cannot be combined with a block hash that does not yet exist. `NUMS_X` is BIP 341's nothing-up-my-sleeve x-coordinate, used here as a hardcoded salt, not as a secp256k1 public key. `lift_x` failure clears the least significant bit of the last HASH160 byte because BIP 340 `bytes()` is most-significant-byte first, so that bit is the low bit of the integer. Retrying after that clear is cheaper than rehashing and stays inside the 160-bit field.

Older canary outputs remain bounties so a recipe change does not confiscate coins. Red teams work the earliest remaining canary first so the oldest discrete-log target is the one that measures progress.

K-521 is a Koblitz construction at 521 bits, following K-256 design decisions rather than P-521. SEC 2 specifies secp521r1 only. The ONCD, NSA, and CISA joint statement is the cited reason not to treat P-521 as the 521-bit default (accessed: 2026-12-03). Domain parameters stay an Open Question so this version can name type `0x02` and the 66/132 encoding without pretending SEC 2 already published a 521-bit Koblitz curve.

ML-DSA-44 and SLH-DSA-SHA2-128s sizes are the libbitcoinpqc public macros. ML-DSA-87 and SLH-DSA-SHA2-256s are not yet exposed as public `ML_DSA_87_*` / `SLH_DSA_SHA2_256S_*` macros in `ml_dsa.h` / `slh_dsa.h`. This document still takes their sizes from that same library: Dilithium5 in `dilithium/ref/api.h` and SPHINCS+ SHA2-256s in `sphincsplus/ref/params/params-sphincs-sha2-256s.h`. Inventing other widths would fork the reference implementation.

WOTS+C, FORS, XMSS, and SHRINCS stay reserved names without type integers so this version does not ship encodings libbitcoinpqc does not implement. SLH-DSA is the hash-based fallback because FIPS 205 already contains FORS and WOTS+ internally.

MASS requires depth at least 1 because BIP 360 depth-zero trees skip script execution. A canary or PQ leaf at depth zero would be anyone-can-spend after the commitment opens, which is not a signature check.

## Backward Compatibility

This is a consensus soft fork. It requires BIP 360.

Non-upgraded nodes do not interpret MASS type prefixes or the new signature algorithms. They see P2MR outputs according to BIP 360. Upgraded nodes accept MASS spends only inside MerkleScript at leaf `0xc2` after the QuBit PQ flag is active, and only at depth at least 1.

Tapscript on P2TR is unchanged. BIP 340 verification on P2TR is unchanged. Type prefixes are a MerkleScript requirement, not a Tapscript requirement.

Older canary outputs that used pre-DA double HASH160 remain spendable as separate bounties. They are not converted by this recipe.

Unknown type integers, reserved names used as if they had type integers, and type `0x02` before K-521 domain parameters exist are invalid on upgraded nodes.

## Reference Implementation

Cryptographic primitives: [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc) (secp256k1 Schnorr, ML-DSA-44, SLH-DSA-SHA2-128s, and the vendored Dilithium5 / SPHINCS+ SHA2-256s parameter headers cited above). Full consensus integration and MerkleScript opcode bindings are in progress. Bitcoin Inquisition and the BIP 360 reference implementation provide bases for testing.

## Open Questions

* K-521 domain parameters `p`, `n`, and `G`. SEC 2 specifies secp521r1 only. Type `0x02` stays named and non-verifiable until those parameters are published.

## References

1. BIP 340, Schnorr Signatures for secp256k1 (`bytes()`, `lift_x`, even-Y x-only).
2. BIP 341, Taproot (`NUMS_X`).
3. BIP 360, Pay-to-Merkle-Root.
4. MerkleScript, QuBit, Protocol Federalism, Reduced Data Permanent Soft Fork (working titles in this repository).
5. NIST FIPS 204, Module-Lattice-Based Digital Signature Standard.
6. NIST FIPS 205, Stateless Hash-Based Digital Signature Standard.
7. SEC 2, secp160k1 and secp521r1.
8. [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc).
9. [ONCD, NSA, and CISA joint statement on recent advances in cryptographic and related technologies](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662453/joint-statement-from-oncd-nsa-and-cisa-on-recent-advances-in-cryptographic-and/) (accessed: 2026-12-03).
