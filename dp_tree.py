from functools import lru_cache
import time

# --- CONFIGURATION ---
# Opening distance bands: (burning_max, warm_max, cold_max)
# Image bands: (3, 8, 15)  |  Original bands: (4, 8, 14)
BANDS = (3, 8, 15)

# Symmetric around 25.5 (sg and 51 - sg have identical expected guesses), so 1..25 covers all 50
START_RANGE = range(1, 26)

# Precompute 50-bit transition masks: WARMER[lg][g], COLDER[lg][g], SAME[lg][g]
WARMER = [[0] * 51 for _ in range(51)]
COLDER = [[0] * 51 for _ in range(51)]
SAME = [[0] * 51 for _ in range(51)]
for lg in range(1, 51):
    for g in range(1, 51):
        if lg == g:
            continue
        w = c = s = 0
        for t in range(1, 51):
            if t == g:
                continue
            d_old, d_new = abs(lg - t), abs(g - t)
            bit = 1 << t
            if d_new < d_old:
                w |= bit
            elif d_new > d_old:
                c |= bit
            else:
                s |= bit
        WARMER[lg][g], COLDER[lg][g], SAME[lg][g] = w, c, s

# Exact minimum sum of total guesses over n targets (convex in n)
MIN_TOTAL = [0] * 51
MIN_TOTAL[1] = 1
for _n in range(2, 51):
    _best = 10**9
    for _s in (0, 1):
        _rem = _n - 1 - _s
        if _rem < 0:
            continue
        _w = _rem // 2
        _c = _rem - _w
        _total = _n + MIN_TOTAL[_w] + MIN_TOTAL[_c] + MIN_TOTAL[_s]
        if _total < _best:
            _best = _total
    MIN_TOTAL[_n] = _best


def first_feedback(g: int, t: int, bands=BANDS) -> str:
    d = abs(g - t)
    if d == 0: return "correct"
    if d <= bands[0]: return "burning"
    if d <= bands[1]: return "warm"
    if d <= bands[2]: return "cold"
    return "freezing"


@lru_cache(maxsize=None)
def solve_subproblem(mask: int, last_guess: int) -> tuple[int, int]:
    """Return (min_total_guesses, best_next_guess) summed over all targets in mask."""
    n = mask.bit_count()
    if n == 1:
        return 1, mask.bit_length() - 1
    if n == 2:
        # In the unweighted game, direct guess = 3 total guesses vs. >= 4 for any probe
        return 3, (mask & -mask).bit_length() - 1

    lo = (mask & -mask).bit_length() - 1
    hi = mask.bit_length() - 1
    g_min = max(1, 2 * lo - last_guess)
    g_max = min(50, 2 * hi - last_guess)

    # Exact set of guesses that can shrink mask: midpoint in [lo, hi] OR g in mask
    g_mask = (((1 << (g_max - g_min + 1)) - 1) << g_min) | mask if g_min <= g_max else mask
    g_mask &= ~(1 << last_guess)

    W_row, C_row, S_row = WARMER[last_guess], COLDER[last_guess], SAME[last_guess]
    candidates = []

    while g_mask:
        lsb = g_mask & -g_mask
        g = lsb.bit_length() - 1
        g_mask ^= lsb

        mW = mask & W_row[g]
        mC = mask & C_row[g]
        mS = mask & S_row[g]
        if mW == mask or mC == mask or mS == mask:
            continue

        lbW = MIN_TOTAL[mW.bit_count()]
        lbC = MIN_TOTAL[mC.bit_count()]
        lbS = MIN_TOTAL[mS.bit_count()]
        lb_total = n + lbW + lbC + lbS
        candidates.append((lb_total, g, mW, lbW, mC, lbC, mS, lbS))

    candidates.sort(key=lambda x: x[0])

    best_cost = 10**9
    best_g = lo

    for lb_total, g, mW, lbW, mC, lbC, mS, lbS in candidates:
        if lb_total >= best_cost:
            break

        cur_lb = lb_total
        for m_sub, lb_sub in ((mW, lbW), (mC, lbC), (mS, lbS)):
            if m_sub:
                sub_cost, _ = solve_subproblem(m_sub, g)
                cur_lb += sub_cost - lb_sub
                if cur_lb >= best_cost:
                    break
        else:
            if cur_lb < best_cost:
                best_cost = cur_lb
                best_g = g

    return best_cost, best_g


def evaluate_opening(start_g: int) -> float:
    buckets: dict[str, int] = {}
    for t in range(1, 51):
        fb = first_feedback(start_g, t)
        if fb != "correct":
            buckets[fb] = buckets.get(fb, 0) | (1 << t)

    total = 50
    for m in buckets.values():
        sub_cost, _ = solve_subproblem(m, start_g)
        total += sub_cost
    return total / 50.0


def build_tree(mask: int, last_guess: int | None, best_start: int):
    """Reconstruct the optimal decision tree from the memoized DP table."""
    if last_guess is None:
        g = best_start
        buckets: dict[str, int] = {}
        for t in range(1, 51):
            if (mask >> t) & 1:
                fb = first_feedback(g, t)
                if fb != "correct":
                    buckets[fb] = buckets.get(fb, 0) | (1 << t)
        children = {fb: build_tree(m, g, best_start) for fb, m in buckets.items()}
        return (g, False, children)

    if mask.bit_count() == 1:
        return (mask.bit_length() - 1, False, {})

    _, g = solve_subproblem(mask, last_guess)
    is_probe = not ((mask >> g) & 1)

    children = {}
    for fb, row in (("warmer", WARMER), ("colder", COLDER), ("same", SAME)):
        m_sub = mask & row[last_guess][g]
        if m_sub:
            children[fb] = build_tree(m_sub, g, best_start)
    return (g, is_probe, children)


def max_depth(node) -> int:
    _, _, children = node
    if not children:
        return 1
    return 1 + max(max_depth(c) for c in children.values())


def print_tree(node, prefix="", edge="ROOT"):
    g, is_probe, children = node
    tag = " [PROBE]" if is_probe else ""
    print(f"{prefix}{edge} -> {g}{tag}")
    for fb, child in children.items():
        print_tree(child, prefix + "  ", fb)


if __name__ == "__main__":
    t0 = time.time()
    scores = [(sg, evaluate_opening(sg)) for sg in START_RANGE]
    scores.sort(key=lambda x: x[1])

    print(f"Finished in {time.time() - t0:.2f}s\n")
    print("Top 5 Opening Guesses (symmetric: sg and 51 - sg are identical):")
    for sg, exp in scores[:5]:
        print(f"  Start {sg:2d} (or {51 - sg:2d}): avg guesses = {exp:.4f} ({round(exp * 50)}/50)")

    best_start = scores[0][0]
    full_mask = ((1 << 50) - 1) << 1
    opt_tree = build_tree(full_mask, None, best_start)
    print(f"\nOptimal Decision Tree for Start {best_start} (worst-case: {max_depth(opt_tree)} guesses):")
    print_tree(opt_tree)
