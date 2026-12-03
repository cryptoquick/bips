```
  BIP: ?
  Layer: Consensus (hard fork)
  Title: BitBlend
  Authors: Hunter Beast <hunter@surmount.systems>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-3-Clause
  Requires: 8
```

## Abstract

BitBlend reinterprets the 32-bit nTime field of a block header as the low 32 bits of a 64-bit Unix timestamp. Overflow is detected when the zero-extended nTime is less than half the median time past of the prior eleven blocks. On detection the high 32 bits of that median are blended with the new low 32 bits and 2^32 is added. The recovered 64-bit value is used for all subsequent consensus calculations. The wire format remains 32-bit. Absolute timestamp locks expire by construction after the first wrap. Non-upgraded nodes halt at the overflow; upgraded nodes continue on a single chain.

## Copyright

This BIP is licensed under the BSD 3-clause license.

## Motivation

The nTime field is an unsigned 32-bit integer of seconds since the Unix epoch. It saturates at 2^32-1 (2106-02-07 06:28:15 UTC). After that point the existing rules (nTime greater than the median time past of the prior eleven blocks, and not more than two hours in the future) cannot be satisfied. The chain would stop.

Expanding the header field itself would break the 80-byte header contract and every non-upgraded node at the same moment. BitBlend leaves the header and the wire format unchanged. Nodes may upgrade at any time before the overflow. At the overflow only upgraded nodes continue. The same rule handles every subsequent 32-bit wrap approximately every 136 years without an epoch counter.

## Specification

### Recovery Function

Let nTime be the uint32 value from the block header. Let MTP be the median of the already-recovered 64-bit times of the previous eleven blocks (or the raw 32-bit values while every prior time remains below 2^32).

The recovered time is defined by:

```
uint64_t InterpretTime(uint32_t nTime, uint64_t mtp) {
    uint64_t padded = (uint64_t)nTime;
    if (padded < mtp / 2) {                 // integer division
        uint64_t blended = (mtp & 0xFFFFFFFF00000000ULL) | nTime;
        return blended + 0x100000000ULL;
    }
    return padded;
}
```

The half-MTP test is the overflow detector. The blend copies the high 32 bits of the prior median and ORs in the newly observed low 32 bits, then advances one full 2^32 cycle. The result is continuous with prior recovered times.

After recovery the block is validated with the normal rules applied to the 64-bit value:

* recovered_time > MTP of the prior eleven recovered times,
* recovered_time ≤ node adjusted time + 2 hours,
* recovered_time is used for difficulty-adjustment timespan calculation,
* recovered_time is used for relative locktime preliminary checks ([BIP 68](bip-0068.mediawiki) / [BIP 112](bip-0112.mediawiki)).

The same function is applied on every subsequent wrap.

### Wire Format and Mining

All P2P serialization of headers continues to use a 32-bit nTime. Miners write only the low 32 bits of their intended timestamp into the template. After the first overflow the field contains solely the low 32 bits of the recovered time.

### Script and Locktime

The script interpreter remains 32-bit. Absolute timestamp locks (nLockTime ≥ 500000000 and OP_CHECKLOCKTIMEVERIFY) become permanently unsatisfiable once MTP exceeds 2^32-1 and expire by construction. Absolute and relative height locks are unaffected. Relative time locks continue because their preliminary validation uses the recovered 64-bit times.

### Activation

When this feature is packaged under the [QuBit](bip-qubit.md) deployment it is activated by the [Protocol Federalism](bip-protocol-federalism.md) mechanism. No pre-activation canary is defined; the overflow event itself is the natural trigger. A node that has selected Activation Rejected for BitBlend behaves as a non-upgraded node and stops accepting blocks after the wrap.

## Rationale

The half-MTP detector is local and does not require a hard-coded height or an epoch table. Blending against the immediately preceding median produces a unique continuous value for any given MTP and nTime pair. Keeping the wire format unchanged means the transition is invisible until the moment non-upgraded nodes can no longer accept blocks. At that moment there is only one continuing chain.

Absolute timestamp locks cannot express a time past 2106 with a 32-bit field today. Allowing them to expire avoids a larger change to the script engine. Height locks and relative locks already cover the practical cases.

## Backward Compatibility

Before the first wrap the recovery function is the identity; upgraded and non-upgraded nodes agree. At the wrap the rule relaxes the pure 32-bit interpretation of "nTime greater than MTP": a wrapped value that would previously have been invalid becomes valid under the recovered 64-bit reading. This is technically a hard-fork event at the transition. Non-upgraded nodes simply halt. Upgraded nodes continue. There is no permanent split with two live tips.

## Reference Implementation

None yet. The recovery function above is the normative specification. The original design paper is <https://bitblend2106.github.io/bitcoin/BitBlend2106.pdf>. Integration into a branch that already exposes the Protocol Federalism knobs is planned.

## Open Questions

* Edge cases when the prior eleven blocks straddle a wrap boundary.
* Exact interaction of the two-hour future-time rule once times are 64-bit.
* Difficulty-adjustment windows that cross a wrap.
* Storage policy (recompute versus persist recovered times).

## References

[BIP 8](bip-0008.mediawiki), [BIP 68](bip-0068.mediawiki), [BIP 112](bip-0112.mediawiki), [BIP 65](bip-0065.mediawiki), [BIP 113](bip-0113.mediawiki).

Related documents: [QuBit](bip-qubit.md) (omnibus packaging), [Protocol Federalism](bip-protocol-federalism.md) (activation mechanism).

Original proposal: BitBlend: A Non-Disruptive Solution to the Bitcoin 2106 Timestamp Overflow, 10 January 2024, <https://bitblend2106.github.io/bitcoin/BitBlend2106.pdf>.
