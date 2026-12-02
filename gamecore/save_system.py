"""Версионированное сохранение героя, мира и настроек."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from gamecore.classes import Player
from gamecore.constants import SAVE_DIR, SAVE_VERSION
from gamecore.world import LOCATIONS, WorldState

DEFAULT_SETTINGS = {
    "animations": True,
    "palette": "midnight",
    "compact": False,
    "music": True,
    "music_volume": 80,
    "sfx": True,
}


def _save_dir(directory: str | Path = SAVE_DIR) -> Path:
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_game(
    player: Player,
    world: WorldState,
    directory: str | Path = SAVE_DIR,
    slot: str | None = None,
) -> Path:
    path = _save_dir(directory)
    name = (slot or player.name.lower().replace(" ", "_") or "hero") + ".json"
    filename = path / name
    payload = {
        "version": SAVE_VERSION,
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "player": player.to_dict(),
        "world": world.to_dict(),
    }
    filename.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return filename


def list_saves(directory: str | Path = SAVE_DIR) -> list[Path]:
    path = Path(directory)
    if not path.exists():
        return []
    return sorted(
        path.glob("*.json"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )


def save_info(filename: str | Path) -> dict:
    """Краткая информация для экрана загрузки."""
    filename = Path(filename)
    try:
        data = json.loads(filename.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"name": filename.stem, "level": "?", "location": "?", "date": "?"}
    player = data.get("player", {})
    world = data.get("world", {})
    location = LOCATIONS.get(world.get("location_id", ""), None)
    saved_at = data.get("saved_at", "")
    date = "?"
    if saved_at:
        try:
            date = datetime.fromisoformat(saved_at).strftime("%d.%m %H:%M")
        except ValueError:
            date = saved_at[:16]
    return {
        "name": player.get("name", filename.stem),
        "level": player.get("level", "?"),
        "class": player.get("class", "?"),
        "location": location.name if location else "?",
        "date": date,
        "day": world.get("day", "?"),
    }


def load_game(filename: str | Path) -> tuple[Player, WorldState]:
    data = json.loads(Path(filename).read_text(encoding="utf-8"))
    if "player" in data:
        player_data = data["player"]
        world_data = data.get("world", {})
    else:
        # Совместимость с очень старыми плоскими сохранениями.
        player_data = data
        world_data = data.get("world", {})
    player = Player.from_dict(player_data)
    world = WorldState.from_dict(world_data)
    player.terrain = world.location.terrain
    return player, world


# ---------------------------------------------------------------------------
# Настройки
# ---------------------------------------------------------------------------


def load_settings(directory: str | Path = SAVE_DIR) -> dict:
    path = Path(directory) / "settings.json"
    settings = dict(DEFAULT_SETTINGS)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            try:
                volume = int(data.get("music_volume", 80))
            except (TypeError, ValueError):
                volume = 80
            settings.update(
                {
                    "animations": bool(data.get("animations", True)),
                    "palette": str(data.get("palette", "midnight")),
                    "compact": bool(data.get("compact", False)),
                    "music": bool(data.get("music", True)),
                    "music_volume": max(0, min(100, volume)),
                    "sfx": bool(data.get("sfx", True)),
                }
            )
    except (OSError, ValueError):
        pass
    if settings["palette"] not in ("midnight", "ember", "forest"):
        settings["palette"] = "midnight"
    return settings


def save_settings(settings: dict, directory: str | Path = SAVE_DIR) -> None:
    path = _save_dir(directory) / "settings.json"
    try:
        path.write_text(
            json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except OSError:
        pass
