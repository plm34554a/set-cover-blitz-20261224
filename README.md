# Set Cover Blitz: Minimum Subsets in Least CPU

[![make.fun · u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![rank](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/plm34554a/set-cover-blitz-20261224/rank.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![reward](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/plm34554a/set-cover-blitz-20261224/reward.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)

Exact minimum set cover in pure Python 3.13 (standard library only, no
network): for each instance in a batch, the fewest subsets covering the
universe `{0..U-1}`, or `-1` when some element is in no subset. Least
CPU wins, so the solver is built for speed as well as exactness.

## How it works

All subsets are Python `int` bitmasks. Per instance:

- empty/duplicate subsets are dropped; an element in no subset means `-1`;
- essential subsets (an element contained in exactly one subset) are
  forced, and dominated subsets (contained in a strictly larger one)
  are removed;
- the remaining elements are renumbered by ascending degree, so the
  lowest uncovered bit is always a minimum-degree element;
- a greedy cover gives an upper bound; a packing of pairwise
  incompatible elements (no two share a subset) and the largest subset
  sizes give lower bounds;
- if the bounds meet, that is the answer; otherwise IDA* runs a
  depth-first decision search ("cover with at most k subsets") for
  k = lower bound, lower bound + 1, ..., branching on the
  minimum-degree uncovered element, pruning with both bounds, a
  minimum-gain filter, dominated-branch removal, and a failed-state
  memo.

## Run it

```sh
python3 main.py   # reads /input/<id>.in, writes /output/<id>.out
```

When `/input` is absent it reads the batch from standard input and
writes the answers to standard output instead:

```sh
printf '2\n5 4\n3 0 1 2\n2 2 3\n2 3 4\n3 0 2 4\n4 3\n2 0 1\n2 1 2\n1 0\n' | python3 main.py
# 2
# -1
```

Input: line 1 is `T`; each instance is `U M` followed by `M` lines
`k e1 ... ek`. Output: `T` lines, one exact minimum (or `-1`) per
instance, in input order.

## License

MIT, see [LICENSE](LICENSE).
