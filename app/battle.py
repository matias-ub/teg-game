from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class BattleResult:
    attacker_rolls: list[int]
    defender_rolls: list[int]
    attacker_losses: int
    defender_losses: int


def resolve_battle(attacker_dice: int, defender_dice: int) -> BattleResult:
    """Resolve a Risk-style battle with the given dice counts."""
    attacker_rolls = sorted((random.randint(1, 6) for _ in range(attacker_dice)), reverse=True)
    defender_rolls = sorted((random.randint(1, 6) for _ in range(defender_dice)), reverse=True)

    comparisons = min(len(attacker_rolls), len(defender_rolls))
    attacker_losses = 0
    defender_losses = 0

    for idx in range(comparisons):
        if attacker_rolls[idx] > defender_rolls[idx]:
            defender_losses += 1
        else:
            attacker_losses += 1

    return BattleResult(
        attacker_rolls=attacker_rolls,
        defender_rolls=defender_rolls,
        attacker_losses=attacker_losses,
        defender_losses=defender_losses,
    )
