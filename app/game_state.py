from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Iterable
import json
import re
import xml.etree.ElementTree as ET

from .battle import BattleResult, resolve_battle


PHASES = ["reinforce", "attack", "fortify"]
ROUND_STAGES = ["reinforce", "action"]


@dataclass
class Player:
    id: int
    name: str
    color: str


@dataclass
class Territory:
    id: str
    owner: int | None
    troops: int
    neighbors: list[str]


@dataclass
class GameState:
    players: list[Player]
    current_player_index: int
    phase: str
    territories: dict[str, Territory]
    selected_source_id: str | None = None
    selected_target_id: str | None = None
    last_battle: BattleResult | None = None
    reinforcements_remaining: int = 0
    round_stage: str = ROUND_STAGES[0]
    winner_id: int | None = None

    @property
    def current_player(self) -> Player:
        return self.players[self.current_player_index]

    def advance_phase(self) -> None:
        current_index = PHASES.index(self.phase)
        next_index = (current_index + 1) % len(PHASES)
        if next_index == 0:
            self.current_player_index = (self.current_player_index + 1) % len(self.players)
        self.phase = PHASES[next_index]
        self.selected_source_id = None
        self.selected_target_id = None
        self.last_battle = None

    def reset_selection(self) -> None:
        self.selected_source_id = None
        self.selected_target_id = None
        self.last_battle = None

    def territory_list(self) -> list[Territory]:
        return list(self.territories.values())


class GameStore:
    """In-memory singleton store for MVP."""

    def __init__(self, svg_path: Path, adjacency_path: Path, players: list[Player]) -> None:
        self._lock = Lock()
        self._svg_path = svg_path
        self._adjacency_path = adjacency_path
        self._state = self._create_initial_state(svg_path, adjacency_path, players)
        self.started = False

    def get_state(self) -> GameState:
        return self._state

    def reset(self, players: list[Player]) -> None:
        with self._lock:
            self._state = self._create_initial_state(self._svg_path, self._adjacency_path, players)
            self.started = True

    def quit(self, players: list[Player]) -> None:
        with self._lock:
            self._state = self._create_initial_state(self._svg_path, self._adjacency_path, players)
            self.started = False

    def select_territory(self, territory_id: str) -> None:
        with self._lock:
            if self._state.winner_id is not None:
                return
            if territory_id not in self._state.territories:
                return

            territory = self._state.territories[territory_id]
            if self._state.phase == "reinforce":
                if self._state.reinforcements_remaining <= 0:
                    return
                if territory.owner == self._state.current_player.id:
                    territory.troops += 1
                    self._state.reinforcements_remaining -= 1
                    self._state.selected_source_id = territory_id
                    self._state.selected_target_id = None
                    self._state.last_battle = None
                return

            if self._state.phase == "attack":
                if territory.owner == self._state.current_player.id:
                    self._state.selected_source_id = territory_id
                    self._state.selected_target_id = None
                else:
                    if (
                        self._state.selected_source_id
                        and territory.owner is not None
                        and self._is_adjacent(self._state.selected_source_id, territory_id)
                    ):
                        self._state.selected_target_id = territory_id
                return

            if self._state.phase == "fortify":
                if territory.owner == self._state.current_player.id:
                    if self._state.selected_source_id is None:
                        self._state.selected_source_id = territory_id
                        self._state.selected_target_id = None
                    else:
                        if (
                            territory_id != self._state.selected_source_id
                            and self._is_adjacent(self._state.selected_source_id, territory_id)
                        ):
                            self._state.selected_target_id = territory_id

    def attack(self, attacker_dice: int | None, defender_dice: int | None) -> None:
        with self._lock:
            if self._state.winner_id is not None:
                return
            source_id = self._state.selected_source_id
            target_id = self._state.selected_target_id
            if not source_id or not target_id:
                return

            source = self._state.territories.get(source_id)
            target = self._state.territories.get(target_id)
            if not source or not target:
                return
            if source.owner != self._state.current_player.id:
                return
            if target.owner is None or target.owner == source.owner:
                return
            if source.troops <= 1 or target.troops <= 0:
                return

            max_attack_dice = min(3, source.troops - 1)
            max_defend_dice = min(2, target.troops)
            attacker_count = min(attacker_dice or max_attack_dice, max_attack_dice)
            defender_count = min(defender_dice or max_defend_dice, max_defend_dice)

            result = resolve_battle(attacker_count, defender_count)
            source.troops = max(1, source.troops - result.attacker_losses)
            target.troops = max(0, target.troops - result.defender_losses)

            if target.troops == 0:
                target.owner = source.owner
                target.troops = 1
                source.troops = max(1, source.troops - 1)

            self._check_winner(source.owner)
            self._state.last_battle = result

    def fortify(self, troops: int) -> None:
        with self._lock:
            if self._state.winner_id is not None:
                return
            if self._state.phase != "fortify":
                return

            source_id = self._state.selected_source_id
            target_id = self._state.selected_target_id
            if not source_id or not target_id:
                return

            source = self._state.territories.get(source_id)
            target = self._state.territories.get(target_id)
            if not source or not target:
                return
            if source.owner != self._state.current_player.id:
                return
            if target.owner != self._state.current_player.id:
                return
            if not self._is_adjacent(source_id, target_id):
                return

            movable = max(0, source.troops - 1)
            if movable == 0:
                return
            move_count = min(troops, movable)
            source.troops -= move_count
            target.troops += move_count
            self._state.last_battle = None

    def end_phase(self) -> None:
        with self._lock:
            if self._state.winner_id is not None:
                return
            if self._state.phase == "reinforce" and self._state.reinforcements_remaining > 0:
                return
            if self._state.phase == "reinforce":
                if self._state.current_player_index < len(self._state.players) - 1:
                    self._state.current_player_index += 1
                    self._state.phase = "reinforce"
                    self._state.reset_selection()
                    self._state.reinforcements_remaining = calculate_reinforcements(
                        self._state.current_player.id,
                        self._state.territories.values(),
                    )
                    return

                # All players reinforced this round; start action stage with Player 1.
                self._state.round_stage = "action"
                self._state.current_player_index = 0
                self._state.phase = "attack"
                self._state.reset_selection()
                self._state.reinforcements_remaining = 0
                return

            if self._state.phase == "attack":
                self._state.phase = "fortify"
                self._state.reset_selection()
                return

            if self._state.phase == "fortify":
                if self._state.current_player_index < len(self._state.players) - 1:
                    self._state.current_player_index += 1
                    self._state.phase = "attack"
                    self._state.reset_selection()
                    return

                # End of action stage; start a new round with Player 1 reinforce.
                self._state.round_stage = "reinforce"
                self._state.current_player_index = 0
                self._state.phase = "reinforce"
                self._state.reset_selection()
                self._state.reinforcements_remaining = calculate_reinforcements(
                    self._state.current_player.id,
                    self._state.territories.values(),
                )
                return

    def _create_initial_state(
        self,
        svg_path: Path,
        adjacency_path: Path,
        players: list[Player],
    ) -> GameState:
        territory_ids = list(load_svg_territory_ids(svg_path))
        adjacency = load_adjacency(adjacency_path)
        territory_set = set(territory_ids)
        territories: dict[str, Territory] = {}
        for idx, territory_id in enumerate(territory_ids):
            neighbors = [neighbor for neighbor in adjacency.get(territory_id, []) if neighbor in territory_set]
            owner = players[idx % len(players)].id
            territories[territory_id] = Territory(
                id=territory_id,
                owner=owner,
                troops=1,
                neighbors=neighbors,
            )

        if not territories:
            territories["placeholder"] = Territory(
                id="placeholder",
                owner=players[0].id,
                troops=1,
                neighbors=[],
            )

        starting_player_id = players[0].id
        reinforcements = calculate_reinforcements(starting_player_id, territories.values())
        return GameState(
            players=players,
            current_player_index=0,
            phase=PHASES[0],
            territories=territories,
            reinforcements_remaining=reinforcements,
            round_stage=ROUND_STAGES[0],
            winner_id=None,
        )

    def _is_adjacent(self, source_id: str, target_id: str) -> bool:
        source = self._state.territories.get(source_id)
        if not source:
            return False
        return target_id in source.neighbors

    def _check_winner(self, owner_id: int | None) -> None:
        if owner_id is None:
            return
        for territory in self._state.territories.values():
            if territory.owner != owner_id:
                return
        self._state.winner_id = owner_id


def calculate_reinforcements(player_id: int, territories: Iterable[Territory]) -> int:
    owned = sum(1 for territory in territories if territory.owner == player_id)
    return max(3, owned // 2)


def load_svg_territory_ids(svg_path: Path) -> Iterable[str]:
    if not svg_path.exists():
        return []
    try:
        tree = ET.parse(svg_path)
    except ET.ParseError:
        return []

    root = tree.getroot()
    territory_ids: list[str] = []
    fallback_ids: list[str] = []
    id_filter = re.compile(r"^(path|rect|circle|g|stop|linearGradient|filter|marker)\d+$")
    for node in root.iter():
        node_id = node.attrib.get("id")
        node_class = node.attrib.get("class", "")
        if node_id and "territory" in node_class.split():
            territory_ids.append(node_id)
        if node_id and node.tag.endswith("path"):
            if not id_filter.match(node_id) and re.search(r"[a-zA-Z]", node_id):
                fallback_ids.append(node_id)

    if territory_ids:
        return territory_ids
    return fallback_ids


def load_adjacency(adjacency_path: Path) -> dict[str, list[str]]:
    if not adjacency_path.exists():
        return {}
    try:
        raw = json.loads(adjacency_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}

    adjacency: dict[str, list[str]] = {}
    if isinstance(raw, dict):
        for key, value in raw.items():
            if isinstance(key, str) and isinstance(value, list):
                neighbors = [item for item in value if isinstance(item, str)]
                adjacency[key] = neighbors
    return adjacency
