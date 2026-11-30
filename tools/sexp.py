import re
TOK = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')


class Q(str):
    """Quoted string atom."""


def _unq(t):
    out = []
    i = 0
    while i < len(t):
        c = t[i]
        if c == '\\' and i + 1 < len(t):
            n = t[i + 1]
            out.append({'n': '\n', 't': '\t'}.get(n, n))
            i += 2
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def parse(s):
    st = [[]]
    for m in TOK.finditer(s):
        t = m.group(0)
        if t == '(':
            st.append([])
        elif t == ')':
            x = st.pop()
            st[-1].append(x)
        elif t[0] == '"':
            st[-1].append(Q(_unq(t[1:-1])))
        else:
            st[-1].append(t)
    return st[0]


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def dump(x, ind=0):
    if isinstance(x, list):
        if all(not isinstance(i, list) for i in x):
            return '(' + ' '.join(dump(i) for i in x) + ')'
        parts = []
        out = '('
        first = True
        for i in x:
            if isinstance(i, list):
                out += '\n' + '\t' * (ind + 1) + dump(i, ind + 1)
            else:
                out += ('' if first else ' ') + dump(i)
            first = False
        return out + '\n' + '\t' * ind + ')'
    if isinstance(x, Q):
        return q(x)
    return str(x)


def find(x, key):
    return [i for i in x if isinstance(i, list) and i and i[0] == key]
