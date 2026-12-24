"""Exact minimum set cover, least CPU.

Reads one batch file from /input/<id>.in and writes answers to
/output/<id>.out (stdin -> stdout when /input is absent).

Method per instance, all with Python int bitmasks:
  * drop empty/duplicate subsets; -1 if some element is in no subset;
  * force essential subsets (an element contained in exactly one subset)
    and drop dominated subsets (contained in another subset);
  * upper bound from a greedy cover;
  * lower bounds from a packing of pairwise incompatible elements
    (no two share a subset, so each needs its own subset) and from
    the largest subset sizes;
  * if the bounds meet, done; otherwise IDA*: depth-first decision
    search "cover with at most k subsets" for k = LB, LB+1, ...,
    branching on the uncovered element contained in the fewest subsets,
    pruning with both bounds, a minimum-gain filter (the later subsets
    together cover at most the sum of the largest subset sizes),
    dominated-branch removal, and a failed-state memo. Elements are
    renumbered by ascending degree first, so the lowest uncovered bit
    is always a minimum-degree branch element.
"""
import os
import sys


def solve_one(universe, masks):
    full = (1 << universe) - 1
    union = 0
    uniq = set()
    for m in masks:
        union |= m
        if m:
            uniq.add(m)
    if union != full:
        return -1
    sets = list(uniq)

    # Essential subsets: an element in exactly one subset forces it.
    # Taking them cannot create new essentials (the other subsets stay
    # usable), so one pass is enough.
    degree = [0] * universe
    only = [0] * universe
    for m in sets:
        x = m
        while x:
            b = x & -x
            e = b.bit_length() - 1
            degree[e] += 1
            only[e] = m
            x ^= b
    forced_masks = {only[e] for e in range(universe) if degree[e] == 1}
    covered = 0
    for m in forced_masks:
        covered |= m
    rest = full & ~covered
    if not rest:
        return len(forced_masks)
    forced = len(forced_masks)

    # Restrict to the remaining elements; drop empties, duplicates and
    # dominated subsets (a subset contained in a strictly larger one).
    cand = list({m & rest for m in sets if m & rest})
    cand.sort(key=int.bit_count, reverse=True)
    sets = []
    set_sizes = []
    for m in cand:
        size = m.bit_count()
        dominated = False
        for big, big_size in zip(sets, set_sizes):
            if big_size > size and m | big == big:
                dominated = True
                break
        if not dominated:
            sets.append(m)
            set_sizes.append(size)

    # Renumber the remaining elements by ascending degree. Then the
    # lowest uncovered bit is a minimum-degree uncovered element (the
    # branch choice), and the packing bound's lowest-bit choice also
    # picks low-degree elements first.
    deg = [0] * universe
    for m in sets:
        x = m
        while x:
            b = x & -x
            deg[b.bit_length() - 1] += 1
            x ^= b
    elems = []
    x = rest
    while x:
        b = x & -x
        elems.append(b.bit_length() - 1)
        x ^= b
    elems.sort(key=deg.__getitem__)
    pos = [0] * universe
    for new, e in enumerate(elems):
        pos[e] = new
    remapped = []
    for m in sets:
        nm = 0
        x = m
        while x:
            b = x & -x
            nm |= 1 << pos[b.bit_length() - 1]
            x ^= b
        remapped.append(nm)
    sets = remapped
    universe = len(elems)
    rest = (1 << universe) - 1

    # Per-element data. sets is sorted by decreasing size, so each
    # elem_sets[e] is too.
    elem_sets = [[] for _ in range(universe)]   # subsets containing e
    conflict = [0] * universe  # elements sharing a subset with e (incl. e)
    for m in sets:
        x = m
        while x:
            b = x & -x
            e = b.bit_length() - 1
            elem_sets[e].append(m)
            conflict[e] |= m
            x ^= b

    sizes = set_sizes  # already decreasing
    prefix = [0]  # prefix[r] = total size of the r largest subsets
    for s in sizes:
        prefix.append(prefix[-1] + s)
    # size_lb_table[n] = fewest subsets whose sizes can hold n elements.
    size_lb_table = [0] * (rest.bit_count() + 1)
    total = 0
    r = 0
    for n in range(1, rest.bit_count() + 1):
        while total < n:
            total += sizes[r]
            r += 1
        size_lb_table[n] = r

    def packing_lb(uncovered, cap):
        """Greedy maximal set of pairwise incompatible uncovered elements,
        stopping early once it exceeds cap."""
        rem = uncovered
        cnt = 0
        while rem:
            e = (rem & -rem).bit_length() - 1
            cnt += 1
            if cnt > cap:
                return cnt
            rem &= ~conflict[e]
        return cnt

    # --- Greedy upper bounds -------------------------------------------
    def greedy():
        uncovered = rest
        cnt = 0
        while uncovered:
            best = -1
            best_mask = 0
            for m in sets:
                score = (m & uncovered).bit_count()
                if score > best:
                    best = score
                    best_mask = m
            uncovered &= ~best_mask
            cnt += 1
        return cnt

    upper = greedy()
    lower = max(packing_lb(rest, upper),
                size_lb_table[rest.bit_count()])
    if lower >= upper:
        return forced + upper

    failed = {}  # uncovered mask -> largest budget proven too small

    def dfs(uncovered, budget):
        if not uncovered:
            return True
        if budget == 0:
            return False
        if failed.get(uncovered, -1) >= budget:
            return False
        need = uncovered.bit_count()
        if size_lb_table[need] > budget:
            failed[uncovered] = budget
            return False
        # Packing bound, inlined.
        rem = uncovered
        cnt = 0
        while rem:
            e = (rem & -rem).bit_length() - 1
            cnt += 1
            if cnt > budget:
                failed[uncovered] = budget
                return False
            rem &= ~conflict[e]
        # Branch on the lowest uncovered element: by the renumbering it
        # is contained in the fewest subsets among uncovered elements.
        e = (uncovered & -uncovered).bit_length() - 1
        # The budget-1 later subsets cover at most prefix[budget-1] new
        # elements between them, so this pick must gain at least
        # min_gain; dominated gains are dropped.
        min_gain = need - prefix[budget - 1]
        # elem_sets[e] is sorted by subset size, so gains are roughly
        # largest first; dominated gains are dropped.
        keep = []
        for m in elem_sets[e]:
            g = m & uncovered
            if g.bit_count() >= min_gain:
                dominated = False
                for h in keep:
                    if g | h == h:
                        dominated = True
                        break
                if not dominated:
                    keep.append(g)
        for g in keep:
            if dfs(uncovered & ~g, budget - 1):
                return True
        if failed.get(uncovered, -1) < budget:
            failed[uncovered] = budget
        return False

    k = lower
    while k < upper:
        if dfs(rest, k):
            return forced + k
        k += 1
    return forced + upper


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    pos = 1
    out = []
    for _ in range(nums[0]):
        universe = nums[pos]
        count = nums[pos + 1]
        pos += 2
        masks = []
        for _ in range(count):
            k = nums[pos]
            pos += 1
            m = 0
            for _ in range(k):
                m |= 1 << nums[pos]
                pos += 1
            masks.append(m)
        out.append(str(solve_one(universe, masks)))
    return ("\n".join(out) + "\n").encode()


def main():
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        name = names[0]
        with open("/input/" + name, "rb") as fh:
            data = fh.read()
        result = solve(data)
        out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
        os.makedirs("/output", exist_ok=True)
        with open("/output/" + out_name, "wb") as fh:
            fh.write(result)
    else:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
