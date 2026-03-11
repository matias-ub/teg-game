from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .game_state import GameStore, Player
from .models import AttackRequest, EndPhaseRequest, FortifyRequest, SelectTerritoryRequest

BASE_DIR = Path(__file__).resolve().parents[1]
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
SVG_PATH = STATIC_DIR / "maps" / "world_map_clean.svg"
ADJACENCY_PATH = BASE_DIR / "adjacency.json"

app = FastAPI(title="TEG Mini")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

PLAYER_COLORS = [
    "#e4572e",
    "#1f7a8c",
    "#9a348e",
    "#2a9d8f",
    "#e9c46a",
    "#264653",
]

DEFAULT_PLAYERS = [
    Player(id=0, name="Player 1", color=PLAYER_COLORS[0]),
    Player(id=1, name="Player 2", color=PLAYER_COLORS[1]),
    Player(id=2, name="Player 3", color=PLAYER_COLORS[2]),
    Player(id=3, name="Player 4", color=PLAYER_COLORS[3]),
]

store = GameStore(svg_path=SVG_PATH, adjacency_path=ADJACENCY_PATH, players=DEFAULT_PLAYERS)


def select_territory_form(territory_id: str = Form(...)) -> SelectTerritoryRequest:
    return SelectTerritoryRequest(territory_id=territory_id)


def attack_form(
    attacker_dice: int | None = Form(default=None),
    defender_dice: int | None = Form(default=None),
) -> AttackRequest:
    return AttackRequest(attacker_dice=attacker_dice, defender_dice=defender_dice)


def end_phase_form() -> EndPhaseRequest:
    return EndPhaseRequest()


def fortify_form(troops: int = Form(..., ge=1)) -> FortifyRequest:
    return FortifyRequest(troops=troops)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    if not store.started:
        return templates.TemplateResponse(
            "menu.html",
            {
                "request": request,
                "max_players": len(PLAYER_COLORS),
            },
        )
    state = store.get_state()
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "state": state,
            "game_data": serialize_state(state),
        },
    )


@app.post("/start")
async def start_game(
    player_count: int = Form(..., ge=2, le=6),
    player_1: str = Form(""),
    player_2: str = Form(""),
    player_3: str = Form(""),
    player_4: str = Form(""),
    player_5: str = Form(""),
    player_6: str = Form(""),
) -> RedirectResponse:
    raw_names = [player_1, player_2, player_3, player_4, player_5, player_6]
    players: list[Player] = []
    for idx in range(player_count):
        name = raw_names[idx].strip() or f"Player {idx + 1}"
        players.append(Player(id=idx, name=name, color=PLAYER_COLORS[idx]))

    store.reset(players)
    return RedirectResponse(url="/", status_code=303)


@app.post("/quit")
async def quit_game() -> RedirectResponse:
    store.quit(DEFAULT_PLAYERS)
    return RedirectResponse(url="/", status_code=303)


@app.post("/select-territory", response_class=HTMLResponse)
async def select_territory(
    request: Request,
    payload: SelectTerritoryRequest = Depends(select_territory_form),
) -> HTMLResponse:
    store.select_territory(payload.territory_id)
    state = store.get_state()
    return templates.TemplateResponse(
        "partials/game_panel.html",
        {
            "request": request,
            "state": state,
            "game_data": serialize_state(state),
        },
    )


@app.post("/attack", response_class=HTMLResponse)
async def attack(
    request: Request,
    payload: AttackRequest = Depends(attack_form),
) -> HTMLResponse:
    store.attack(payload.attacker_dice, payload.defender_dice)
    state = store.get_state()
    return templates.TemplateResponse(
        "partials/game_panel.html",
        {
            "request": request,
            "state": state,
            "game_data": serialize_state(state),
        },
    )


@app.post("/fortify", response_class=HTMLResponse)
async def fortify(
    request: Request,
    payload: FortifyRequest = Depends(fortify_form),
) -> HTMLResponse:
    store.fortify(payload.troops)
    state = store.get_state()
    return templates.TemplateResponse(
        "partials/game_panel.html",
        {
            "request": request,
            "state": state,
            "game_data": serialize_state(state),
        },
    )


@app.post("/end-phase", response_class=HTMLResponse)
async def end_phase(
    request: Request,
    payload: EndPhaseRequest = Depends(end_phase_form),
) -> HTMLResponse:
    store.end_phase()
    state = store.get_state()
    return templates.TemplateResponse(
        "partials/game_panel.html",
        {
            "request": request,
            "state": state,
            "game_data": serialize_state(state),
        },
    )


def serialize_state(state):
    return {
        "currentPlayer": {
            "id": state.current_player.id,
            "name": state.current_player.name,
            "color": state.current_player.color,
        },
        "phase": state.phase,
        "players": [
            {"id": player.id, "name": player.name, "color": player.color}
            for player in state.players
        ],
        "territories": {
            territory.id: {
                "id": territory.id,
                "owner": territory.owner,
                "troops": territory.troops,
            }
            for territory in state.territory_list()
        },
        "selection": {
            "source": state.selected_source_id,
            "target": state.selected_target_id,
        },
        "reinforcementsRemaining": state.reinforcements_remaining,
        "winnerId": state.winner_id,
        "lastBattle": {
            "attacker": state.last_battle.attacker_rolls,
            "defender": state.last_battle.defender_rolls,
            "attackerLosses": state.last_battle.attacker_losses,
            "defenderLosses": state.last_battle.defender_losses,
        }
        if state.last_battle
        else None,
    }
