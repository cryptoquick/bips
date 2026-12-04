```
  BIP: ?
  Layer: Informational
  Title: Protocol Federalism
  Authors: Hunter Beast <hunter@surmount.systems>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-3-Clause
  Requires: 8
```

## Abstract

Protocol Federalism is an Informational activation mechanism for independently configurable soft forks. It does not define consensus rules. Consensus rules live in the feature BIPs. Each feature is independently configurable by a node operator as Threshold Activated (TA), Canary Activated (CA), or Activation Rejected (AR). Signaling uses BIP 8 version bits, one bit per feature. Canary activation is a shortcut on the same bit, confirmed to a depth of 100 blocks on the current best chain. Mixed configurations are permitted provided every combination of enforced restriction features remains a pure soft-fork restriction relative to the base rules. Compatibility is established by exhaustive test vectors covering all activation combinations, not by a static matrix. The QuBit BIP is the current omnibus packaging that uses this mechanism for a specific inventory. This document specifies generic knobs so the mechanism can outlive that inventory.

## Copyright

This BIP is licensed under the BSD 3-clause license.

## Motivation

The QuBit BIP is the current omnibus packaging that uses this mechanism for a specific set of features. A single omnibus soft fork reduces coordination overhead, but operators have different risk tolerances and priorities. Protocol Federalism lets a node enforce only the features it chooses while remaining on the same chain tip as long as the activated rules are restrictions.

The mechanism does not require a split. Hard Activation Rejected is a local choice to leave an activating network. Temporary orphans during an early Canary window are accepted.

The configuration surface is intended for both template-producing nodes (via getblocktemplate) and economic nodes. A client can therefore act as a miner-activated soft fork (MASF), miner-rejected soft fork (MRSF), user-activated soft fork (UASF), or user-rejected soft fork (URSF) depending on how the knobs are set.

## Specification

### Layer and scope

This BIP is Informational. Protocol Federalism is the activation mechanism. Consensus rules live in the feature BIPs. Implementations MUST NOT treat this document as a source of script, validation, or output-type rules.

BIP 360 defines Pay-to-Merkle-Root outputs as SegWit version 2. Assigned script-path execution at leaf 0xc0 is Tapscript (BIP 342), on P2TR and on P2MR. MerkleScript is leaf version 0xc2 on P2MR, with MASS CHECKSIG-family opcodes. The QuBit PQ flag enables that leaf version plus the initial MASS algorithms. Depth-zero P2MR trees stay anyone-can-spend as assigned in BIP 360. MerkleScript OP_CAT is a separate flag at leaf 0xc2.

### Signaling

Signaling uses BIP 8. Each feature has its own BIP 8 version bit, its own Threshold Activated / Canary Activated / Activation Rejected choice, and its own configuration bits. Shared start height is the first retarget boundary on or after 2026-12-25. Shared timeout is the retarget boundary nearest 2140-01-03. Each feature is tallied independently over 2016-block periods. Default threshold is 80 percent (configurable via `-pfAT`). Default lockinontimeout is false. Because the timeout is 2140, the LOT parameter can be left at its default; the long window makes forced lock-in in the final period a distant concern that can be revisited later.

Exact `nVersion` bit numbers stay an Open Question: the lowest free bits after csv bit 0 and segwit bit 1. The `-pf` / `-qubit` config bits 0 through 7 in this document are not those `nVersion` bits. Config bit N selects feature N in the activation matrix. The on-chain BIP 8 bit for that feature is assigned separately once editors and implementations pick unused `nVersion` positions.

### Activation Modes

* Threshold Activated (TA): Locks in after one 2016-block period meeting the configured threshold.
* Canary Activated (CA): Once a defined on-chain canary is observed and confirmed to a depth of 100 blocks on the current best chain, nodes that selected CA lock the feature in. The canary need not appear in a signaling block. The 100-block depth matches coinbase maturity: a reward created in block N first becomes spendable in block N+100. The same window gives a Canary-activated minority time to observe the economic response. Canary lock-in follows the current best chain at depth 100. A reorg that removes that block drops Canary lock-in. Older canary outputs stay spendable as separate bounties. CA assumes the feature also supports threshold signaling.
* Activation Rejected (AR): The node does not enforce the feature unless hard AR is set as described below.

### Activation Rejected: hard or soft

Rejection is hard or soft, as node-operator configuration. Help text for that knob: if a rejected option is activated through threshold or canary, do you want your node to reject those blocks, effectively forking you off that network?

* Soft AR: stay on the activating chain without enforcing that feature.
* Hard AR: reject those blocks and leave that network.

Soft AR is the default. Hard AR is a local choice to leave. The mechanism does not require a split.

Restriction features use that hard/soft AR choice. BitBlend (bit 4) is different. A node that selects Activation Rejected for BitBlend behaves as a non-upgraded node and stops accepting blocks after the wrap. That is a different operator choice than AR for a restriction feature.

### Configuration Knobs

This BIP specifies generic knobs so the mechanism can outlive this QuBit inventory. The generic names are `-pf`, `-pfAT`, and `-pfUR`, plus the hard/soft AR choice. QuBit may alias these as `-qubit`, `-qubitAT`, and `-qubitUR`. This file specifies the generic names. Bitcoin Knobs (<https://github.com/TABConf/bitcoinknobs>) provides a model for a highly configurable node UI that can host these knobs.

The primary configuration is a bitfield integer named `-pf` (0-255 for the initial eight features). Bit N of `-pf` corresponds to feature N in the activation matrix.

* `-pf=0` sets Activation Rejected for every feature.
* `-pf=255` sets Threshold Activated at the default 80 percent threshold for every feature. If a Canary is defined for a feature, `-pf=255` also enables Canary for that feature.

`-pfAT` sets the activation threshold percentage (default 80).

`-pfUR` is a bitfield that takes precedence over the `-pf` setting for the corresponding features. It allows a node to force Activation Rejected on selected features regardless of the main bitfield. This supports mixed UASF/URSF/MASF/MRSF configurations. Miners select template behavior via getblocktemplate RPC; economic nodes select enforcement via their local configuration.

When a restriction feature is Activation Rejected, the operator also chooses hard AR or soft AR for that feature. Reasoning for each option should appear in the UI, documentation, and config help text, including the hard/soft AR help text above. BitBlend (bit 4) uses the BitBlend-specific AR help text above instead of that restriction-feature hard/soft choice.

Every inventory bit (0-7) is independently configurable (TA/CA/AR). Mixed configurations are permitted. Setting or clearing any bit does not set or clear any other bit. One example: a node can accept P2MR MASS spends without concatenation, or enable CAT without the rest of the PQ suite.

### Activation Matrix

Table order matches `-pf` / `-qubit` bits 0 through 7.

| Bit | Feature | Normative specification | TA | CA | AR |
|-----|---------|-------------------------|----|----|----|
| 0 | BIP 54 Consensus Cleanup | BIP 54 | Yes | Open | Yes |
| 1 | CTV HASH160 / ExtraData | working title from [bitcoin/bips#1587](https://github.com/bitcoin/bips/pull/1587) | Yes | Open | Yes |
| 2 | BIP 348 CSFS | BIP 348 | Yes | Open | Yes |
| 3 | PQ Suite | BIP 360, MerkleScript at leaf `0xc2`, MASS | Yes | Yes | Yes |
| 4 | BitBlend | working title bip-bitblend.md | Yes | No | Yes |
| 5 | BIPs 300/301 Drivechains | BIPs 300, 301 | Yes | Open | Yes |
| 6 | RDPS | working title Reduced Data Permanent Soft Fork | Yes | Open | Yes |
| 7 | MerkleScript OP_CAT | BIP 347 at P2MR leaf `0xc2` | Yes | Open | Yes |

Notes per row:

* Bit 0: Pure restriction. A canary is not proposed. Stakeholders may define one.
* Bit 1: Working title from bitcoin/bips#1587. That draft is a separate BIP, an extension of CTV, not an amendment to assigned BIP 119. A canary is not proposed. Stakeholders may define one.
* Bit 2: A canary is not proposed. Stakeholders may define one.
* Bit 3: A single PQ flag activates P2MR together with MerkleScript at leaf `0xc2` and the full MASS suite. Canary Activation is defined for this suite. The canary is the leaf commitment specified in MASS.
* Bit 4: Overflow is the event. No pre-activation canary. Consensus rules live in working title bip-bitblend.md. Cite the paper ([BitBlend 2106](https://bitblend2106.github.io/bitcoin/BitBlend2106.pdf)). A node that selects Activation Rejected for BitBlend behaves as a non-upgraded node and stops accepting blocks after the wrap. That is a different operator choice than AR for a restriction feature.
* Bit 5: A canary is not proposed. Stakeholders may define one.
* Bit 6: A canary is not proposed. Stakeholders may define one. Consensus rules live in the RDPS feature BIP.
* Bit 7: MerkleScript OP_CAT. Opcode `0x7e` (BIP 347 / OP_SUCCESS126) becomes CAT at leaf `0xc2` on P2MR when this flag is active. This flag does not turn on CAT for P2TR. When the flag is inactive, `0x7e` stays BIP 342 OP_SUCCESS, except that RDPS makes OP_SUCCESS illegal even unexecuted if RDPS is active.

Every inventory bit (0-7) is independently configurable (TA/CA/AR). Each feature has its own BIP 8 version bit, its own TA/CA/AR, and its own config bits. Mixed configurations are permitted. Exact `nVersion` bit numbers stay an Open Question (lowest free after csv bit 0 and segwit bit 1).

Confirmation depth for any Canary is 100 blocks on the current best chain.

Compatibility is proven by test vectors that exercise every feature with and without every other feature. A client implementing Protocol Federalism must not accept a state in which one feature's activation rules conflict with another's.

### Canary lock-in and reorgs

Canary lock-in follows the current best chain at depth 100. A reorg that removes that block drops Canary lock-in. A node MUST NOT keep Canary lock-in after a reorg removes the canary spend from the best chain. If a later best chain again presents a qualifying canary at depth 100, CA nodes MAY lock in again on that chain. Older canary outputs stay spendable as separate bounties. Red teams work the earliest remaining canary first.

### Soft-Fork Safety

Every valid combination of activated restriction features (TA, CA, and Soft AR) must be a pure restriction relative to the base rules. Temporary divergence (Canary nodes enforcing earlier than Threshold nodes) is permitted. The mechanism does not require a permanent split. Hard AR is a local choice to reject activating blocks and leave that network. BitBlend is not a restriction feature; Activation Rejected for BitBlend is the halt-at-wrap behavior specified above.

## Rationale

Protocol Federalism is Informational because it is a deployment mechanism, not a consensus change. Script semantics, output types, and validation rules belong in the feature BIPs (BIP 54, the CTV HASH160 / ExtraData working title, BIP 348, BIP 360, MerkleScript, MASS, the BitBlend working title bip-bitblend.md, BIPs 300/301, RDPS, and BIP 347 at P2MR leaf `0xc2`). Keeping those rules out of this document lets the same knobs govern a later inventory without rewriting consensus text.

The generic names `-pf`, `-pfAT`, and `-pfUR` exist so this mechanism can outlive the present QuBit inventory. QuBit may alias the same bitfields as `-qubit`, `-qubitAT`, and `-qubitUR`. Implementations that only ship QuBit can expose the alias. Implementations that reuse Protocol Federalism for a different set of features should keep the generic names. Bitcoin Knobs (<https://github.com/TABConf/bitcoinknobs>) is the UI model: operators should see why each bit exists, not only the integer value.

Eight independent features need eight independent flags. Every inventory bit (0-7) is independently configurable (TA/CA/AR). Mixed configurations are permitted. The matrix currently occupying `-pf` bits 0-7 is the QuBit inventory, including MerkleScript OP_CAT as bit 7. CAT occupies its own inventory bit because enabling concatenation at leaf `0xc2` is not the same decision as enabling MASS algorithms and MerkleScript at that leaf. One example of the general rule: a node can accept P2MR MASS spends without concatenation, or enable CAT without the rest of the PQ suite. The PQ suite remains a single flag because those signature schemes share the P2MR output type and MerkleScript environment; activating those schemes independently would create unnecessary combinatorial complexity.

Each feature has its own BIP 8 `nVersion` bit so signaling, lock-in, and failure are tallied independently. Config bits on `-pf` and `-pfUR` are a local UI and are not a substitute for those on-chain bits. Exact `nVersion` positions stay an Open Question so this draft does not collide with csv bit 0, segwit bit 1, or any later assignment.

Canary lock-in follows the current best chain at depth 100 because a canary that is no longer in the best chain is not an economic event on that chain. The previous wording that kept lock-in after a reorg removed the canary spend would have enforced a feature on the basis of discarded history. Dropping lock-in when the canary block leaves the best chain matches how other best-chain state is treated. Older canary outputs remain bounties so work already done against an earlier output is not erased; they are just not the lock-in signal unless they again sit at depth 100 on the best chain.

Activation Rejected is hard or soft for restriction features so an operator can stay on an activating chain without enforcing a feature (soft AR) or can refuse those blocks and leave (hard AR). The help text states the consequence in ordinary language: if a rejected option is activated through threshold or canary, do you want your node to reject those blocks, effectively forking you off that network? Earlier drafts forbade permanent splits as if the mechanism itself required one chain. That overstated the protocol. The mechanism does not require a split. Hard AR is a local choice to leave. A node that selects Activation Rejected for BitBlend behaves as a non-upgraded node and stops accepting blocks after the wrap. That is a different operator choice than AR for a restriction feature.

The 100-block Canary depth aligns the shortcut with coinbase maturity and with the depth at which user-activated soft forks have historically been regarded as economically settled. Default lockinontimeout remains false because the shared timeout is 2140. An 80 percent default threshold is a starting point via `-pfAT`, not a claim that 80 percent is the only legitimate supermajority.

The configuration surface covers both template-producing nodes and economic nodes so the same bitfields can express MASF, MRSF, UASF, and URSF. Exhaustive test vectors, not a static compatibility matrix, are how mixed configurations are shown to remain pure restrictions.

## Backward Compatibility

This BIP is Informational and does not change consensus rules by itself. Restriction feature BIPs that activate through this mechanism are intended as soft-fork restrictions. Non-upgraded nodes continue to accept blocks produced under any combination of Threshold Activated, Canary Activated, and Soft AR restriction features. Hard AR is a local choice to reject activating blocks and is not required of other nodes. A node that selects Activation Rejected for BitBlend behaves as a non-upgraded node and stops accepting blocks after the wrap. That is a different operator choice than AR for a restriction feature.

## Reference Implementation

None yet for the Protocol Federalism knobs themselves. Reference implementations for the individual features exist or are in progress and will be pulled into a common branch:

* BIP 54: Bitcoin Core PR #35793 (regtest-only), Bitcoin Inquisition (active on signet).
* CTV HASH160 / ExtraData: working title from bitcoin/bips#1587. Assigned BIP 119 CTV: Bitcoin Core PR #21702, Bitcoin Inquisition.
* BIP 348 CSFS: Bitcoin Core PR #29270, Bitcoin Inquisition.
* BIP 360 P2MR: Python reference implementation and test vectors in the bitcoin/bips repository (bip-0360/ref-impl).
* MerkleScript and MASS: under active development by the author; cryptographic primitives in [libbitcoinpqc](https://github.com/cryptoquick/libbitcoinpqc).
* BitBlend: working title bip-bitblend.md. Paper: <https://bitblend2106.github.io/bitcoin/BitBlend2106.pdf>. No public node implementation located.
* BIPs 300/301 Drivechains: drivechain-project/mainchain and the eCash (ECX) mainnet activation.
* RDPS: working title Reduced Data Permanent Soft Fork. Earlier reduced-data work: Bitcoin Knots / dathonohm:uasf-modified-bip9 branch.
* MerkleScript OP_CAT: BIP 347. This feature's flag applies CAT only at P2MR leaf `0xc2`.

Bitcoin Knobs (<https://github.com/TABConf/bitcoinknobs>) provides a model for the configuration UI.

## Open Questions

* Exact `nVersion` bit numbers for each feature (lowest free bits after csv bit 0 and segwit bit 1).
* Whether a persistent re-deriving P2MR canary output or a fresh output each difficulty period is preferred.

## References

QuBit (omnibus packaging that uses this mechanism), MerkleScript, MASS, RDPS, CTV HASH160 / ExtraData, BitBlend (working title bip-bitblend.md).
BIP 8, BIP 54, BIP 300, BIP 301, BIP 347, BIP 348, BIP 360.
Bitcoin Knobs (<https://github.com/TABConf/bitcoinknobs>).
bitcoin/bips#1587.
BitBlend 2106 paper (<https://bitblend2106.github.io/bitcoin/BitBlend2106.pdf>).
