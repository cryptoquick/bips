```
  BIP: ?
  Layer: Consensus (soft fork)
  Title: HASH160 and Extra Data for CHECKTEMPLATEVERIFY
  Authors: Jeremy Rubin <j@rubin.io>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-3-Clause
  Requires: 119
```

## Abstract

This BIP extends assigned [BIP 119](https://github.com/bitcoin/bips/blob/master/bip-0119.mediawiki) `OP_CHECKTEMPLATEVERIFY` with three additional argument lengths:

* HASH160 20-byte
* HASH160 + ExtraData 21-byte
* SHA256 + ExtraData 33-byte

The 32-byte SHA256 template hash defined by BIP 119 is unchanged. These modes are enhancements for LN Symmetry constructions that use CTV and `OP_CHECKSIGFROMSTACK` (BIP 348). ExtraData lets those constructions include extra data in any CSFS without enabling `OP_CAT` or vectorized CSFS.

This working title resurrects Jeremy Rubin's closed draft from [bitcoin/bips#1587](https://github.com/bitcoin/bips/pull/1587) (closed 2025-03-21). The HASH160 and ExtraData consensus rules below are from that draft. This is a separate BIP, an extension of CTV, not an amendment to assigned BIP 119.

## Copyright

This document is licensed under the 3-clause BSD license.

## Motivation

LN Symmetry prefers scripts as small as possible. Allowing the use of HASH160 can allow users to reduce fees in exchange for a minor loss of security. A 20-byte HASH160 argument saves 12 bytes per script relative to BIP 119's 32-byte SHA256 argument.

LN Symmetry also sometimes requires additional committed data for data availability purposes. When using BIP 118 `SIGHASH_ANYPREVOUT`, this extra data can be (although, according to BIP 341 and BIP 342, should not be) placed in the Annex. CTV does not commit to the annex, so additional data can be committed to in an `OP_RETURN`. However, `OP_RETURN` outputs are inefficient: they require 8 bytes of value plus a few VarInts to encode sizes, and they use non-discounted blockspace. Committing extra values on the stack with CTV ExtraData avoids those overheads.

Jeremy Rubin's opening note on [bitcoin/bips#1587](https://github.com/bitcoin/bips/pull/1587) states the three modes and the LN Symmetry intent: ExtraData lets LN Symmetry include extra data in any CSFS without enabling `OP_CAT` or Vectorized CSFS.

## Specification

Assigned BIP 119 remains the base CHECKTEMPLATEVERIFY specification. After this soft fork, `OP_CHECKTEMPLATEVERIFY` still verifies a 32-byte argument exactly as BIP 119 specifies. The new behavior is gated on a separate script-verify flag (`script_verify_default_check_template_verify_hash_v2` in the pseudocode below) and on argument length.

Let `CTVHASH` be BIP 119's default check template hash for the current input (`get_default_check_template_hash`). Bitcoin `HASH160(x)` is `RIPEMD160(SHA256(x))`. Because `CTVHASH` is already a SHA256 digest of the template, the 20-byte mode compares the argument to `RIPEMD160(CTVHASH)`, which is `HASH160` of the template serialization.

### Modes

`OP_CHECKTEMPLATEVERIFY` always requires at least one stack argument. Behavior depends on `len(stack[-1])`:

1. **32-byte (BIP 119).** Compare `stack[-1]` to `CTVHASH`. No ExtraData. This is assigned BIP 119 and is not one of the three new modes.
2. **HASH160 20-byte.** Compare `stack[-1]` to `RIPEMD160(CTVHASH)`. No ExtraData. No trailing flag byte.
3. **HASH160 + ExtraData 21-byte.** Requires at least two stack arguments. The last byte of `stack[-1]` is a flag and must be `0x00` or the opcode remains a NOP (upgradeable). Compare `stack[-1][:-1]` (20 bytes) to `RIPEMD160(SHA256(CTVHASH || SHA256(stack[-2])))`.
4. **SHA256 + ExtraData 33-byte.** Requires at least two stack arguments. The last byte of `stack[-1]` is a flag and must be `0x00` or the opcode remains a NOP (upgradeable). Compare `stack[-1][:-1]` (32 bytes) to `SHA256(CTVHASH || SHA256(stack[-2]))`.

Other argument lengths remain NOP so a future upgrade can add semantics. Nodes that set `script_verify_discourage_upgradable_nops` fail those other lengths, and also fail 20/21/33-byte arguments when the v2 flag is not set (or when a 21-byte or 33-byte flag byte is not zero).

No additional DoS protection or caching is required. The hashing overhead of the new modes is similar to a regular `OP_SHA256` or `OP_HASH160`.

The code below is the main logic for verifying CHECKTEMPLATEVERIFY, described in pythonic pseudocode, with these modifications. It is the specification from [bitcoin/bips#1587](https://github.com/bitcoin/bips/pull/1587) at commit `144d6179d6c2ff7145c9719c2e5db5f7a385a4dd`. The canonical specification for the semantics of `OP_CHECKTEMPLATEVERIFY` as implemented in C++ in the context of Bitcoin Core can be seen in the reference implementation (TODO).

The execution of the opcode is as follows:

```python
def execute_bip_119_v2(self):
    # Before soft-fork activation / failed activation
    # continue to treat as NOP4
    if not self.flags.script_verify_default_check_template_verify_hash:
        # Potentially set for node-local policy to discourage premature use
        if self.flags.script_verify_discourage_upgradable_nops:
            return self.errors_with(errors.script_err_discourage_upgradable_nops)
        return self.return_as_nop()

    # CTV always requires at least one stack argument
    if len(self.stack) < 1:
        return self.errors_with(errors.script_err_invalid_stack_operation)

    # CTV only verifies the hash against a 32 byte argument
    if len(self.stack[-1]) == 32:
        # Ensure the precomputed data required for anti-DoS is available,
        # or cache it on first use
        if self.context.precomputed_ctv_data == None:
            self.context.precomputed_ctv_data = self.context.tx.get_default_check_template_precomputed_data()

        # If the hashes do not match, return error
        if stack[-1] != self.context.tx.get_default_check_template_hash(self.context.nIn, self.context.precomputed_ctv_data):
            return self.errors_with(errors.script_err_template_mismatch)

        return self.return_as_nop()

    # verifies the hash against a 20 byte argument
    if len(self.stack[-1]) == 20:

        # Before soft-fork activation / failed activation
        # continue to treat as NOP4
        if not self.flags.script_verify_default_check_template_verify_hash_v2:
            # Potentially set for node-local policy to discourage premature use
            if self.flags.script_verify_discourage_upgradable_nops:
                return self.errors_with(errors.script_err_discourage_upgradable_nops)
            return self.return_as_nop()


        # Ensure the precomputed data required for anti-DoS is available,
        # or cache it on first use
        if self.context.precomputed_ctv_data == None:
            self.context.precomputed_ctv_data = self.context.tx.get_default_check_template_precomputed_data()

        # If the hashes do not match, return error
        if stack[-1] != ripemd(self.context.tx.get_default_check_template_hash(self.context.nIn, self.context.precomputed_ctv_data)):
            return self.errors_with(errors.script_err_template_mismatch)

        return self.return_as_nop()

    # verifies the hash against a 21 byte argument and extra data
    if len(self.stack[-1]) == 21:
        # CTV+data always requires at least two stack argument
        if len(self.stack) < 2:
            return self.errors_with(errors.script_err_invalid_stack_operation)

        # Before soft-fork activation / failed activation
        # continue to treat as NOP4
        if not self.flags.script_verify_default_check_template_verify_hash_v2 or self.stack[-1][-1] != 0:
            # Potentially set for node-local policy to discourage premature use
            if self.flags.script_verify_discourage_upgradable_nops:
                return self.errors_with(errors.script_err_discourage_upgradable_nops)
            return self.return_as_nop()


        # Ensure the precomputed data required for anti-DoS is available,
        # or cache it on first use
        if self.context.precomputed_ctv_data == None:
            self.context.precomputed_ctv_data = self.context.tx.get_default_check_template_precomputed_data()

        # If the hashes do not match, return error
        if stack[-1][:-1] != ripemd(sha256(self.context.tx.get_default_check_template_hash(self.context.nIn, self.context.precomputed_ctv_data) + sha256(stack[-2]))):
            return self.errors_with(errors.script_err_template_mismatch)

        return self.return_as_nop()

    # verifies the hash against a 33 byte argument and extra data
    if len(self.stack[-1]) == 33:
        # CTV+data always requires at least two stack argument
        if len(self.stack) < 2:
            return self.errors_with(errors.script_err_invalid_stack_operation)

        # Before soft-fork activation / failed activation
        # continue to treat as NOP4
        if not self.flags.script_verify_default_check_template_verify_hash_v2 or self.stack[-1][-1] != 0:
            # Potentially set for node-local policy to discourage premature use
            if self.flags.script_verify_discourage_upgradable_nops:
                return self.errors_with(errors.script_err_discourage_upgradable_nops)
            return self.return_as_nop()


        # Ensure the precomputed data required for anti-DoS is available,
        # or cache it on first use
        if self.context.precomputed_ctv_data == None:
            self.context.precomputed_ctv_data = self.context.tx.get_default_check_template_precomputed_data()

        # If the hashes do not match, return error
        if stack[-1][:-1] != sha256(self.context.tx.get_default_check_template_hash(self.context.nIn, self.context.precomputed_ctv_data) + sha256(stack[-2])):
            return self.errors_with(errors.script_err_template_mismatch)

        return self.return_as_nop()

    # future upgrade can add semantics for this opcode with different length args
    # so discourage use when applicable
    if self.flags.script_verify_discourage_upgradable_nops:
        return self.errors_with(errors.script_err_discourage_upgradable_nops)
    else:
        return self.return_as_nop()
```

## Rationale

### Separate BIP, not an amendment to BIP 119

Jeremy Rubin wrote on [bitcoin/bips#1587](https://github.com/bitcoin/bips/pull/1587#issuecomment-2111094645) (2024-05-14) that this work is not intended to be part of BIP 119. It is an extension, and it is controversial among other options for accomplishing similar tasks (vector commitment, CSFS over multiple stack items, or `OP_CAT`). Luke Dashjr retitled the PR from "119.2 Draft..." to "Draft for Extra Data / HASH160 Support". This document follows that split: `Requires: 119`, not `Replaces: 119`, and it does not amend assigned BIP 119.

### HASH160 20-byte

HASH160 is appropriate for many protocols that can accept a 160-bit commitment in exchange for 12 fewer script bytes. Brandon Black ([@reardencode](https://github.com/reardencode)) commented on the PR that he is a big fan of the HASH160 support for that reason.

The 20-byte comparison is `RIPEMD160(CTVHASH)`. That is HASH160 of the BIP 119 template serialization, not a second SHA256 over the 32-byte digest.

### ExtraData and CSFS

The 21-byte and 33-byte modes commit to a second stack item by hashing it into the compared digest. Brandon Black was less of a fan of concatenating another stack item while performing CHECKTEMPLATEVERIFY, noting that other BIP 119 extension proposals (TemplateKey, TXHASH) might use the 33rd byte differently.

Keagan McClelland ([@ProofOfKeags](https://github.com/ProofOfKeags)) asked why the extra byte allows ExtraData to be committed, because the extra byte appeared only to force a second stack element. Jeremy Rubin's reply (collected here as Murch requested on the PR) is:

> this equation might help:
> `Sha256(CTVHASH(TX) || sha256(stack[-2])) == stack[-1][0:32]`
> more or less, check that the 32 bytes on the back of the stack match if you took the CTV hash and hashed it with some extra data.
>
> The point is to enable signing `stack[-1][0:32]` with CSFS, which then also covers the extra data, allowing you to stuff arbitrary extra data into the witness.

That is the 33-byte SHA256 + ExtraData mode. The 21-byte mode is the same commitment with HASH160 of that inner SHA256. The trailing `0x00` flag is not itself the extra data. It is a version byte with no bits set, so nonzero flags can define later ExtraData encodings without taking a new opcode.

Signing the 32-byte (or 20-byte) compared digest with CSFS therefore covers both the transaction template and the extra witness data. That is how ExtraData lets LN Symmetry include extra data in CSFS without enabling `OP_CAT`.

### Alternatives

Should `OP_CAT` be added to Bitcoin, one would be able to use script fragments that sign the CTV hash concatenated with the extra data, which would be equivalent to this.

Should CSFS sign an arbitrary number of stack elements as a vector commitment, this would also be equivalent.

This BIP could be pared down to just provide the 20-byte version for efficiency.

## Backward Compatibility

This is a soft fork. Until the v2 script-verify flag is active, 20-byte, 21-byte, and 33-byte arguments continue to be treated as NOP4 (or fail under `script_verify_discourage_upgradable_nops`), matching BIP 119's treatment of non-32-byte arguments.

The 32-byte path keeps assigned BIP 119 semantics. Nodes that implement BIP 119 and not this BIP still verify 32-byte CTV hashes and still treat other lengths as NOP4.

21-byte and 33-byte arguments whose trailing flag is not zero remain NOP after this BIP, so later flag values can be assigned without a new opcode.

Scripts that already use BIP 119 32-byte CTV do not need to change. New HASH160 and ExtraData scripts are unspendable on non-upgraded nodes in the same way other post-activation CTV scripts are: upgraded miners and nodes enforce the new hashes; non-upgraded nodes see a NOP.

## Deployment

N/A.

## Reference Implementation

A reference implementation and tests are pending after conceptual agreement. The resurrected specification text is Jeremy Rubin's `bip-0119.2.mediawiki` from [bitcoin/bips#1587](https://github.com/bitcoin/bips/pull/1587), commits `44f09989a43848736cc4c58fa7b7a6107af47305` and `144d6179d6c2ff7145c9719c2e5db5f7a385a4dd`.
