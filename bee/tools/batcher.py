"""Batcher's odd-even merge sort, as the project's starting point: python3 -I -B bee/tools/batcher.py <N> prints the
comparators of a sorting network for N inputs (N from 2 to 32), « i j » per line. Built for 32 wires, then every
comparator that touches a wire from N on is dropped (those wires hold values larger than all others, which no
comparator moves). Nothing here is copied from anyone's file."""
import sys


def batcher(n):
    top = 1
    while top < n:
        top *= 2
    out, p = [], 1
    while p < top:
        k = p
        while k >= 1:
            for j in range(k % p, top - k, 2 * k):
                for i in range(min(k, top - j - k)):
                    if (i + j) // (2 * p) == (i + j + k) // (2 * p) and i + j + k < n:
                        out.append((i + j, i + j + k))
            k //= 2
        p *= 2
    return out


if __name__ == "__main__":
    for i, j in batcher(int(sys.argv[1])):
        print(i, j)
