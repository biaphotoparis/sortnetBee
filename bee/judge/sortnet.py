"""sortnetBee's verifier: reads a sorting network of networks/n<N>.txt and gives its exact figure.

File format (plain text, nothing else): one comparator per line, « i j » with 0 <= i < j < N, two decimal whole
numbers separated by one space, lines ended by a newline. A comparator puts the smaller value on wire i and the larger
on wire j. At most MAX_COMPARATORS lines and MAX_BYTES bytes.

The network must sort every input. By the 0-1 principle that is true exactly when it sorts every input of 0s and 1s,
and this module checks that for all of them, exactly, with whole numbers only:
- the comparators of the first layer (the ones that touch wires no earlier comparator touched) can be moved to the
  front, since they commute with all the others; the inputs that matter then are the images of all 0-1 inputs through
  them, which are the inputs where each such pair (i, j) holds (0,0), (0,1) or (1,1): 3^k * 2^(N-2k) of them
  instead of 2^N;
- those inputs are tested together, as the bits of Python whole numbers (a comparator is one AND and one OR on a
  whole number per wire), a block of up to 2^22 inputs at a time.
A network whose check would take more than WORK_MAX block-steps (a first layer too small) is refused as such.

The figure, excess (lower is better): 1000 * (comparators - record's) + (layers - record's) + 1. It is 0 or less
exactly when the network has fewer comparators than the record, or as many and fewer layers. Comparators are counted
as written (a useless one still counts); layers are those of the network's as soon as possible schedule.

Run from the project's folder, in its sandbox:  python3 -I -B bee/judge/sortnet.py [networks/n17.txt ...]
prints each network's figure and whether it beats its record (all the networks that exist, with no argument).
"""

import os
import random
import re
import sys

MIN_N, MAX_N = 17, 32
MAX_COMPARATORS = 400
MAX_BYTES = 16384
INNER_BITS = 22          # a block holds up to 2^22 inputs
WORK_MAX = 60000         # blocks * comparators
K = 1000                 # one comparator weighs 1000 layers (a network has at most MAX_COMPARATORS layers)

LINE = re.compile(rb"(0|[1-9][0-9]*) (0|[1-9][0-9]*)\n")


class Bad(Exception):
    """The file is not a sorting network of its case; the message is the reason, in plain words."""


def network_path(name):
    """« n17 » -> (17, « networks/n17.txt »); Bad if it is not a case of the project."""
    m = re.fullmatch(r"n([1-9][0-9]*)", name or "")
    if not m or not MIN_N <= int(m.group(1)) <= MAX_N:
        raise Bad(f"{name!r} is not a case (n<N>, N from {MIN_N} to {MAX_N})")
    n = int(m.group(1))
    return n, f"networks/n{n}.txt"


def records(path):
    """{n: (size, depth)} from records.tsv (lines « n TAB size TAB depth »; # lines are comments)."""
    table = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip() or line.startswith("#"):
                continue
            n, size, depth = line.split("\t")
            n, size, depth = int(n), int(size), int(depth)
            if n in table or not MIN_N <= n <= MAX_N or size < 1 or depth < 1:
                raise ValueError(f"bad record line: {line.strip()!r}")
            table[n] = (size, depth)
    return table


def parse(data, n):
    """The comparators [(i, j)] of the file's bytes; Bad if it is not the format."""
    if len(data) > MAX_BYTES:
        raise Bad(f"the file holds {len(data)} bytes, more than {MAX_BYTES}")
    if not data:
        raise Bad("the file is empty (no comparators)")
    comps, pos = [], 0
    while pos < len(data):
        m = LINE.match(data, pos)
        if not m:
            line_no = data.count(b"\n", 0, pos) + 1
            raise Bad(f"line {line_no} is not « i j » (two decimal whole numbers, one space, a newline)")
        i, j = int(m.group(1)), int(m.group(2))
        if not (0 <= i < j < n):
            raise Bad(f"line {len(comps) + 1}: « {i} {j} » needs 0 <= i < j < {n}")
        comps.append((i, j))
        pos = m.end()
        if len(comps) > MAX_COMPARATORS:
            raise Bad(f"more than {MAX_COMPARATORS} comparators")
    return comps


def depth_of(comps, n):
    """Layers of the as soon as possible schedule."""
    level = [0] * n
    for i, j in comps:
        level[i] = level[j] = max(level[i], level[j]) + 1
    return max(level)


def first_layer(comps, n):
    """(the comparators of the first layer, the others in their order)."""
    touched, first, rest = set(), [], []
    for c in comps:
        if c[0] not in touched and c[1] not in touched:
            first.append(c)
        else:
            rest.append(c)
        touched.update(c)
    return first, rest


def _repeat(block, group_bits, groups):
    """block (less than group_bits bits) written `groups` times, side by side."""
    return block * (((1 << (group_bits * groups)) - 1) // ((1 << group_bits) - 1))


def _run(n, pairs, rest, digits_inner, digits_outer, size):
    """Yields (outer assignment, bad mask) for each block; the bad mask has a 1 for each input left unsorted."""
    ones = (1 << size) - 1
    inner_wire = {}
    stride = 1
    for kind, a, b in digits_inner:
        if kind == "w":
            inner_wire[a] = _repeat(((1 << stride) - 1) << stride, 2 * stride, size // (2 * stride))
            stride *= 2
        else:
            inner_wire[a] = _repeat(((1 << stride) - 1) << (2 * stride), 3 * stride, size // (3 * stride))
            inner_wire[b] = _repeat(((1 << (2 * stride)) - 1) << stride, 3 * stride, size // (3 * stride))
            stride *= 3
    assert stride == size
    radices = [2 if d[0] == "w" else 3 for d in digits_outer]
    state = [0] * len(radices)
    while True:
        wires = [inner_wire.get(w, 0) for w in range(n)]
        for (kind, a, b), s in zip(digits_outer, state):
            if kind == "w":
                wires[a] = ones if s else 0
            else:
                wires[a] = ones if s == 2 else 0
                wires[b] = ones if s >= 1 else 0
        for i, j in rest:
            x, y = wires[i], wires[j]
            wires[i], wires[j] = x & y, x | y
        bad = 0
        for t in range(n - 1):
            bad |= wires[t] & (wires[t + 1] ^ ones)
        yield list(state), bad
        k = 0
        while k < len(state):
            state[k] += 1
            if state[k] < radices[k]:
                break
            state[k] = 0
            k += 1
        if k == len(state):
            return


def _vector(n, digits_inner, digits_outer, state, position):
    """The 0-1 input (a string of N characters, wire 0 first) of a bit position of a block."""
    x = [0] * n

    def put(kind, a, b, s):
        if kind == "w":
            x[a] = s
        else:
            x[a], x[b] = (1 if s == 2 else 0), (1 if s >= 1 else 0)
    for (kind, a, b), s in zip(digits_outer, state):
        put(kind, a, b, s)
    for kind, a, b in digits_inner:
        r = 2 if kind == "w" else 3
        put(kind, a, b, position % r)
        position //= r
    return "".join(map(str, x))


def _apply(comps, vector):
    v = [int(c) for c in vector]
    for i, j in comps:
        if v[i] > v[j]:
            v[i], v[j] = v[j], v[i]
    return "".join(map(str, v))


def check_sorts(comps, n):
    """None if the network sorts every input; else a 0-1 input it leaves unsorted, as text; Bad if too heavy to check."""
    # a quick look with random inputs, which refuses most wrong networks at once (the full check follows anyway)
    rng = random.Random(1)
    width = 1 << 12
    ones = (1 << width) - 1
    wires = [rng.getrandbits(width) for _ in range(n)]
    for i, j in comps:
        x, y = wires[i], wires[j]
        wires[i], wires[j] = x & y, x | y
    bad = 0
    for t in range(n - 1):
        bad |= wires[t] & (wires[t + 1] ^ ones)
    if bad:
        position = (bad & -bad).bit_length() - 1
        vector = "".join(str((rng_w >> position) & 1) for rng_w in _regen(n, width))
        return vector
    # the full check
    first, rest = first_layer(comps, n)
    in_pair = {w for c in first for w in c}
    digits = [("p", i, j) for i, j in first] + [("w", w, 0) for w in range(n) if w not in in_pair]
    size, inner = 1, []
    for d in digits:
        r = 2 if d[0] == "w" else 3
        if size * r > (1 << INNER_BITS):
            break
        inner.append(d)
        size *= r
    outer = digits[len(inner):]
    blocks = 1
    for d in outer:
        blocks *= 2 if d[0] == "w" else 3
    if blocks * max(1, len(rest)) > WORK_MAX:
        raise Bad(f"this network is too heavy to check ({blocks} blocks of {len(rest)} comparators; its first layer "
                  f"holds {len(first)} comparators): a first layer with more comparators is checked faster")
    for state, bad in _run(n, first, rest, inner, outer, size):
        if bad:
            position = (bad & -bad).bit_length() - 1
            return _vector(n, inner, outer, state, position)
    return None


def _regen(n, width):
    rng = random.Random(1)
    return [rng.getrandbits(width) for _ in range(n)]


def figure(data, n):
    """(comparators, layers) of a file that is a sorting network of n inputs; Bad if it is not."""
    comps = parse(data, n)
    counter = check_sorts(comps, n)
    if counter is not None:
        raise Bad(f"it does not sort: the input {counter} (0-1, wire 0 first) comes out {_apply(comps, counter)}")
    return len(comps), depth_of(comps, n)


def excess(fig, record):
    (size, depth), (rsize, rdepth) = fig, record
    return K * (size - rsize) + (depth - rdepth) + 1


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(os.path.dirname(here))
    table = records(os.path.join(here, "records.tsv"))
    names = argv or sorted((os.path.join("networks", f) for f in os.listdir(os.path.join(root, "networks"))
                            if re.fullmatch(r"n[0-9]+\.txt", f)), key=lambda p: int(re.findall(r"\d+", p)[0]))
    status = 0
    for name in names:
        n, path = network_path(os.path.basename(name)[:-4])
        try:
            with open(os.path.join(root, path), "rb") as f:
                size, depth = figure(f.read(), n)
        except Bad as why:
            print(f"n{n}: NOT A SORTING NETWORK: {why}")
            status = 1
            continue
        e = excess((size, depth), table[n])
        print(f"n{n}: {size} comparators, {depth} layers; record {table[n][0]}/{table[n][1]}; excess {e}"
              f"{' : BEATS the record' if e <= 0 else ''}")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
