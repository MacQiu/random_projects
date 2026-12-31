# Weighted quality buckets: (min_quality, max_quality, base_weight)
QUALITY_BUCKETS = [
    (1, 3, 1.0),    # Low / Filler
    (4, 7, 2.0),    # Mid / Workhorse
    (8, 8, 4.0),    # High
    (9, 10, 20.0),  # Rare / Protected
]
LAMBDA = 1.0  # Flat penalty per card sacrificed

# Exact decision tree from the chart
# Node format: (guess, is_probe, {feedback: next_node})
# is_probe=True marks dashed nodes (6 and 1) that cannot be the answer.
DECISION_TREE = (28, False, {
    "burning": (27, False, {
        "warmer": (25, False, {
            "same": (26, False, {}),
        }),
        "colder": (31, False, {
            "warmer": (30, False, {}),
            "same": (29, False, {}),
        }),
    }),
    "warm": (20, False, {
        "warmer": (22, False, {
            "warmer": (23, False, {}),
            "same": (21, False, {}),
        }),
        "colder": (33, False, {
            "warmer": (35, False, {
                "warmer": (36, False, {}),
                "colder": (32, False, {}),
                "same": (34, False, {}),
            }),
        }),
        "same": (24, False, {}),
    }),
    "cold": (6, True, {
        "warmer": (13, False, {
            "warmer": (15, False, {
                "warmer": (16, False, {}),
                "same": (14, False, {}),
            }),
        }),
        "colder": (37, False, {
            "warmer": (41, False, {
                "warmer": (42, False, {
                    "warmer": (43, False, {}),
                    "colder": (40, False, {}),
                }),
                "colder": (38, False, {}),
                "same": (39, False, {}),
            }),
            "colder": (1, True, {
                "warmer": (18, False, {}),
                "same": (19, False, {}),
            }),
        }),
        "same": (17, False, {}),
    }),
    "freezing": (5, False, {
        "warmer": (7, False, {
            "warmer": (11, False, {
                "warmer": (10, False, {
                    "colder": (12, False, {}),
                }),
                "colder": (8, False, {}),
                "same": (9, False, {}),
            }),
            "colder": (1, False, {
                "warmer": (2, False, {
                    "warmer": (3, False, {}),
                }),
                "same": (4, False, {}),
            }),
            "same": (6, False, {}),
        }),
        "colder": (44, False, {
            "warmer": (50, False, {
                "warmer": (48, False, {
                    "same": (49, False, {}),
                }),
                "colder": (45, False, {
                    "warmer": (46, False, {}),
                }),
                "same": (47, False, {}),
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
    total_cards = 0
    total_cost = 0.0

    while True:
        guess, is_probe, children = node
        cards = dp_cards[guess]
        cost = dp_cost[guess]
        total_cards += len(cards)
        total_cost += cost

        tag = " [PROBE - cannot be correct]" if is_probe else ""
        print(f"\nTurn {turn} -> Guess: {guess}{tag}")
        print(f"   Cards: {[f'Q{q}' for q in cards]} (cost: {cost:.1f})")

        if not children:
            print(f"\nTarget must be {guess}! Total: {turn} guesses, {total_cards} cards, {total_cost:.1f} cost.")
            break

        valid_inputs = list(children.keys()) + ([] if is_probe else ["correct"])
        while True:
            raw = input(f"Feedback ({' / '.join(valid_inputs)}): ").strip().lower()
            fb = ALIASES.get(raw, raw)
            if fb in valid_inputs:
                break
            print(f"Invalid feedback for this branch. Expected one of: {', '.join(valid_inputs)}")

        if fb == "correct":
            print(f"\nSolved in {turn} guesses | {total_cards} cards | {total_cost:.1f} cost.")
            break

        node = children[fb]
        turn += 1


if __name__ == "__main__":
    play_tree()