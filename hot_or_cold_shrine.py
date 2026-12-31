# Weighted quality buckets: (min_quality, max_quality, base_weight)
# Used to recommend safe, efficient card combos for every live winning guess.
QUALITY_BUCKETS = [
    (1, 3, 1.0),    # Low / Filler
    (4, 7, 2.0),    # Mid / Workhorse
    (8, 8, 4.0),    # High
    (9, 10, 20.0),  # Rare / Protected
]
LAMBDA = 1.0  # Flat penalty per card sacrificed

# Exact unweighted optimal decision tree (4.14 avg guesses, max 6, 0 probes)
# Opening bands: Burning 1-3, Warm 4-8, Cold 9-15, Freezing 16+
DECISION_TREE = (21, {
    "burning": (19, {
        "warmer": (18, {}),
        "colder": (22, {
            "warmer": (23, {
                "warmer": (24, {}),
            }),
        }),
        "same": (20, {}),
    }),
    "warm": (13, {
        "warmer": (15, {
            "warmer": (16, {}),
            "same": (14, {}),
        }),
        "colder": (25, {
            "warmer": (29, {
                "warmer": (28, {}),
                "colder": (26, {}),
                "same": (27, {}),
            }),
        }),
        "same": (17, {}),
    }),
    "cold": (6, {
        "warmer": (10, {
            "warmer": (11, {
                "warmer": (12, {}),
                "colder": (9, {}),
            }),
            "colder": (7, {}),
            "same": (8, {}),
        }),
        "colder": (30, {
            "warmer": (34, {
                "warmer": (35, {
                    "warmer": (36, {}),
                    "colder": (33, {}),
                }),
                "colder": (31, {}),
                "same": (32, {}),
            }),
        }),
    }),
    "freezing": (41, {
        "warmer": (47, {
            "warmer": (49, {
                "warmer": (50, {}),
                "colder": (45, {
                    "warmer": (46, {}),
                }),
                "same": (48, {}),
            }),
            "colder": (37, {
                "warmer": (39, {
                    "warmer": (40, {}),
                    "same": (38, {}),
                }),
                "colder": (43, {}),
                "same": (42, {}),
            }),
            "same": (44, {}),
        }),
        "colder": (1, {
            "warmer": (5, {
                "warmer": (4, {}),
                "colder": (2, {}),
                "same": (3, {}),
            }),
        }),
    }),
})

ALIASES = {
    "b": "burning", "burning": "burning",
    "wa": "warm", "warm": "warm",
    "co": "cold", "cold": "cold",
    "f": "freezing", "freezing": "freezing",
    "w": "warmer", "warmer": "warmer",
    "c": "colder", "colder": "colder",
    "s": "same", "same": "same",
    "ok": "correct", "correct": "correct", "hit": "correct",
}


def build_card_knapsack(buckets: list[tuple[int, int, float]], lam: float):
    """Precompute minimum weighted cost and optimal card combo for each guess 1..50."""
    card_cost = {
        q: weight + lam
        for lo, hi, weight in buckets
        for q in range(lo, hi + 1)
    }
    dp_cost = [float("inf")] * 51
    dp_cards: list[list[int]] = [[] for _ in range(51)]
    dp_cost[0] = 0.0

    for total in range(1, 51):
        for q, cost in card_cost.items():
            if total >= q and dp_cost[total - q] + cost < dp_cost[total] - 1e-9:
                dp_cost[total] = dp_cost[total - q] + cost
                dp_cards[total] = dp_cards[total - q] + [q]

    dp_cards = [sorted(combo, reverse=True) for combo in dp_cards]
    return dp_cost, dp_cards


def play_tree():
    dp_cost, dp_cards = build_card_knapsack(QUALITY_BUCKETS, LAMBDA)
    node = DECISION_TREE
    turn = 1

    while True:
        guess, children = node
        cards = dp_cards[guess]
        cost = dp_cost[guess]

        print(f"\nTurn {turn} -> Guess: {guess}")
        print(f"   Cards: {[f'Q{q}' for q in cards]} (win cost: {cost:.1f})")

        if not children:
            print(f"\nTarget must be {guess}! Solved in {turn} guesses.")
            break

        valid_inputs = list(children.keys()) + ["correct"]
        while True:
            raw = input(f"Feedback ({' / '.join(valid_inputs)}): ").strip().lower()
            fb = ALIASES.get(raw, raw)
            if fb in valid_inputs:
                break
            print(f"Invalid feedback for this branch. Expected one of: {', '.join(valid_inputs)}")

        if fb == "correct":
            print(f"\nSolved in {turn} guesses! (Final answer {guess}: {[f'Q{q}' for q in cards]})")
            break

        node = children[fb]
        turn += 1


if __name__ == "__main__":
    play_tree()