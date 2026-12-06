#!/usr/bin/env python3
# Reference verifier and test vector generator for post quantum signature
# spends on a Pay to Merkle Root (BIP 360) leaf.
#
# This drives the real libbitcoinpqc crypto through its public C API and
# implements the full leaf mechanism around it:
#   leaf commitment   commit = HASH256(public_key)          (SHA-256 double)
#   witness           pubkey || signature on the input stack
#   signed message    DOMAIN || sighash32                   (domain separation)
#
# It then exercises accept and every reject path so the binding of pubkey,
# message and domain is proven, not asserted. Exit code is non zero on any
# mismatch, so this doubles as a conformance gate.

import ctypes as C
import hashlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
# dylib built from the libbitcoinpqc clone
# Point LBPQC_DYLIB at a built libbitcoinpqc shared library, or place one next
# to this file. Build libbitcoinpqc with BUILD_TESTS and use build/lib.
DYLIB = os.environ.get("LBPQC_DYLIB", os.path.join(HERE, "libbitcoinpqc.dylib"))

ML_DSA_44 = 1
SLH_DSA_128S = 2
OK = 0
ERR_BAD_SIGNATURE = -3

ALGO_NAME = {ML_DSA_44: "ML-DSA-44", SLH_DSA_128S: "SLH-DSA-SHA2-128s"}


class Keypair(C.Structure):
    _fields_ = [
        ("algorithm", C.c_int),
        ("public_key", C.c_void_p),
        ("secret_key", C.c_void_p),
        ("public_key_size", C.c_size_t),
        ("secret_key_size", C.c_size_t),
    ]


class Signature(C.Structure):
    _fields_ = [
        ("algorithm", C.c_int),
        ("signature", C.c_void_p),
        ("signature_size", C.c_size_t),
    ]


lib = C.CDLL(DYLIB)
lib.bitcoin_pqc_public_key_size.restype = C.c_size_t
lib.bitcoin_pqc_signature_size.restype = C.c_size_t
lib.bitcoin_pqc_keygen.restype = C.c_int
lib.bitcoin_pqc_sign.restype = C.c_int
lib.bitcoin_pqc_verify.restype = C.c_int


def hash256(b: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(b).digest()).digest()


def keygen(algo: int, seed: bytes):
    # expand a fixed seed to >= 128 bytes so vectors are reproducible
    rnd = b""
    ctr = 0
    while len(rnd) < 128:
        rnd += hashlib.sha256(seed + ctr.to_bytes(4, "big")).digest()
        ctr += 1
    rnd = rnd[:128]
    kp = Keypair()
    rc = lib.bitcoin_pqc_keygen(algo, C.byref(kp), rnd, len(rnd))
    assert rc == OK, f"keygen rc={rc}"
    pk = C.string_at(kp.public_key, kp.public_key_size)
    sk = C.string_at(kp.secret_key, kp.secret_key_size)
    lib.bitcoin_pqc_keypair_free(C.byref(kp))
    return pk, sk


def sign(algo: int, sk: bytes, msg: bytes) -> bytes:
    sig = Signature()
    rc = lib.bitcoin_pqc_sign(algo, sk, len(sk), msg, len(msg), C.byref(sig))
    assert rc == OK, f"sign rc={rc}"
    out = C.string_at(sig.signature, sig.signature_size)
    lib.bitcoin_pqc_signature_free(C.byref(sig))
    return out


def pqc_verify(algo: int, pk: bytes, msg: bytes, sig: bytes) -> int:
    return lib.bitcoin_pqc_verify(algo, pk, len(pk), msg, len(msg), sig, len(sig))


# ---- the leaf level reference verifier ------------------------------------
# A spend presents (pubkey || signature) in the witness. The leaf script has
# already pushed the 32 byte commitment HASH256(expected_pubkey). The verifier
# checks the commitment first, then the signature over the canonical message.

def leaf_verify(algo: int, commitment: bytes, witness_item: bytes, pk_size: int,
                message: bytes) -> bool:
    if len(witness_item) <= pk_size:
        return False
    pk = witness_item[:pk_size]
    sig = witness_item[pk_size:]
    if hash256(pk) != commitment:          # commitment binding
        return False
    return pqc_verify(algo, pk, message, sig) == OK


# canonical signed message: a fixed domain tag then a 32 byte sighash
DOMAIN = b"BIP-PQSIG/leaf/v0"
OTHER_DOMAIN = b"BIP-PQSIG/leaf/v9"


def canonical_message(domain: bytes, sighash32: bytes) -> bytes:
    assert len(sighash32) == 32
    return hashlib.sha256(domain).digest() + sighash32


def run_for(algo: int) -> int:
    name = ALGO_NAME[algo]
    pk_size = lib.bitcoin_pqc_public_key_size(algo)
    sig_size = lib.bitcoin_pqc_signature_size(algo)
    pk, sk = keygen(algo, seed=b"pqsig-ref-seed/" + name.encode())
    assert len(pk) == pk_size

    sighash = hashlib.sha256(b"txid:vout:amount:scriptpubkey:ALL").digest()
    msg = canonical_message(DOMAIN, sighash)
    sig = sign(algo, sk, msg)
    assert len(sig) == sig_size
    commitment = hash256(pk)
    witness = pk + sig

    fails = 0

    def check(label, got, want):
        nonlocal fails
        ok = got == want
        if not ok:
            fails += 1
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}  {label}  got={got} want={want}")

    # 1. honest spend accepts
    check("valid spend", leaf_verify(algo, commitment, witness, pk_size, msg), True)

    # 2. one flipped signature byte is rejected
    bad = bytearray(witness)
    bad[pk_size + 10] ^= 0x01
    check("tampered signature", leaf_verify(algo, commitment, bytes(bad), pk_size, msg), False)

    # 3. a different pubkey in the witness fails the commitment
    pk2, _ = keygen(algo, seed=b"other-key/" + name.encode())
    check("pubkey not committed", leaf_verify(algo, commitment, pk2 + sig, pk_size, msg), False)

    # 4. same key and sighash under a different domain is rejected
    msg_other = canonical_message(OTHER_DOMAIN, sighash)
    check("domain separation", leaf_verify(algo, commitment, witness, pk_size, msg_other), False)

    # 5. altering one bit of the sighash is rejected
    sh2 = bytearray(sighash); sh2[0] ^= 0x01
    check("sighash bound", leaf_verify(algo, commitment, witness, pk_size,
                                       canonical_message(DOMAIN, bytes(sh2))), False)

    # 6. a truncated signature is rejected, never accepted
    check("truncated signature", leaf_verify(algo, commitment, pk + sig[:-1], pk_size, msg), False)

    # measurements
    N = 50 if algo == SLH_DSA_128S else 200
    t0 = time.perf_counter()
    for _ in range(N):
        pqc_verify(algo, pk, msg, sig)
    dt = (time.perf_counter() - t0) / N * 1000.0
    print(f"  sizes: pubkey={pk_size}B signature={sig_size}B  verify~{dt:.3f} ms  "
          f"commitment={commitment.hex()[:16]}..")
    return fails


def main():
    print(f"libbitcoinpqc reference  {DYLIB}")
    total = 0
    for algo in (ML_DSA_44, SLH_DSA_128S):
        total += run_for(algo)
    print()
    if total:
        print(f"RESULT: {total} case(s) FAILED")
        return 1
    print("RESULT: all cases passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
