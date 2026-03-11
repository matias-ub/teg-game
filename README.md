# TEG Mini

Mobile-first, Risk/TEG-inspired web game MVP built with FastAPI, Jinja2, HTMX, and vanilla JS/CSS.

## Features
- Turn-based phases: reinforce, attack, fortify
- Round structure: all players reinforce, then all players attack/fortify
- Risk-style dice battles
- Adjacent-only attacks and fortify moves
- SVG map with click-to-select territories
- Hot-seat setup with player names
- Victory detection

## Tech Stack
- FastAPI (Python)
- Jinja2 templates
- HTMX (no frontend framework)
- Vanilla JS/CSS
- In-memory game state (MVP)

## Requirements
- Python 3.11+
- uv

## Install and Run
```bash
uv sync
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Or on Windows:
```bat
run_server.bat
```

Open: http://127.0.0.1:8000/

## How to Play
- Start a new game from the main menu and enter player names.
- Reinforce phase: tap owned territories to place troops until reinforcements are used.
- Attack phase: select an owned territory, then select an adjacent enemy territory, then press Attack.
- Fortify phase: select two adjacent owned territories, enter troops to move, then press Move Troops.
- End Phase advances the turn sequence.

## Assets
- SVG map: static/maps/world_map_clean.svg
- Adjacency: adjacency.json

## Notes
- Game state is stored in memory for MVP.
- Victory is declared when a player owns all territories.
