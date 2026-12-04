```
  BIP: ?
  Layer: Informational
  Title: QuBit Packaging and Feature Inventory
  Authors: Hunter Beast <hunter@surmount.systems>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-3-Clause
```

## Abstract

This BIP is the packaging and inventory for QuBit. It names the features that share a Protocol Federalism signaling window and the QuBit configuration knobs for that inventory. It does not define consensus rules. Consensus rules live in the feature BIPs.

QuBit is the name for P2MR SegWit v2 plus MASS spending rules plus [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc).

BIP 360 defines Pay-to-Merkle-Root outputs as SegWit version 2. Assigned script-path execution at leaf 0xc0 is Tapscript (BIP 342), on P2TR and on P2MR. MerkleScript is leaf version 0xc2 on P2MR, with MASS CHECKSIG-family opcodes. The QuBit PQ flag enables that leaf version plus the initial MASS algorithms. Depth-zero P2MR trees stay anyone-can-spend as assigned in BIP 360. MerkleScript OP_CAT is a separate flag at leaf 0xc2.

## Copyright

This BIP is licensed under the BSD 3-clause license.

## Motivation

Bitcoin soft-fork coordination has historically been sequential and conservative. Operators want a named bundle they can configure without waiting on a single all-or-nothing vote, and without this inventory BIP becoming a second copy of each feature's consensus text.

QuBit is that bundle. Protocol Federalism supplies the activation mechanism (independent Threshold Activated, Canary Activated, or Activation Rejected choices, BIP 8 version bits as a bitfield, and generic knobs that can outlive this inventory). This document lists the eight features that occupy bits 0-7 of the QuBit bitfield, cites the document that is normative for each bit, and defines the QuBit names for the Federalism knobs.

The design goal is multi-algorithmic agility with less conservatism than a typical single-feature soft fork. Existing UTXOs are grandfathered where a feature BIP says so. The long Federalism timeout makes the shared window effectively open-ended.

## Specification

### Packaging, not consensus

Layer is Informational. QuBit is the packaging and inventory. Consensus rules live in the feature BIPs. A node that implements only this document has no new consensus checks. Enforcement of a row is specified by that row's normative document.

Signaling uses the Protocol Federalism mechanism. Shared start height is the first retarget boundary on or after 2026-12-25. Shared timeout is the retarget boundary nearest 2140-01-03. Activation modes, thresholds, Canary depth, hard versus soft Activation Rejected, and the generic `-pf` / `-pfAT` / `-pfUR` surface are specified in the Protocol Federalism BIP. This BIP defines only the QuBit names for those knobs and the set of features that use the window.

Every inventory bit (0-7) is independently configurable (TA/CA/AR). Each feature has its own BIP 8 version bit, its own TA/CA/AR choice, and its own config bits. Mixed configurations are permitted. One example: a node can accept P2MR MASS spends without concatenation, or enable CAT without the rest of the PQ suite.

### Pay-to-Merkle-Root and the QuBit name

QuBit is the name for P2MR SegWit v2 plus MASS spending rules plus [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc).

BIP 360 defines Pay-to-Merkle-Root outputs as SegWit version 2. Assigned script-path execution at leaf 0xc0 is Tapscript (BIP 342), on P2TR and on P2MR. MerkleScript is leaf version 0xc2 on P2MR, with MASS CHECKSIG-family opcodes. The QuBit PQ flag enables that leaf version plus the initial MASS algorithms. Depth-zero P2MR trees stay anyone-can-spend as assigned in BIP 360. MerkleScript OP_CAT is a separate flag at leaf 0xc2.

### Feature inventory

Each feature occupies one bit of the QuBit bitfield. Bit numbers match Protocol Federalism bits 0-7. Every inventory bit (0-7) is independently configurable (TA/CA/AR). Mixed configurations are permitted. Compatibility across combinations is established by exhaustive test vectors in the Federalism and feature work, not by restating consensus here.

| Bit | Feature | Normative specification |
|-----|---------|-------------------------|
| 0 | BIP 54 Consensus Cleanup | BIP 54 |
| 1 | CTV HASH160 / ExtraData | working title [bip-ctv-hash160.md](bip-ctv-hash160.md) (resurrected [bitcoin/bips#1587](https://github.com/bitcoin/bips/pull/1587); this is not an amendment to assigned BIP 119) |
| 2 | BIP 348 CSFS | BIP 348 |
| 3 | PQ Suite | BIP 360, MerkleScript at P2MR leaf `0xc2`, MASS |
| 4 | BitBlend | working title bip-bitblend.md |
| 5 | BIPs 300/301 Drivechains | BIPs 300, 301 |
| 6 | RDPS | working title [bip-reduced-data-permanent.md](bip-reduced-data-permanent.md) (Reduced Data Permanent Soft Fork) |
| 7 | MerkleScript OP_CAT | BIP 347 at P2MR leaf `0xc2` |

Bit 1 cites the unnumbered CTV HASH160 / ExtraData working title. That working title resurrects [bitcoin/bips#1587](https://github.com/bitcoin/bips/pull/1587) as a separate BIP, an extension of CTV, not an amendment to assigned BIP 119.

Bit 3 enables leaf `0xc2` MerkleScript on P2MR plus the initial MASS algorithms.

Bit 4 cites the BitBlend working title [bip-bitblend.md](bip-bitblend.md).

Bit 6 cites the Reduced Data Permanent Soft Fork working title [bip-reduced-data-permanent.md](bip-reduced-data-permanent.md).

Bit 7 cites BIP 347 `OP_CAT` at P2MR leaf `0xc2`. Opcode number `0x7e` (BIP 347 / OP_SUCCESS126) becomes CAT at that leaf on P2MR when bit 7 is active. It does not turn on CAT for P2TR.

### Configuration knobs

Protocol Federalism specifies generic knobs `-pf`, `-pfAT`, and `-pfUR`, plus the hard/soft Activation Rejected choice, so the mechanism can outlive this inventory.

`-qubit`, `-qubitAT`, and `-qubitUR` are the QuBit names for those Federalism generic knobs. The bitfield is 0-255 (eight features, bits 0-7).

* `-qubit=0` selects Activation Rejected for every feature in this inventory.
* `-qubit=255` selects Threshold Activated at the configured threshold for every feature. If a Canary is defined for a feature, `-qubit=255` also enables Canary for that feature.

`-qubitAT` is the QuBit name for `-pfAT` (activation threshold percentage). `-qubitUR` is the QuBit name for `-pfUR` (a bitfield that takes precedence over `-qubit` for the corresponding features, supporting mixed UASF/URSF/MASF/MRSF configurations). Miners select template behavior via getblocktemplate; economic nodes select enforcement via local configuration.

Reasoning for each option should appear in the UI, documentation, and config help text. [Bitcoin Knobs](https://github.com/TABConf/bitcoinknobs) provides a model for a highly configurable node UI that can host these knobs.

### Canary Activation

PQ Canary Activation is defined (bit 3, the PQ suite). The canary construction and lock-in rule live in MASS and Protocol Federalism. This inventory only records that the PQ row has a defined canary.

For bits 0, 1, 2, 5, 6, and 7, Canary is left open for stakeholders to propose.

BitBlend (bit 4) has no pre-activation canary.

## Rationale

QuBit is an Informational packaging BIP so the inventory can name eight independently activated features without duplicating their consensus text. Putting Layer at Informational keeps this document from becoming a hidden ninth consensus spec. Operators still get one named bundle and one bitfield. Feature authors still own the rules.

The bitfield is already sized 0-255. Seven rows left bit 7 unused and understated the CAT work. Matching table order to bits 0-7, with MerkleScript OP_CAT last, keeps Federalism and QuBit on the same matrix. CAT occupies its own inventory bit because enabling concatenation at P2MR leaf `0xc2` is not the same decision as enabling MASS CHECKSIG-family opcodes, and because CAT must not turn on for P2TR. That pairing is one example of the general rule that every inventory bit (0-7) is independently configurable (TA/CA/AR).

A single PQ flag (bit 3) enables leaf `0xc2` MerkleScript. It avoids combinatorial activation bits for schemes that share the P2MR output type, that MerkleScript leaf, and the MASS type prefix. Depth-zero P2MR trees remain anyone-can-spend as assigned in BIP 360, so MerkleScript and MASS leaves are not a depth-zero story. `0xc0` does not gain MASS or CAT from these flags.

CTV HASH160 / ExtraData is a resurrected working title from [bitcoin/bips#1587](https://github.com/bitcoin/bips/pull/1587), not an amendment to assigned BIP 119. Citing [bip-ctv-hash160.md](bip-ctv-hash160.md) keeps QuBit aligned with that split: HASH160 20-byte, HASH160 + ExtraData 21-byte, and SHA256 + ExtraData 33-byte modes belong in the extension BIP.

RDPS is cited by working title [bip-reduced-data-permanent.md](bip-reduced-data-permanent.md) rather than as "BIP 110 v2", so this inventory does not invent a number or pretend an assigned BIP already holds the seven permanent reduced-data rules.

BitBlend stays in the matrix because the bit is reserved in the 0-255 field and operators already discuss the 2106 overflow as part of this bundle. Consensus rules for timestamp recovery live in the BitBlend working title [bip-bitblend.md](bip-bitblend.md). Specifying timestamp reinterpretation here would make this Informational document a consensus draft.

Federalism knobs are generic (`-pf*`) so a later inventory can reuse the mechanism. QuBit names (`-qubit*`) bind this eight-row matrix to the UI and config surface people already associate with the bundle. [Bitcoin Knobs](https://github.com/TABConf/bitcoinknobs) is the cited UI model, not a consensus dependency.

PQ Canary Activation is defined because the PQ suite has a concrete canary leaf construction. BitBlend has no pre-activation canary: overflow is the natural trigger. Other rows may grow canaries later without changing this bit assignment.

[libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc) is the library that supplies MASS algorithm sizes and primitives. Naming it in the QuBit definition keeps the packaging name tied to an implementation, while MASS remains the consensus specification for those algorithms.

The shared 2026-12-25 start and 2140-01-03-nearest timeout, and deferred lockinontimeout, are Federalism deployment parameters reused by this inventory. They are recorded here so the packaging is complete. They are not a substitute for the Federalism BIP.

## Backward Compatibility

This BIP introduces no consensus rules. Non-upgraded nodes are unaffected by this document. Compatibility of each activated feature is specified in that feature's BIP.

## Reference Implementation

Feature-level reference implementations exist and will be integrated into a common branch that exposes the Protocol Federalism knobs under the QuBit names:

* BIP 54: https://github.com/darosior/bitcoin/tree/bip54
* CTV HASH160 / ExtraData: working title [bip-ctv-hash160.md](bip-ctv-hash160.md) (resurrected [bitcoin/bips#1587](https://github.com/bitcoin/bips/pull/1587))
* BIP 348: https://github.com/bitcoin/bitcoin/pull/29270
* BIP 360 / P2MR: https://github.com/bitcoin/bips/tree/master/bip-0360/ref-impl/python
* MerkleScript and MASS: P2MR leaf `0xc2` plus [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc) (full script integration in progress)
* MerkleScript OP_CAT: BIP 347 at P2MR leaf `0xc2`
* Drivechains: https://github.com/LayerTwo-Labs/bip300301_enforcer
* RDPS: working title [bip-reduced-data-permanent.md](bip-reduced-data-permanent.md)
* Configuration UI model: https://github.com/TABConf/bitcoinknobs
* BitBlend: working title [bip-bitblend.md](bip-bitblend.md) (paper: https://bitblend2106.github.io/bitcoin/BitBlend2106.pdf)

## Open Questions

* Exact `nVersion` bit numbers for each feature (lowest free bits after csv bit 0 and segwit bit 1).
* Persistent re-deriving versus fresh canary outputs for the PQ suite.
* Exact Rejected-node acceptance wording once the test suite exists.
* Whether Canary constructions will be proposed for features other than the PQ suite.

## References

Protocol Federalism (activation mechanism and generic `-pf*` knobs), MerkleScript (P2MR script semantics at leaf `0xc2`), MASS (signature suite), [bip-ctv-hash160.md](bip-ctv-hash160.md), [bip-reduced-data-permanent.md](bip-reduced-data-permanent.md), [bip-bitblend.md](bip-bitblend.md).
BIP 8, BIP 54, BIP 300, BIP 301, BIP 347, BIP 348, BIP 360.
[Bitcoin Knobs](https://github.com/TABConf/bitcoinknobs), [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc), [BitBlend 2106 paper](https://bitblend2106.github.io/bitcoin/BitBlend2106.pdf).
