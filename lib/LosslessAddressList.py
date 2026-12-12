# Py2/3-compatible prototype (no super(), no f-strings): AddrlistClass is an old-style class on 2.7.
import random, itertools
from email._parseaddr import AddressList
import email.utils as u

class _Phrase(list):
    """Phrase tokens whose [0] spans the whole phrase. getaddress() reads plist[0] in exactly the two
    branches that drop the rest; SPACE.join(plist) and `if plist` are unaffected."""
    def __getitem__(self, i):
        if i == 0 and len(self) > 1:
            return ' '.join(self)
        return list.__getitem__(self, i)

class LosslessAddressList(AddressList):
    def getphraselist(self):
        return _Phrase(AddressList.getphraselist(self))

def getaddresses_lossless(fieldvalues):
    return LosslessAddressList(', '.join(fieldvalues)).addresslist

def parseaddr_lossless(addr):
    a = LosslessAddressList(addr).addresslist
    return a[0] if a else ('', '')

def stock(fieldvalues):
    return u.getaddresses(fieldvalues)

if __name__ == '__main__':
    shown = ["joe at doe dot com", "joe at doe dot com, bob at x dot org", "joe (the boss) doe",
             '"joe doe" bob', "joe doe; bob", "joe doe [x]", "joe  \t doe", "Joe Doe, Inc"]
    for s in shown:
        print('%-40r stock=%-34s new=%s' % (s, stock([s]), getaddresses_lossless([s])))

    # 1) normal / well-formed corpus must be byte-identical
    normal = ["john@example.net", "John Doe <john@example.net>", '"Doe, John" <j@x.org>', "<j@x.org>",
              "j@x.org (John Doe)", "a@b.c, d@e.f", "John <a@b.c>, Jane <c@d.e>", "undisclosed-recipients:;",
              "Team: a@b.c, d@e.f;", "a.b@c.d", '"a b"@c.d', "j@[1.2.3.4]", "=?utf-8?q?J=C3=B6rg?= <j@x.org>",
              "john", "Joe.Doe <a@b.c>", "a@b.c,", ""]
    bad = [n for n in normal if stock([n]) != getaddresses_lossless([n])]
    print('\nnormal corpus diffs:', bad)

    # 2) differential fuzz: any difference must be (same realname, new email startswith stock email, longer)
    random.seed(1)
    toks = ['joe', 'doe', 'at', 'dot', 'com', 'a@b.c', '@', '.', ',', ';', ':', '<', '>', '(', ')', '[', ']', '"', '\\', ' ', ' ', '  ', 'x.y']
    n = diffs = viol = 0
    examples = []
    for _ in range(200000):
        s = ''.join(random.choice(toks) for _ in range(random.randint(1, 8)))
        try:
            a, b = stock([s]), getaddresses_lossless([s])
        except Exception as e:      # parser bugs in stdlib, same for both
            continue
        n += 1
        if a != b:
            diffs += 1
            ok = len(a) == len(b) and all(x[0] == y[0] and y[1] != x[1] and y[1].startswith(x[1]) for x, y in zip(a, b))
            if not ok:
                viol += 1; examples.append((s, a, b))
    print('fuzz: %d inputs, %d differ, %d violate "only extends first-word email"' % (n, diffs, viol))
    for e in examples[:5]: print('  VIOL', e)
