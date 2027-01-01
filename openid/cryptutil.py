"""Module containing a cryptographic-quality source of randomness and
other cryptographically useful functionality
"""

__all__ = [
    'base64ToLong',
    'binaryToLong',
    'hmacSha1',
    'hmacSha256',
    'longToBase64',
    'longToBinary',
    'randomString',
    'randrange',
    'sha1',
    'sha256',
]

import hmac
import os
import random

from openid.oidutil import toBase64, fromBase64

import hashlib


class HashContainer(object):
    def __init__(self, hash_constructor):
        self.new = hash_constructor
        self.digest_size = hash_constructor().digest_size


sha1_module = HashContainer(hashlib.sha1)
sha256_module = HashContainer(hashlib.sha256)


def hmacSha1(key, text):
    if isinstance(key, str):
        key = bytes(key, encoding="utf-8")
    if isinstance(text, str):
        text = bytes(text, encoding="utf-8")
    return hmac.new(key, text, sha1_module).digest()


def sha1(s):
    if isinstance(s, str):
        s = bytes(s, encoding="utf-8")
    return sha1_module.new(s).digest()


def hmacSha256(key, text):
    if isinstance(key, str):
        key = bytes(key, encoding="utf-8")
    if isinstance(text, str):
        text = bytes(text, encoding="utf-8")
    return hmac.new(key, text, sha256_module).digest()


def sha256(s):
    if isinstance(s, str):
        s = bytes(s, encoding="utf-8")
    return sha256_module.new(s).digest()


SHA256_AVAILABLE = True


def longToBinary(l):
    """Encode a non-negative integer as the shortest big-endian two's
    complement byte string (btwoc in the OpenID specification)."""
    if l < 0:
        raise ValueError('This function only supports positive integers')

    # The extra bit is the sign bit, which has to be zero
    return l.to_bytes(l.bit_length() // 8 + 1, 'big')


def binaryToLong(s):
    """Decode a big-endian two's complement byte string. Empty strings
    and negative numbers are refused."""
    if isinstance(s, str):
        s = s.encode("utf-8")

    if not s:
        raise ValueError('Empty string passed to binaryToLong')

    if s[0] > 127:
        raise ValueError('This function only supports positive integers')

    return int.from_bytes(s, 'big')


# A cryptographically safe source of random bytes
getBytes = os.urandom

# A randrange function that works for longs. Requires a high-quality source:
# use the operating system's CSPRNG.
randrange = random.SystemRandom().randrange


def longToBase64(l):
    return toBase64(longToBinary(l))


def base64ToLong(s):
    return binaryToLong(fromBase64(s))


def randomString(length, chrs=None):
    """Produce a string of length random bytes, chosen from chrs."""
    if chrs is None:
        return getBytes(length)
    else:
        n = len(chrs)
        return ''.join([chrs[randrange(n)] for _ in range(length)])


def const_eq(s1, s2):
    """Compare two strings, or two byte strings, in constant time."""
    if isinstance(s1, str) and isinstance(s2, str):
        s1 = s1.encode('utf-8', 'surrogatepass')
        s2 = s2.encode('utf-8', 'surrogatepass')
    elif isinstance(s1, str) or isinstance(s2, str):
        # A string never equals a byte string
        return False

    return hmac.compare_digest(s1, s2)
