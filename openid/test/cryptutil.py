import sys
import random
import os.path

from openid import cryptutil

# Most of the purpose of this test is to make sure that cryptutil can
# find a good source of randomness on this machine.


def test_cryptrand():
    # It's possible, but HIGHLY unlikely that a correct implementation
    # will fail by returning the same number twice

    s = cryptutil.getBytes(32)
    t = cryptutil.getBytes(32)
    assert len(s) == 32
    assert len(t) == 32
    assert s != t

    a = cryptutil.randrange(2**128)
    b = cryptutil.randrange(2**128)
    assert type(a) is int
    assert type(b) is int
    assert b != a

    # Make sure that we can generate random numbers that are larger
    # than platform int size
    cryptutil.randrange(int(sys.maxsize) + 1)


def test_randrange_not_seedable():
    # randrange feeds Diffie-Hellman private keys and nonce salts, so it
    # must not follow the seedable global generator of the random module
    state = random.getstate()
    try:
        random.seed(1)
        a = cryptutil.randrange(2**128)
        random.seed(1)
        b = cryptutil.randrange(2**128)
    finally:
        random.setstate(state)

    assert a != b


def test_const_eq():
    cases = [
        (b'abc', b'abc', True),
        (b'abc', b'abd', False),
        ('abc', b'abc', False),
        (b'abc', 'abc', False),
        ('', b'', False),
        ('\u00e9', '\u00e9', True),
        ('\u00e9', 'e', False),
        ('\udc80', '\udc80', True),
    ]

    for s1, s2, expected in cases:
        actual = cryptutil.const_eq(s1, s2)
        assert actual is expected, (s1, s2, expected, actual)


def test_reversed():
    if hasattr(cryptutil, 'reversed'):
        cases = [
            ('', ''),
            ('a', 'a'),
            ('ab', 'ba'),
            ('abc', 'cba'),
            ('abcdefg', 'gfedcba'),
            ([], []),
            ([1], [1]),
            ([1, 2], [2, 1]),
            ([1, 2, 3], [3, 2, 1]),
            (list(range(1000)), list(range(999, -1, -1))),
        ]

        for case, expected in cases:
            expected = list(expected)
            actual = list(cryptutil.reversed(case))
            assert actual == expected, (case, expected, actual)
            twice = list(cryptutil.reversed(actual))
            assert twice == list(case), (actual, case, twice)


def test_binaryLongConvert():
    MAX = sys.maxsize
    for iteration in range(500):
        n = 0
        for i in range(10):
            n += int(random.randrange(MAX))

        s = cryptutil.longToBinary(n)
        assert isinstance(s, bytes)
        n_prime = cryptutil.binaryToLong(s)
        assert n == n_prime, (n, n_prime)

    cases = [(b'\x00', 0), (b'\x01', 1), (b'\x7F', 127), (b'\x00\xFF', 255),
             (b'\x00\x80', 128), (b'\x00\x81', 129), (b'\x00\x80\x00', 32768),
             (b'OpenID is cool', 1611215304203901150134421257416556)]

    for s, n in cases:
        n_prime = cryptutil.binaryToLong(s)
        s_prime = cryptutil.longToBinary(n)
        assert n == n_prime, (s, n, n_prime)
        assert s == s_prime, (n, s, s_prime)


def test_binaryLongInvalid():
    # An empty string is not a number, and a leading high bit means a
    # negative number in the btwoc notation
    cases = [
        (cryptutil.binaryToLong, b''),
        (cryptutil.binaryToLong, b'\x80'),
        (cryptutil.binaryToLong, b'\xFF\x00'),
        (cryptutil.longToBinary, -1),
    ]

    for func, arg in cases:
        try:
            result = func(arg)
        except ValueError:
            pass
        else:
            assert False, (func.__name__, arg, result)


def test_longToBase64():
    f = open(os.path.join(os.path.dirname(__file__), 'n2b64'))
    try:
        for line in f:
            parts = line.strip().split(' ')
            p0 = bytes(parts[0], encoding="utf-8")
            p1 = cryptutil.longToBase64(int(parts[1]))
            assert p0 == p1, (p0, p1, parts)
    finally:
        f.close()


def test_base64ToLong():
    f = open(os.path.join(os.path.dirname(__file__), 'n2b64'))
    try:
        for line in f:
            parts = line.strip().split(' ')
            assert int(parts[1]) == cryptutil.base64ToLong(parts[0])
    finally:
        f.close()


def test():
    test_reversed()
    test_binaryLongConvert()
    test_binaryLongInvalid()
    test_cryptrand()
    test_randrange_not_seedable()
    test_const_eq()
    test_longToBase64()
    test_base64ToLong()


if __name__ == '__main__':
    test()
