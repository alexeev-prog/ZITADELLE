"""Curses-интерфейс ZITADELLE: панели, карта, бой и анимации."""

from __future__ import annotations

import curses
import math
import random
from functools import wraps
from random import Random

from gamecore.art import MAP_LINES, MAP_NODES, TITLE, art_width, get_art
from gamecore.classes import Player, make_consumable
from gamecore.constants import (
    ALL_SCHOOLS,
    ARCHETYPE_DATA,
    CLASS_ARCHETYPES,
    CLASS_DATA,
    CLASS_SCHOOLS,
    CLASSES,
    CRAFT_RECIPES,
    ELEMENT_COLORS,
    LORE_ENTRIES,
    MATERIALS,
    ORIGIN_DATA,
    RACE_DATA,
    RACES,
    SKILL_DATA,
    SPELL_DATA,
    SPELL_SCHOOLS,
    STAT_CAP,
    WEATHER_BY_TERRAIN,
    WEATHER_DATA,
)
from gamecore.music import TRACKS, MusicPlayer, SoundPlayer

RACE_OMENS = {
    "человек": "Люди Тандерхейма верят: крепость пала не в день битвы, а в день, когда её защитники начали делить славу.",
    "эльф": "Эльфы Аэлиндала до сих пор слышат в руинах песню, которую пели в ночь предательства.",
    "орк": "Орки говорят: у Тандерхейма нет мёртвых, есть только те, кто ещё не встал.",
    "хоббит": "Хоббиты Люгенбурга прячут в подвалах соль, зерно и одну заветную монету на чёрный день.",
    "гном": "Гномы читают трещины на камне как письма; в трещинах крепости им видится одно слово — «долг».",
    "дварф": "Дварфы вырезают на молотах имена павших; молот без имени считается пустым.",
    "демон": "Демоны Бездны не лгут о пламени. Они лгут только о том, кто первым его зажёг.",
    "полуэльф": "Полуэльфы не принадлежат ни лесу, ни городу, поэтому слышат шёпот обеих сторон.",
    "полуорк": "Полуорки знают: ярость — плохой советчик, но верный клинок.",
    "гоблин": "Гоблины считают, что любая крепость держится на трёх вещах: еде, слухах и запасном выходе.",
    "тифлинг": "Тифлинги не просят у Бездны силы. Они торгуются, зная цену.",
    "кобольд": "Кобольды ставят ловушки даже на собственной кухне; говорят, так спокойнее.",
    "минотавр": "Минотавры помнят лабиринты, которых уже нет; один из них, по слухам, ведёт в подземелья Цитадели.",
    "сатир": "Сатиры утверждают, что печать треснула на той же ноте, что и их древняя песня.",
    "драконорождённый": "Драконорождённые чуют золото и ложь; в Тандерхейме им пахнет и тем и другим.",
    "нежить": "Нежить не помнит своей смерти, но помнит запах крепостной земли.",
}

SCHOOL_OMENS = {
    "огонь": "Пироманты говорят: огонь не прощает того, кто забыл, что он тоже горит.",
    "лёд": "Криоманты хранят молчание; их дыхание оставляет иней на древних рунах.",
    "буря": "Штормоведы слышат гром за несколько дней до грозы; иногда — за несколько лет.",
    "свет": "Свет не всегда милосерден; целители знают: слишком яркий луч оставляет слепых.",
    "тьма": "Тёмные маги платят за силу памятью; чем больше сила, тем меньше они помнят.",
    "природа": "Друиды говорят: лес не воюет, он ждёт, пока враг устанет.",
    "тайна": "Тайные знания не отвечают на вопросы; они учат задавать правильные.",
    "сталь": "Мастера стали повторяют: хороший клинок — это обещание, которое нельзя нарушить.",
    "натиск": "Натиск побеждает только до тех пор, пока не встречает стену, которая умеет ждать.",
    "копьё": "Копейщики держат строй; один сломанный строй — это уже не армия.",
    "охота": "Охотники знают: зверь не злой, он просто голоден; злым бывает человек.",
    "ветер": "Ветряные танцоры не оставляют следов; их противники часто не помнят, где стояли.",
    "соколиный_глаз": "Соколиный глаз видит добычу раньше, чем она видит тень.",
    "тень": "Тени не убивают в спину; они просто оказываются там, где спина не защищена.",
    "яд": "Отравители говорят: яд — это правда, которую слишком долго держали в секрете.",
    "кинжал": "Кинжальщики не спорят о чести; они спорят о дистанции.",
    "ярость": "Берсерки не боятся смерти; они боятся, что бой закончится слишком быстро.",
    "стойкость": "Стойкие не считают удары; они считают вдохи, которые ещё остались.",
    "дикость": "Дикие воины знают: цивилизация заканчивается там, где заканчиваются когти.",
    "кулак": "Кулачные мастера верят: оружие — продолжение руки; рука — продолжение воли.",
    "дыхание": "Дышащие в такт не устают; они просто забывают, что усталость возможна.",
    "поток": "Мастера потока не блокируют удар; они позволяют ему пройти мимо.",
    "токсины": "Токсиколог знает: доза отличается от яда только на одну каплю.",
    "реагенты": "Алхимики говорят: любое чудо — это просто реакция, которую ещё не записали.",
}

from gamecore.gameplay import GameSession
from gamecore.save_system import (
    list_saves,
    load_game,
    load_settings,
    save_game,
    save_info,
    save_settings,
)
from gamecore.world import LOCATIONS, NPCS, WorldState

PALETTE_256 = {
    "midnight": {
        "accent": 81,
        "accent2": 220,
        "frame": 68,
        "hp": 114,
        "mp": 81,
        "xp": 177,
        "gold": 220,
        "danger": 203,
    },
    "ember": {
        "accent": 208,
        "accent2": 227,
        "frame": 166,
        "hp": 114,
        "mp": 81,
        "xp": 177,
        "gold": 220,
        "danger": 203,
    },
    "forest": {
        "accent": 114,
        "accent2": 220,
        "frame": 64,
        "hp": 120,
        "mp": 81,
        "xp": 177,
        "gold": 220,
        "danger": 203,
    },
}

PALETTE_8 = {
    "midnight": {
        "accent": curses.COLOR_CYAN,
        "accent2": curses.COLOR_YELLOW,
        "frame": curses.COLOR_BLUE,
        "hp": curses.COLOR_GREEN,
        "mp": curses.COLOR_CYAN,
        "xp": curses.COLOR_MAGENTA,
        "gold": curses.COLOR_YELLOW,
        "danger": curses.COLOR_RED,
    },
    "ember": {
        "accent": curses.COLOR_YELLOW,
        "accent2": curses.COLOR_RED,
        "frame": curses.COLOR_RED,
        "hp": curses.COLOR_GREEN,
        "mp": curses.COLOR_CYAN,
        "xp": curses.COLOR_MAGENTA,
        "gold": curses.COLOR_YELLOW,
        "danger": curses.COLOR_RED,
    },
    "forest": {
        "accent": curses.COLOR_GREEN,
        "accent2": curses.COLOR_YELLOW,
        "frame": curses.COLOR_GREEN,
        "hp": curses.COLOR_GREEN,
        "mp": curses.COLOR_CYAN,
        "xp": curses.COLOR_MAGENTA,
        "gold": curses.COLOR_YELLOW,
        "danger": curses.COLOR_RED,
    },
}

BASE_8 = {
    "red": curses.COLOR_RED,
    "green": curses.COLOR_GREEN,
    "yellow": curses.COLOR_YELLOW,
    "blue": curses.COLOR_BLUE,
    "cyan": curses.COLOR_CYAN,
    "magenta": curses.COLOR_MAGENTA,
    "white": curses.COLOR_WHITE,
    "gray": curses.COLOR_WHITE,
    "orange": curses.COLOR_YELLOW,
    "purple": curses.COLOR_MAGENTA,
    "teal": curses.COLOR_CYAN,
}

BASE_256 = {
    "red": 203,
    "green": 114,
    "yellow": 220,
    "blue": 68,
    "cyan": 81,
    "magenta": 177,
    "white": 252,
    "gray": 245,
    "orange": 208,
    "purple": 141,
    "teal": 37,
}

ELEMENT_FX = {
    "огонь": (("^", "*", "'"), ("red", "yellow", "orange"), True),
    "лёд": (("*", "+", "."), ("cyan", "white", "blue"), False),
    "природа": (("~", "*", "'"), ("green", "yellow", "teal"), True),
    "электричество": (("/", "\\", "!"), ("yellow", "white", "cyan"), True),
    "металл": (("/", "-", "+"), ("white", "gray", "cyan"), False),
    "яд": (("o", ".", "~"), ("green", "teal", "yellow"), True),
    "кровь": ((".", ",", "*"), ("red", "magenta", "orange"), False),
    "свет": (("+", "*", "."), ("yellow", "white", "gold"), True),
    "тьма": (("#", "x", "."), ("magenta", "purple", "gray"), True),
    "дух": (("`", "'", "."), ("cyan", "teal", "white"), True),
    "физический": (("*", "/", "."), ("white", "gray", "red"), True),
}

EVENT_COLORS = {
    "attack_player": "red",
    "attack_enemy": "yellow",
    "spell_enemy": "magenta",
    "spell_cast": "cyan",
    "study": "cyan",
    "ability": "yellow",
    "charge": "red",
    "damage": "red",
    "dot": "red",
    "heal": "green",
    "heal_enemy": "green",
    "regen": "green",
    "mana": "cyan",
    "shield": "cyan",
    "status": "magenta",
    "status_player": "magenta",
    "status_enemy": "magenta",
    "miss": "gray",
    "dodge": "cyan",
    "block": "blue",
    "victory": "gold",
    "defeat": "red",
    "levelup": "gold",
    "learn": "cyan",
    "loot": "gold",
    "quest": "gold",
    "warning": "yellow",
    "info": "gray",
    "travel": "cyan",
    "weather": "cyan",
    "npc": "cyan",
    "shop": "gold",
    "rest": "green",
    "flee": "cyan",
    "battle": "red",
    "boss": "red",
    "summon": "magenta",
    "fury": "red",
    "equip": "cyan",
    "expire": "gray",
}

ANIMATED = {
    "attack_enemy",
    "spell_enemy",
    "attack_player",
    "ability",
    "heal",
    "heal_enemy",
    "mana",
    "shield",
    "status_player",
    "status_enemy",
    "charge",
    "victory",
    "defeat",
    "levelup",
    "quest",
    "study",
    "loot",
    "summon",
    "fury",
}


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def fit_text(text: str, width: int, ellipsis: str = "…") -> str:
    if width <= 0:
        return ""
    if len(text) <= width:
        return text
    return text[: max(0, width - 1)] + ellipsis


def wrap_text(text: str, width: int) -> list[str]:
    if width <= 1:
        return [text]
    lines: list[str] = []
    current = ""
    for word in text.split():
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current += " " + word
        else:
            lines.append(current)
            current = word
        while len(current) > width:
            lines.append(current[:width])
            current = current[width:]
    if current:
        lines.append(current)
    return lines or [""]


def blocking_modal(method):
    """Диалоги не должны просыпаться по таймеру и перерисовывать фон."""

    @wraps(method)
    def wrapper(self, *args, **kwargs):
        previous = self._timeout_ms
        self.set_timeout(-1)
        try:
            return method(self, *args, **kwargs)
        finally:
            self.set_timeout(previous)

    return wrapper


class GameApp:
    MIN_H = 22
    MIN_W = 80

    def __init__(self, stdscr) -> None:
        self.scr = stdscr
        self.h, self.w = stdscr.getmaxyx()
        self.settings = load_settings()
        self.animations = self.settings.get("animations", True)
        self.palette = self.settings.get("palette", "midnight")
        volume = int(self.settings.get("music_volume", 80))
        self.music = MusicPlayer(
            enabled=bool(self.settings.get("music", True)), volume=volume
        )
        self.sfx = SoundPlayer(
            enabled=bool(self.settings.get("sfx", True)), volume=volume
        )
        self.pair_ids: dict[str, int] = {}

        self.player: Player | None = None
        self.world: WorldState | None = None
        self.session: GameSession | None = None
        self.rng = Random()

        self.running = True
        self.pending_key = None
        self.layout: dict[str, tuple[int, int, int, int]] = {}
        self.menu_index = 0
        self.world_index = 0
        self.battle_index = 0
        self.frame = 0
        self.stars = [
            (random.randint(0, 200), random.randint(0, 200), random.random())
            for _ in range(48)
        ]
        self._preview_key = None
        self._preview = None
        self.music_override: str | None = None
        self._modal_depth = 0
        self._timeout_ms = -1

    # ------------------------------------------------------------------
    # Низкий уровень: размер, цвет, текст
    # ------------------------------------------------------------------

    def update_size(self) -> None:
        try:
            self.h, self.w = self.scr.getmaxyx()
        except curses.error:
            self.h, self.w = 24, 80

    def size_ok(self) -> bool:
        return self.h >= self.MIN_H and self.w >= self.MIN_W

    def setup_colors(self) -> None:
        try:
            curses.start_color()
        except curses.error:
            return
        try:
            curses.use_default_colors()
        except curses.error:
            pass
        self.pair_ids = {}
        colorful = curses.has_colors() and curses.COLORS >= 8
        high = curses.COLORS >= 256
        if high:
            base_bg = 234
            panel_bg = 235
            fg = 252
            dim_fg = 245
            colors = dict(BASE_256)
            colors.update(PALETTE_256.get(self.palette, PALETTE_256["midnight"]))
        elif colorful:
            base_bg = curses.COLOR_BLACK
            panel_bg = curses.COLOR_BLUE
            fg = curses.COLOR_WHITE
            dim_fg = curses.COLOR_WHITE
            colors = dict(BASE_8)
            colors.update(PALETTE_8.get(self.palette, PALETTE_8["midnight"]))
        else:
            base_bg = curses.COLOR_BLACK
            panel_bg = curses.COLOR_BLACK
            fg = curses.COLOR_WHITE
            dim_fg = curses.COLOR_WHITE
            colors = {"accent": curses.COLOR_WHITE, "gold": curses.COLOR_WHITE}

        next_id = 1

        def add(name: str, foreground: int, background: int) -> None:
            nonlocal next_id
            if next_id >= curses.COLOR_PAIRS:
                return
            try:
                curses.init_pair(next_id, foreground, background)
                self.pair_ids[name] = next_id
            except curses.error:
                pass
            next_id += 1

        add("default", fg, base_bg)
        add("panel", fg, panel_bg)
        add("dim", dim_fg, base_bg)
        add("panel_dim", dim_fg, panel_bg)
        add("selected", base_bg, colors.get("accent", fg))
        add("selected_panel", base_bg, colors.get("accent", fg))
        add("warning", base_bg, colors.get("accent2", fg))
        add("shadow", 238 if high else dim_fg, base_bg)
        add("bar_empty", 238 if high else dim_fg, panel_bg)
        for name, color in colors.items():
            add(name, color, base_bg)
            add(f"{name}_panel", color, panel_bg)
        self.accent_name = "accent"
        self.frame_name = "frame" if "frame" in self.pair_ids else "accent"

    def attr(
        self,
        color: str = "default",
        panel: bool = False,
        bold: bool = False,
        dim: bool = False,
        reverse: bool = False,
    ) -> int:
        key = color
        if panel:
            if f"{color}_panel" in self.pair_ids:
                key = f"{color}_panel"
            elif color == "dim":
                key = "panel_dim"
            elif color in ("default", ""):
                key = "panel"
        if key not in self.pair_ids:
            key = "panel" if panel else "default"
        value = curses.color_pair(self.pair_ids.get(key, 0))
        if bold:
            value |= curses.A_BOLD
        if dim:
            value |= curses.A_DIM
        if reverse:
            value |= curses.A_REVERSE
        return value

    def put(
        self,
        y: int,
        x: int,
        text: str,
        color: str = "default",
        panel: bool = False,
        bold: bool = False,
        dim: bool = False,
        reverse: bool = False,
    ) -> None:
        if not text or y < 0 or y >= self.h or x >= self.w:
            return
        if x < 0:
            text = text[-x:]
            x = 0
        if not text or x >= self.w:
            return
        text = text[: max(0, self.w - x)]
        try:
            self.scr.addstr(y, x, text, self.attr(color, panel, bold, dim, reverse))
        except curses.error:
            pass

    def fill(
        self,
        y: int,
        x: int,
        height: int,
        width: int,
        color: str = "default",
        panel: bool = True,
    ) -> None:
        if height <= 0 or width <= 0:
            return
        blank = " " * max(0, width)
        for row in range(y, min(self.h, y + height)):
            self.put(row, x, blank, color, panel=panel)

    def box(
        self,
        y: int,
        x: int,
        height: int,
        width: int,
        title: str = "",
        color: str | None = None,
        double: bool = True,
        fill: bool = True,
    ) -> tuple[int, int, int, int]:
        if height < 2 or width < 4:
            return (y, x, max(0, height - 2), max(0, width - 2))
        if fill:
            self.fill(y, x, height, width, "panel", panel=True)
        frame = color or self.frame_name
        if double:
            tl, tr, bl, br, hz, vt = "╔", "╗", "╚", "╝", "═", "║"
        else:
            tl, tr, bl, br, hz, vt = "┌", "┐", "└", "┘", "─", "│"
        self.put(y, x, tl, frame)
        self.put(y, x + width - 1, tr, frame)
        self.put(y + height - 1, x, bl, frame)
        self.put(y + height - 1, x + width - 1, br, frame)
        self.put(y, x + 1, hz * (width - 2), frame)
        self.put(y + height - 1, x + 1, hz * (width - 2), frame)
        for row in range(y + 1, y + height - 1):
            self.put(row, x, vt, frame)
            self.put(row, x + width - 1, vt, frame)
        if title:
            label = f" {title} "
            available = width - 6
            if available > 2:
                label = fit_text(label, available)
                self.put(y, x + 3, label, "accent", bold=True)
        return (y + 1, x + 1, height - 2, width - 2)

    def outline(
        self, rect: tuple[int, int, int, int], color: str, double: bool = True
    ) -> None:
        y, x, height, width = rect
        if height < 2 or width < 2:
            return
        if double:
            tl, tr, bl, br, hz, vt = "╔", "╗", "╚", "╝", "═", "║"
        else:
            tl, tr, bl, br, hz, vt = "┌", "┐", "└", "┘", "─", "│"
        self.put(y, x, tl, color, bold=True)
        self.put(y, x + width - 1, tr, color, bold=True)
        self.put(y + height - 1, x, bl, color, bold=True)
        self.put(y + height - 1, x + width - 1, br, color, bold=True)
        self.put(y, x + 1, hz * max(0, width - 2), color, bold=True)
        self.put(y + height - 1, x + 1, hz * max(0, width - 2), color, bold=True)
        for row in range(y + 1, y + height - 1):
            self.put(row, x, vt, color, bold=True)
            self.put(row, x + width - 1, vt, color, bold=True)

    def bar(
        self,
        y: int,
        x: int,
        width: int,
        value: float,
        maximum: float,
        color: str,
        panel: bool = True,
    ) -> int:
        if width <= 0:
            return 0
        ratio = clamp(value / maximum if maximum else 0, 0, 1)
        filled = int(round(ratio * width))
        if filled > 0:
            self.put(y, x, "█" * filled, color, panel=panel, bold=True)
        if filled < width:
            self.put(y, x + filled, "░" * (width - filled), "bar_empty", panel=panel)
        return width

    def art(
        self,
        y: int,
        x: int,
        lines: list[str],
        color: str = "accent",
        panel: bool = True,
        max_h: int | None = None,
        max_w: int | None = None,
        center_width: int | None = None,
        colors: list[str] | None = None,
        dim: bool = False,
    ) -> int:
        if not lines:
            return 0
        use = lines[:max_h] if max_h is not None else lines
        natural = max((len(line.rstrip()) for line in use), default=0)
        width = min(natural, max_w) if max_w is not None else natural
        crop = max(0, (natural - width) // 2) if max_w is not None else 0
        offset = 0
        if center_width is not None:
            offset = max(0, (center_width - width) // 2)
        for index, line in enumerate(use):
            text = line.rstrip()
            if max_w is not None and len(text) > max_w:
                text = text[crop : crop + max_w]
            row_color = colors[index % len(colors)] if colors else color
            self.put(y + index, x + offset, text, row_color, panel=panel, dim=dim)
        return width

    def center(
        self,
        y: int,
        text: str,
        color: str = "accent",
        panel: bool = False,
        bold: bool = False,
        dim: bool = False,
    ) -> None:
        self.put(
            y,
            max(0, (self.w - len(text)) // 2),
            text,
            color,
            panel=panel,
            bold=bold,
            dim=dim,
        )

    @staticmethod
    def art_colors(lines: list[str], base: str) -> list[str]:
        """Градиент для арта: блики сверху, тень снизу, основной цвет в середине."""
        total = max(1, len(lines))
        colors = []
        for index in range(total):
            if index < 2:
                colors.append("white" if base not in ("white", "gray") else base)
            elif index >= total - 2:
                colors.append("gray")
            else:
                colors.append(base)
        return colors

    def getkey(self):
        try:
            return self.scr.getch()
        except curses.error:
            return -1

    def getwch(self):
        try:
            return self.scr.get_wch()
        except curses.error:
            return -1

    def set_timeout(self, milliseconds: int) -> None:
        self._timeout_ms = milliseconds
        self.scr.timeout(max(1, milliseconds) if milliseconds >= 0 else -1)

    def wait(self, milliseconds: int) -> bool:
        """Ждёт кадр. Возвращает True, если пользователь пропустил анимацию."""
        previous = self._timeout_ms
        self.set_timeout(milliseconds)
        key = self.getkey()
        self.set_timeout(previous)
        if key == -1:
            return False
        if key == curses.KEY_RESIZE:
            self.update_size()
            return True
        if key not in (10, 13, 27, 32, curses.KEY_ENTER):
            self.pending_key = key
        return True

    def poll_key(self, milliseconds: int):
        """Читает клавишу с таймаутом, не теряя Enter и Esc."""
        previous = self._timeout_ms
        self.set_timeout(milliseconds)
        key = self.getkey()
        self.set_timeout(previous)
        if key == curses.KEY_RESIZE:
            self.update_size()
        return key

    def paint_backdrop(self) -> None:
        if self.session and self.player and self.world:
            self.draw_game()
        else:
            self.fill(0, 0, self.h, self.w, "default", panel=False)

    def notice(self, text: str, color: str = "warning", duration: float = 0.9) -> None:
        self.sfx.play("error" if color in ("red", "yellow", "warning") else "open")
        self.paint_backdrop()
        width = min(self.w - 6, max(40, min(64, len(text) + 8)))
        lines = wrap_text(text, width - 4)
        height = len(lines) + 4
        y = max(1, (self.h - height) // 2)
        x = max(1, (self.w - width) // 2)
        self.box(y, x, height, width, "СООБЩЕНИЕ", "accent")
        for index, line in enumerate(lines):
            self.put(y + 2 + index, x + 2, line, color, bold=True)
        self.scr.refresh()
        self.wait(int(duration * 1000))

    @blocking_modal
    def choose(
        self,
        title: str,
        items: list[dict],
        hint: str = "",
        background: bool = True,
        empty: str = "Пусто.",
    ) -> object:
        index = 0
        offset = 0
        if not items:
            self.notice(empty, "gray")
            return None
        if background:
            self.paint_backdrop()
        else:
            self.scr.erase()
            self.fill(0, 0, self.h, self.w, "default", panel=False)
        while True:
            width = min(self.w - 4, 74)
            height = min(self.h - 4, 20)
            y = (self.h - height) // 2
            x = (self.w - width) // 2
            inner = self.box(y, x, height, width, title, "accent")
            iy, ix, ih, iw = inner
            list_h = max(1, ih - 3)
            offset = min(offset, index)
            if index >= offset + list_h:
                offset = index - list_h + 1
            for row in range(list_h):
                item_index = offset + row
                if item_index >= len(items):
                    break
                item = items[item_index]
                label = fit_text(str(item.get("label", "")), iw - 2)
                selected = item_index == index
                color = str(item.get("color", "white"))
                if item.get("disabled"):
                    color = "gray"
                if selected:
                    self.fill(iy + row, ix, 1, iw, "selected_panel", panel=True)
                    self.put(iy + row, ix, "▶", "selected_panel", panel=True, bold=True)
                    self.put(
                        iy + row, ix + 2, label, "selected_panel", panel=True, bold=True
                    )
                else:
                    self.put(iy + row, ix, " ", "default", panel=True)
                    self.put(iy + row, ix + 2, label, color, panel=True)
            if len(items) > list_h:
                self.put(
                    iy, ix + iw - 1, "▲" if offset > 0 else " ", "gray", panel=True
                )
                self.put(
                    iy + ih - 1,
                    ix + iw - 1,
                    "▼" if offset + list_h < len(items) else " ",
                    "gray",
                    panel=True,
                )
            selected_item = items[index]
            desc = str(selected_item.get("desc", ""))
            footer = hint or "↑↓ выбор · Enter подтвердить · Esc назад"
            if desc:
                self.put(iy + ih - 2, ix, fit_text(desc, iw), "gray", panel=True)
            self.put(iy + ih - 1, ix, fit_text(footer, iw), "dim", panel=True, dim=True)
            self.scr.refresh()
            key = self.getkey()
            if key == -1:
                continue
            if key == curses.KEY_RESIZE:
                self.update_size()
                if background:
                    self.paint_backdrop()
                else:
                    self.scr.erase()
                    self.fill(0, 0, self.h, self.w, "default", panel=False)
                continue
            if key in (curses.KEY_UP, ord("k")):
                index = (index - 1) % len(items)
                self.sfx.play("move")
            elif key in (curses.KEY_DOWN, ord("j")):
                index = (index + 1) % len(items)
                self.sfx.play("move")
            elif key == curses.KEY_PPAGE:
                index = max(0, index - list_h)
                self.sfx.play("move")
            elif key == curses.KEY_NPAGE:
                index = min(len(items) - 1, index + list_h)
                self.sfx.play("move")
            elif key == curses.KEY_HOME:
                index = 0
                self.sfx.play("move")
            elif key == curses.KEY_END:
                index = len(items) - 1
                self.sfx.play("move")
            elif key in (10, 13, curses.KEY_ENTER, 32):
                if not items[index].get("disabled"):
                    self.sfx.play("select")
                    return items[index].get("value")
                self.sfx.play("error")
            elif key in (27, 8, 127):
                self.sfx.play("cancel")
                return None

    @blocking_modal
    def text_screen(
        self,
        title: str,
        lines: list,
        hint: str = "↑↓ прокрутка · Esc назад",
        background: bool = True,
    ) -> None:
        offset = 0
        if background:
            self.paint_backdrop()
        else:
            self.scr.erase()
            self.fill(0, 0, self.h, self.w, "default", panel=False)
        while True:
            width = min(self.w - 4, 92)
            height = self.h - 3
            y = 1
            x = (self.w - width) // 2
            inner = self.box(y, x, height, width, title, "accent")
            iy, ix, ih, iw = inner
            visible = max(1, ih - 1)
            offset = max(0, min(offset, max(0, len(lines) - visible)))
            for row in range(visible):
                line_index = offset + row
                if line_index >= len(lines):
                    break
                entry = lines[line_index]
                if isinstance(entry, tuple):
                    text, color = entry[0], entry[1]
                else:
                    text, color = str(entry), "white"
                self.put(iy + row, ix, fit_text(text, iw - 1), color, panel=True)
            if len(lines) > visible:
                ratio = offset / max(1, len(lines) - visible)
                track = ih
                thumb = max(1, int(track * visible / len(lines)))
                top = int((track - thumb) * ratio)
                for row in range(track):
                    self.put(iy + row, ix + iw - 1, "│", "gray", panel=True, dim=True)
                self.put(iy + top, ix + iw - 1, "█" * 1, "accent", panel=True)
                self.put(iy + top, ix + iw, " ", "default", panel=True)
            self.put(
                iy + ih - 1,
                ix,
                fit_text(
                    f"{hint}  {offset + 1}-{min(len(lines), offset + visible)}/{len(lines)}",
                    iw,
                ),
                "dim",
                panel=True,
                dim=True,
            )
            self.scr.refresh()
            key = self.getkey()
            if key == -1:
                continue
            if key == curses.KEY_RESIZE:
                self.update_size()
                if background:
                    self.paint_backdrop()
                else:
                    self.fill(0, 0, self.h, self.w, "default", panel=False)
                continue
            if key in (curses.KEY_UP, ord("k")):
                offset -= 1
            elif key in (curses.KEY_DOWN, ord("j")):
                offset += 1
            elif key == curses.KEY_PPAGE:
                offset -= visible
            elif key == curses.KEY_NPAGE:
                offset += visible
            elif key == curses.KEY_HOME:
                offset = 0
            elif key == curses.KEY_END:
                offset = len(lines)
            elif key in (27, 8, 127, ord("q")):
                return

    # ------------------------------------------------------------------
    # Главное меню
    # ------------------------------------------------------------------

    def run(self) -> None:
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        self.scr.keypad(True)
        self.set_timeout(-1)
        try:
            curses.set_escdelay(25)
        except (AttributeError, curses.error):
            pass
        self.setup_colors()
        try:
            self.scr.bkgd(" ", self.attr("default"))
        except curses.error:
            pass
        self.main_menu()

    def main_menu(self) -> None:
        self.music.play("menu")
        frame = 0
        saves = list_saves()
        options = [
            ("new", "Новая игра"),
            ("continue", "Продолжить"),
            ("load", "Загрузить"),
            ("lore", "Хроники"),
            ("settings", "Настройки"),
            ("help", "Как играть"),
            ("quit", "Выход"),
        ]
        index = 0
        self.set_timeout(140 if self.animations else -1)
        while self.running:
            if not self.size_ok():
                self.draw_too_small()
                key = self.getkey()
                if key == curses.KEY_RESIZE:
                    self.update_size()
                continue
            self.draw_main_menu(options, index, frame, saves)
            key = self.getkey()
            self.set_timeout(-1)
            if key == -1:
                frame += 1
                self.set_timeout(140 if self.animations else -1)
                continue
            if key == curses.KEY_RESIZE:
                self.update_size()
            elif key in (curses.KEY_UP, ord("w"), ord("k")):
                index = (index - 1) % len(options)
                self.sfx.play("move")
            elif key in (curses.KEY_DOWN, ord("s"), ord("j")):
                index = (index + 1) % len(options)
                self.sfx.play("move")
            elif key in (10, 13, curses.KEY_ENTER, 32):
                self.sfx.play("select")
                self.menu_action(options[index][0], saves)
                saves = list_saves()
                frame = 0
            elif key in (ord("y"), ord("Y")):
                self.cycle_music_theme()
            elif key in (ord("g"), ord("G")):
                self.music_override = None
                self.notice("Музыка снова следует за сценой.", "green", 0.7)
            else:
                hotkeys = {
                    "n": "new",
                    "c": "continue",
                    "l": "load",
                    "x": "lore",
                    "t": "settings",
                    "h": "help",
                    "q": "quit",
                }
                if 0 <= key < 256 and chr(key).lower() in hotkeys:
                    self.menu_action(hotkeys[chr(key).lower()], saves)
                    saves = list_saves()
                    frame = 0
            if self.running:
                self.set_timeout(140 if self.animations else -1)

    def draw_main_menu(
        self, options: list, index: int, frame: int, saves: list
    ) -> None:
        self.fill(0, 0, self.h, self.w, "default", panel=False)
        if self.w >= 96:
            for sx, sy, phase in self.stars:
                x = sx % max(1, self.w)
                y = sy % max(1, max(8, self.h - 4))
                if (frame + int(phase * 10)) % 7 == 0:
                    glyph = "+"
                elif (frame + int(phase * 10)) % 5 == 0:
                    glyph = "*"
                else:
                    glyph = "."
                self.put(y, x, glyph, "gray", dim=True)
        title_width = max((len(line) for line in TITLE), default=0)
        title_y = 1
        title_x = max(0, (self.w - title_width) // 2)
        title_colors = ["cyan", "cyan", "blue", "magenta", "magenta", "gold"]
        self.art(title_y, title_x, TITLE, colors=title_colors, panel=False)
        subtitle = "П Р О К Л Я Т А Я   К Р Е П О С Т Ь"
        self.center(title_y + len(TITLE) + 1, subtitle, "accent2", bold=True)
        quote_color = "gold" if (frame // 12) % 2 == 0 else "accent2"
        self.center(
            title_y + len(TITLE) + 2,
            "Печать треснула. Крепость проснулась.",
            quote_color,
            dim=True,
        )
        menu_w = min(40, self.w - 6)
        menu_h = len(options) + 4
        menu_x = max(2, min(6, (self.w - menu_w) // 2 - 12))
        menu_y = min(self.h - menu_h - 3, title_y + len(TITLE) + 4)
        menu_y = max(9, menu_y)
        inner = self.box(menu_y, menu_x, menu_h, menu_w, "МЕНЮ", "accent")
        iy, ix, ih, iw = inner
        for row in range(ih - 1):
            if row >= len(options):
                break
            action, label = options[row]
            disabled = action == "continue" and not saves
            selected = row == index
            color = "gray" if disabled else "white"
            if selected:
                self.fill(iy + row, ix, 1, iw, "selected_panel", panel=True)
                self.put(iy + row, ix, "▶", "selected_panel", panel=True, bold=True)
                self.put(
                    iy + row,
                    ix + 2,
                    fit_text(label, iw - 2),
                    "selected_panel",
                    panel=True,
                    bold=True,
                )
            else:
                self.put(iy + row, ix, " ", "default", panel=True)
                self.put(iy + row, ix + 2, fit_text(label, iw - 2), color, panel=True)
        if saves:
            last = saves[0]
            info = save_info(last)
            summary = (
                f"Последнее: {info['name']}, {info['level']} ур., {info['location']}"
            )
        else:
            summary = "Сохранений пока нет"
        self.put(iy + ih - 1, ix, fit_text(summary, iw), "gray", panel=True)

        art_key = "castle" if self.w >= 118 and self.h >= 35 else "tower"
        art_lines = get_art(art_key)
        art_x = min(self.w - art_width(art_lines) - 2, menu_x + menu_w + 4)
        art_y = menu_y + max(0, (menu_h - len(art_lines)) // 2)
        if art_x >= menu_x + menu_w:
            if art_key == "castle":
                colors = [
                    "gray",
                    "gray",
                    "cyan",
                    "gray",
                    "blue",
                    "blue",
                    "blue",
                    "cyan",
                    "cyan",
                    "cyan",
                    "blue",
                    "blue",
                    "blue",
                    "gray",
                    "gray",
                    "gray",
                ]
                self.art(art_y, art_x, art_lines, panel=False, colors=colors)
            else:
                colors = [
                    "gray",
                    "gray",
                    "cyan",
                    "blue",
                    "blue",
                    "blue",
                    "blue",
                    "blue",
                    "gray",
                    "gray",
                    "blue",
                    "blue",
                    "blue",
                    "gray",
                ]
                self.art(art_y, art_x, art_lines, panel=False, colors=colors)

        tip_y = min(self.h - 3, menu_y + menu_h + 1)
        tips = [
            "T — карта · E — исследовать · I — сумка · J — журнал",
            "A — атака · M — магия · K — умения · D — защита · F — побег",
        ]
        for offset, line in enumerate(tips):
            if tip_y + offset < self.h - 1:
                self.center(tip_y + offset, line, "gray", dim=True)
        footer = "ZITADELLE" if self.w < 100 else "ZITADELLE · curses edition"
        self.fill(self.h - 1, 0, 1, self.w, "panel", panel=True)
        self.put(self.h - 1, 2, footer, "accent", panel=True, bold=True)
        theme = self.music.track.replace("_", " ")
        theme_text = f"♪ {theme} · Y сменить · G авто"
        if self.w >= 100:
            self.center(self.h - 1, theme_text, "gold", panel=True, dim=True)
            hint = "↑↓ выбор · Enter подтвердить · Q выход"
            self.put(
                self.h - 1, max(2, self.w - len(hint) - 2), hint, "gray", panel=True
            )
        else:
            self.put(
                self.h - 1,
                max(12, 2 + len(footer) + 2),
                fit_text(theme_text, self.w - 14),
                "gold",
                panel=True,
                dim=True,
            )
        self.scr.refresh()

    def menu_action(self, action: str, saves: list) -> None:
        if action == "new":
            self.character_setup()
        elif action == "continue":
            if not saves:
                self.notice("Сохранений пока нет. Начните новую игру.", "yellow", 0.8)
                return
            self.load_selected(saves[0])
        elif action == "load":
            self.load_screen()
        elif action == "lore":
            self.lore_screen()
        elif action == "settings":
            self.settings_screen()
        elif action == "help":
            self.help_screen()
        elif action == "quit":
            self.quit_dialog()

    @blocking_modal
    def lore_screen(self) -> None:
        items = [
            {
                "label": entry["title"],
                "desc": f"{entry['category']} · {entry['short']}",
                "value": entry["id"],
                "color": "gold",
            }
            for entry in LORE_ENTRIES
        ]
        while True:
            selected = self.choose(
                "ХРОНИКИ ТАНДЕРХЕЙМА",
                items,
                "Enter — читать · Esc — назад",
            )
            if selected is None:
                return
            entry = next(
                (item for item in LORE_ENTRIES if item["id"] == selected), None
            )
            if entry is None:
                continue
            lines = [(entry["short"], "cyan"), ("", "white")]
            lines.extend(
                (line, "white") for line in wrap_text(entry["text"], max(24, self.w - 16))
            )
            self.text_screen(
                entry["title"],
                lines,
                "↑↓ прокрутка · Esc — к хроникам",
                background=False,
            )

    def draw_too_small(self) -> None:
        self.fill(0, 0, self.h, self.w, "default", panel=False)
        lines = [
            "ТЕРМИНАЛ СЛИШКОМ МАЛ",
            "",
            f"Нужно минимум {self.MIN_W}×{self.MIN_H}.",
            f"Сейчас {self.w}×{self.h}. Увеличьте окно.",
        ]
        start = max(0, (self.h - len(lines)) // 2)
        for index, line in enumerate(lines):
            self.center(
                start + index, line, "red" if index == 0 else "white", bold=index == 0
            )
        self.scr.refresh()

    # ------------------------------------------------------------------
    # Создание героя
    # ------------------------------------------------------------------

    def preview_player(
        self,
        race: str,
        player_class: str,
        power: int,
        agility: int,
        wisdom: int,
        school: str = "",
        archetype: str = "",
        bonus_spell: str = "",
        endurance: int = 5,
        origin: str = "",
    ) -> Player:
        key = (
            race,
            player_class,
            power,
            agility,
            wisdom,
            endurance,
            school,
            archetype,
            bonus_spell,
            origin,
        )
        if key != self._preview_key:
            self._preview = Player(
                "Герой",
                race,
                player_class,
                power,
                agility,
                wisdom,
                school or None,
                archetype or None,
                bonus_spell or None,
                endurance=endurance,
                origin=origin,
            )
            self._preview_key = key
        return self._preview

    @blocking_modal
    def character_creation(self) -> None:
        name = "Альфанелло"
        cursor = len(name)
        race_index = RACES.index("человек")
        class_index = CLASSES.index("воин")
        stats = {"power": 3, "agility": 3, "wisdom": 3}
        pool = 12
        focus = 0
        fields = 7
        stat_keys = ("power", "agility", "wisdom")
        names = [
            "Альфанелло",
            "Эйран",
            "Морвен",
            "Талия",
            "Грим",
            "Люция",
            "Кай",
            "Нэрис",
        ]

        while True:
            if not self.size_ok():
                self.draw_too_small()
                if self.getkey() == curses.KEY_RESIZE:
                    self.update_size()
                continue
            race = RACES[race_index]
            player_class = CLASSES[class_index]
            used = (stats["power"] - 3) + (stats["agility"] - 3) + (stats["wisdom"] - 3)
            remaining = pool - used
            self.draw_creation(
                name, cursor, focus, race, player_class, stats, remaining
            )
            key = self.getwch()
            if key == -1:
                continue
            if isinstance(key, str):
                if key in ("\n", "\r"):
                    if focus == 6 and remaining == 0:
                        break
                    if remaining != 0 and focus == 6:
                        self.notice(
                            f"Распределите очки: осталось {remaining}.", "yellow", 0.8
                        )
                    else:
                        focus = (focus + 1) % fields
                elif key == "\x1b":
                    return
                elif key in ("\x7f", "\b"):
                    if focus == 0 and cursor > 0:
                        name = name[: cursor - 1] + name[cursor:]
                        cursor -= 1
                elif key == "\t":
                    focus = (focus + 1) % fields
                elif key.isprintable() and focus == 0 and len(name) < 16:
                    name = name[:cursor] + key + name[cursor:]
                    cursor += 1
                elif key.lower() == "r" and focus != 0:
                    name = self.rng.choice(names)
                    cursor = len(name)
                    race_index = self.rng.randrange(len(RACES))
                    class_index = self.rng.randrange(len(CLASSES))
                    stats = {"power": 3, "agility": 3, "wisdom": 3}
                    for _ in range(pool):
                        stats[self.rng.choice(("power", "agility", "wisdom"))] += 1
                continue
            if key == curses.KEY_RESIZE:
                self.update_size()
            elif key in (8, 127, curses.KEY_BACKSPACE):
                if focus == 0 and cursor > 0:
                    name = name[: cursor - 1] + name[cursor:]
                    cursor -= 1
            elif key == 21:
                if focus == 0:
                    name = ""
                    cursor = 0
            elif key == curses.KEY_UP:
                focus = (focus - 1) % fields
            elif key == curses.KEY_DOWN:
                focus = (focus + 1) % fields
            elif key == curses.KEY_LEFT:
                if focus == 0:
                    cursor = max(0, cursor - 1)
                elif focus == 1:
                    race_index = (race_index - 1) % len(RACES)
                elif focus == 2:
                    class_index = (class_index - 1) % len(CLASSES)
                elif focus in (3, 4, 5):
                    stat = stat_keys[focus - 3]
                    if stats[stat] > 3:
                        stats[stat] -= 1
            elif key == curses.KEY_RIGHT:
                if focus == 0:
                    cursor = min(len(name), cursor + 1)
                elif focus == 1:
                    race_index = (race_index + 1) % len(RACES)
                elif focus == 2:
                    class_index = (class_index + 1) % len(CLASSES)
                elif focus in (3, 4, 5):
                    stat = stat_keys[focus - 3]
                    if remaining > 0:
                        stats[stat] += 1
            elif key in (10, 13, curses.KEY_ENTER):
                if focus == 6:
                    if remaining == 0:
                        break
                    self.notice(
                        f"Распределите очки: осталось {remaining}.", "yellow", 0.8
                    )
                else:
                    focus = (focus + 1) % fields
            elif key == 27:
                return

        player = Player(
            name or "Безымянный",
            race,
            player_class,
            stats["power"],
            stats["agility"],
            stats["wisdom"],
        )
        player.pickup(make_consumable("Зелье здоровья"))
        player.pickup(make_consumable("Зелье маны"))
        world = WorldState()
        self.start_game(player, world)

    def draw_creation(
        self,
        name: str,
        cursor: int,
        focus: int,
        race: str,
        player_class: str,
        stats: dict,
        remaining: int,
    ) -> None:
        self.fill(0, 0, self.h, self.w, "default", panel=False)
        self.center(0, "СОЗДАНИЕ ГЕРОЯ", "accent", bold=True)
        left_w = min(38, max(32, self.w // 2 - 4))
        left_x = 2
        top = 2
        height = self.h - 4
        inner = self.box(top, left_x, height, left_w, "ГЕРОЙ", "accent")
        iy, ix, ih, iw = inner
        rows = [
            ("name", "Имя", name),
            ("race", "Раса", RACE_DATA[race]["title"]),
            ("class", "Класс", CLASS_DATA[player_class]["title"]),
            ("points", "Очки", f"{remaining} свободно"),
            ("power", "Сила", str(stats["power"])),
            ("agility", "Ловкость", str(stats["agility"])),
            ("wisdom", "Мудрость", str(stats["wisdom"])),
        ]
        for row_index, (field, label, value) in enumerate(rows):
            if focus <= 2:
                selected = row_index == focus
            elif focus <= 5:
                selected = row_index == focus + 1
            else:
                selected = False
            y = iy + row_index * 2
            if selected:
                self.fill(y, ix, 1, iw, "selected_panel", panel=True)
                self.put(y, ix, "▶", "selected_panel", panel=True, bold=True)
            else:
                self.put(y, ix, " ", "default", panel=True)
            label_color = "gold" if selected else "gray"
            value_color = "selected_panel" if selected else "white"
            self.put(y, ix + 2, f"{label}:", label_color, panel=not selected, bold=True)
            if field == "name":
                shown = name
                prefix = "  "
                if selected:
                    prefix = "  " + shown[:cursor] + "|" + shown[cursor:]
                else:
                    prefix = "  " + shown
                self.put(
                    y + 1,
                    ix + 2,
                    fit_text(prefix, iw - 3),
                    value_color,
                    panel=not selected,
                )
            elif field == "points":
                self.put(
                    y,
                    ix + 14,
                    fit_text(value, iw - 15),
                    "yellow" if remaining else "green",
                    panel=not selected,
                    bold=True,
                )
            elif field in ("race", "class"):
                arrows = f"◀ {value} ▶"
                self.put(
                    y,
                    ix + 14,
                    fit_text(arrows, iw - 15),
                    value_color,
                    panel=not selected,
                    bold=True,
                )
            else:
                bar_width = 10
                filled = max(
                    0, min(bar_width, round((stats[field] - 3) / 12 * bar_width))
                )
                bar = "█" * filled + "░" * (bar_width - filled)
                self.put(y, ix + 14, bar, "hp", panel=not selected)
                self.put(
                    y,
                    ix + 14 + bar_width + 1,
                    f"{stats[field]:>2}",
                    value_color,
                    panel=not selected,
                    bold=True,
                )

        button_y = iy + ih - 5
        if button_y >= iy + 13:
            label = " НАЧАТЬ ПРИКЛЮЧЕНИЕ "
            bx = ix + max(0, (iw - len(label)) // 2)
            if focus == 6:
                self.fill(button_y, ix, 1, iw, "selected_panel", panel=True)
                self.put(button_y, bx, label, "selected_panel", panel=True, bold=True)
            else:
                self.put(button_y, bx, label, "green", panel=True, bold=True)

        hint_y = iy + ih - 2
        hints = [
            "↑↓ поле · ←→ изменить · Enter — далее",
            "R — случайный герой · Esc — назад",
        ]
        for index, line in enumerate(hints):
            if hint_y + index < iy + ih:
                self.put(
                    hint_y + index, ix, fit_text(line, iw), "dim", panel=True, dim=True
                )

        right_x = left_x + left_w + 2
        right_w = self.w - right_x - 2
        if right_w >= 34:
            box = self.box(top, right_x, height, right_w, "ПРЕДПРОСМОТР", "accent")
            py, px, ph, pw = box
            art_lines = get_art(f"class:{player_class}")
            art_h = min(len(art_lines), max(6, ph - 10))
            art_x = px + max(0, (pw - art_width(art_lines)) // 2)
            base_color = CLASS_DATA[player_class]["color"]
            self.art(
                py,
                art_x,
                art_lines,
                base_color,
                panel=True,
                max_h=art_h,
                colors=self.art_colors(art_lines[:art_h], base_color),
            )
            preview = self.preview_player(
                race, player_class, stats["power"], stats["agility"], stats["wisdom"]
            )
            info_y = py + art_h + 1
            class_data = CLASS_DATA[player_class]
            race_data = RACE_DATA[race]
            info = [
                (f"{class_data['title']}: {class_data['desc']}", "white"),
                (f"{race_data['title']}: {race_data['desc']}", "gray"),
                ("", "white"),
                (f"HP {preview.max_hp}   MP {preview.max_mana}", "green"),
                (
                    f"Атака {preview.physical_power():.0f}   Защита {preview.armor:.0f}",
                    "yellow",
                ),
                (
                    f"Крит {preview.crit_chance * 100:.0f}%   Уклон {preview.dodge_chance * 100:.0f}%",
                    "cyan",
                ),
                ("", "white"),
                (race_data["passive"], "gold"),
            ]
            row = 0
            for text, color in info:
                if info_y + row >= py + ph:
                    break
                for line in wrap_text(text, pw - 2) if text else [""]:
                    if info_y + row >= py + ph:
                        break
                    self.put(
                        info_y + row, px, fit_text(line, pw - 2), color, panel=True
                    )
                    row += 1

        footer = "Enter на последнем поле — начать приключение"
        self.fill(self.h - 1, 0, 1, self.w, "panel", panel=True)
        self.put(self.h - 1, 2, fit_text(footer, self.w - 4), "gray", panel=True)
        self.scr.refresh()

    # ------------------------------------------------------------------
    # Загрузка и запуск
    # ------------------------------------------------------------------

    @blocking_modal
    def character_setup(self) -> None:
        name = "Альфанелло"
        cursor = len(name)
        race_index = RACES.index("человек")
        class_index = CLASSES.index("воин")
        archetypes = list(CLASS_ARCHETYPES[CLASSES[class_index]])
        schools = list(CLASS_SCHOOLS[CLASSES[class_index]])
        origins = list(ORIGIN_DATA)
        archetype_index = 0
        origin_index = 0
        school_index = 0
        spell_index = 0
        stats = {"power": 3, "agility": 3, "wisdom": 3, "endurance": 3}
        pool = 13
        focus = 0
        fields = 12
        button_focus = fields - 1
        stat_keys = ("power", "agility", "wisdom", "endurance")
        names = [
            "Альфанелло",
            "Эйран",
            "Морвен",
            "Талия",
            "Грим",
            "Люция",
            "Кай",
            "Нэрис",
        ]

        def options_for(index: int) -> tuple[list[str], list[str]]:
            role = CLASSES[index]
            return list(CLASS_ARCHETYPES[role]), list(CLASS_SCHOOLS[role])

        def current_spells() -> list[str]:
            return list(ALL_SCHOOLS[schools[school_index]]["spells"])

        while True:
            if not self.size_ok():
                self.draw_too_small()
                if self.getkey() == curses.KEY_RESIZE:
                    self.update_size()
                continue
            race = RACES[race_index]
            player_class = CLASSES[class_index]
            archetype = archetypes[archetype_index]
            school = schools[school_index]
            spells = current_spells()
            spell_index %= len(spells)
            used = sum(stats[key] - 3 for key in stat_keys)
            remaining = pool - used
            self.draw_character_setup(
                name,
                cursor,
                focus,
                race,
                player_class,
                archetype,
                origins[origin_index],
                school,
                spells[spell_index],
                stats,
                remaining,
            )
            key = self.getwch()
            if key == -1:
                continue
            if isinstance(key, str) and key in ("\n", "\r"):
                key = 10
            if isinstance(key, str):
                if key == "\x1b":
                    return
                elif key in ("\x7f", "\b"):
                    if focus == 0 and cursor > 0:
                        name = name[: cursor - 1] + name[cursor:]
                        cursor -= 1
                elif key == "\t":
                    focus = (focus + 1) % fields
                elif key.isprintable() and focus == 0 and len(name) < 16:
                    name = name[:cursor] + key + name[cursor:]
                    cursor += 1
                elif key.lower() == "r" and focus != 0:
                    name = self.rng.choice(names)
                    cursor = len(name)
                    race_index = self.rng.randrange(len(RACES))
                    class_index = self.rng.randrange(len(CLASSES))
                    archetypes, schools = options_for(class_index)
                    archetype_index = 0
                    origin_index = self.rng.randrange(len(origins))
                    school_index = 0
                    spell_index = 0
                    stats = {key: 3 for key in stat_keys}
                    for _ in range(pool):
                        available = [key for key in stat_keys if stats[key] < STAT_CAP]
                        stats[self.rng.choice(available)] += 1
                elif key.lower() == "x" and focus != 0:
                    stats = {key: 3 for key in stat_keys}
                elif key in ("+", "=") and focus in (7, 8, 9, 10):
                    stat = stat_keys[focus - 7]
                    if remaining > 0 and stats[stat] < STAT_CAP:
                        stats[stat] += 1
                elif key in ("-", "_") and focus in (7, 8, 9, 10):
                    stat = stat_keys[focus - 7]
                    if stats[stat] > 3:
                        stats[stat] -= 1
                continue
            if key == curses.KEY_RESIZE:
                self.update_size()
            elif key in (8, 127, curses.KEY_BACKSPACE):
                if focus == 0 and cursor > 0:
                    name = name[: cursor - 1] + name[cursor:]
                    cursor -= 1
            elif key == 21:
                if focus == 0:
                    name = ""
                    cursor = 0
            elif key == curses.KEY_UP:
                focus = (focus - 1) % fields
            elif key == curses.KEY_DOWN:
                focus = (focus + 1) % fields
            elif key == curses.KEY_LEFT:
                if focus == 0:
                    cursor = max(0, cursor - 1)
                elif focus == 1:
                    race_index = (race_index - 1) % len(RACES)
                elif focus == 2:
                    class_index = (class_index - 1) % len(CLASSES)
                    archetypes, schools = options_for(class_index)
                    archetype_index = 0
                    school_index = 0
                    spell_index = 0
                elif focus == 3:
                    archetype_index = (archetype_index - 1) % len(archetypes)
                elif focus == 4:
                    origin_index = (origin_index - 1) % len(origins)
                elif focus == 5:
                    school_index = (school_index - 1) % len(schools)
                    spell_index = 0
                elif focus == 6:
                    spell_index = (spell_index - 1) % len(spells)
                elif focus in (7, 8, 9, 10):
                    stat = stat_keys[focus - 7]
                    if stats[stat] > 3:
                        stats[stat] -= 1
            elif key == curses.KEY_RIGHT:
                if focus == 0:
                    cursor = min(len(name), cursor + 1)
                elif focus == 1:
                    race_index = (race_index + 1) % len(RACES)
                elif focus == 2:
                    class_index = (class_index + 1) % len(CLASSES)
                    archetypes, schools = options_for(class_index)
                    archetype_index = 0
                    school_index = 0
                    spell_index = 0
                elif focus == 3:
                    archetype_index = (archetype_index + 1) % len(archetypes)
                elif focus == 4:
                    origin_index = (origin_index + 1) % len(origins)
                elif focus == 5:
                    school_index = (school_index + 1) % len(schools)
                    spell_index = 0
                elif focus == 6:
                    spell_index = (spell_index + 1) % len(spells)
                elif focus in (7, 8, 9, 10):
                    stat = stat_keys[focus - 7]
                    if remaining > 0 and stats[stat] < STAT_CAP:
                        stats[stat] += 1
            elif key in (10, 13, curses.KEY_ENTER):
                if focus == button_focus:
                    if remaining == 0:
                        break
                    choice = self.choose(
                        "НЕРАСПРЕДЕЛЁННЫЕ ОЧКИ",
                        [
                            {
                                "label": "Распределить автоматически и начать",
                                "desc": "Оставшиеся очки разойдутся по характеристикам.",
                                "value": "auto",
                                "color": "green",
                            },
                            {
                                "label": "Вернуться и распределить вручную",
                                "desc": "Остаться на экране создания героя.",
                                "value": "back",
                                "color": "gray",
                            },
                        ],
                        f"Осталось {remaining} очков · Enter — выбрать · Esc — назад",
                    )
                    if choice == "auto":
                        while remaining > 0:
                            available = [
                                key for key in stat_keys if stats[key] < STAT_CAP
                            ]
                            if not available:
                                break
                            stats[self.rng.choice(available)] += 1
                            remaining -= 1
                        break
                    continue
                else:
                    focus = (focus + 1) % fields
            elif key == 27:
                return

        player = Player(
            name or "Безымянный",
            race,
            player_class,
            stats["power"],
            stats["agility"],
            stats["wisdom"],
            school,
            archetype,
            spells[spell_index],
            endurance=stats["endurance"],
            origin=origins[origin_index],
        )
        player.pickup(make_consumable("Зелье здоровья"))
        player.pickup(make_consumable("Зелье маны"))
        self.intro_scene(player)
        world = WorldState()
        self.start_game(player, world)

    @staticmethod
    def _intro_action(key) -> str:
        if key == -1:
            return ""
        if key in (27, ord("q")):
            return "skip"
        if key in (10, 13, 32, curses.KEY_ENTER):
            return "next"
        return "fast"

    def _intro_particles(
        self, x: int, width: int, color: str, symbols: str, seed: int, phase: int
    ) -> None:
        left = max(0, x - 1)
        right = min(self.w, x + width + 1)
        if left < 2 and self.w - right < 2:
            return
        self.fill(1, 0, max(0, self.h - 2), left, "default", panel=False)
        self.fill(
            1, right, max(0, self.h - 2), max(0, self.w - right), "default", panel=False
        )
        rng = Random(seed * 131 + phase)
        for _ in range(12):
            side = rng.choice(("left", "right"))
            if side == "left" and left > 2:
                px = rng.randrange(1, left)
            elif side == "right" and right < self.w - 1:
                px = rng.randrange(right, self.w - 1)
            else:
                continue
            py = rng.randrange(1, max(2, self.h - 2))
            self.put(py, px, rng.choice(symbols), color, panel=False, dim=True)

    def _intro_footer(
        self,
        frame: tuple[int, int, int, int],
        index: int,
        total: int,
        color: str,
        phase: int,
    ) -> None:
        iy, ix, ih, iw = frame
        bar_width = 14
        filled = max(1, round(bar_width * index / max(1, total)))
        bar = "█" * filled + "░" * (bar_width - filled)
        self.put(
            iy + ih - 1, ix, f"{bar} {index}/{total}", color, panel=True, bold=True
        )
        prompt = "Enter — далее · Esc — пропустить"
        prompt = fit_text(prompt, max(0, iw - bar_width - 4))
        self.put(
            iy + ih - 1,
            ix + iw - len(prompt),
            prompt,
            "white" if phase % 2 == 0 else "dim",
            panel=True,
            dim=phase % 2 == 1,
        )

    def _intro_type_line(
        self, y: int, x: int, line: str, width: int, frame: tuple[int, int, int, int]
    ) -> str:
        if not line:
            return ""
        shown = ""
        for index, char in enumerate(line):
            shown += char
            if index % 2:
                continue
            self.put(y, x, fit_text(shown + "▌", width), "white", panel=True)
            self.scr.refresh()
            action = self._intro_action(self.poll_key(3))
            if action:
                if action == "fast":
                    self.put(y, x, fit_text(line, width), "white", panel=True)
                    return "fast"
                return action
        self.put(y, x, fit_text(line, width), "white", panel=True)
        return ""

    def show_intro_scene(self, index: int, total: int, scene: dict) -> str:
        color = scene["color"]
        symbols = {
            "ash": "·*.",
            "fog": "~`",
            "runes": "+*",
            "motes": "·o",
            "embers": "*.",
            "rain": "/|",
            "stars": ".*+",
        }.get(scene.get("ambient", "stars"), ".*")
        width = min(self.w - 4, 96)
        height = self.h - 4
        x = (self.w - width) // 2
        self.fill(0, 0, self.h, self.w, "default", panel=False)
        frame = self.box(1, x, height, width, "ХРОНИКА ТАНДЕРХЕЙМА", "accent")
        iy, ix, ih, iw = frame
        self._intro_particles(x, width, color, symbols, index, 0)
        roman = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")
        chapter = roman[index - 1] if index <= len(roman) else str(index)
        self.put(
            iy,
            ix,
            f"ГЛАВА {chapter} / {roman[total - 1] if total <= len(roman) else total}",
            color,
            panel=True,
            bold=True,
        )
        self.put(
            iy + 1,
            ix + max(0, (iw - len(scene["title"])) // 2),
            scene["title"],
            color,
            panel=True,
            bold=True,
        )
        art_lines = get_art(scene["art"])
        art_h = min(len(art_lines), max(6, ih - 17))
        art_y = iy + 3
        art_x = ix + max(0, (iw - art_width(art_lines)) // 2)
        art_colors = self.art_colors(art_lines[:art_h], color)
        fast = not self.animations
        action = ""
        if not fast:
            for row in range(min(art_h, len(art_lines))):
                self.put(
                    art_y + row,
                    art_x,
                    art_lines[row].rstrip(),
                    art_colors[row],
                    panel=True,
                )
                if row % 2 == 0:
                    self.scr.refresh()
                    action = self._intro_action(self.poll_key(10))
                    if action:
                        if action in ("skip", "next"):
                            return action
                        if action == "fast":
                            fast = True
                            break
        if fast:
            self.art(
                art_y,
                art_x,
                art_lines,
                color,
                panel=True,
                max_h=art_h,
                colors=art_colors,
            )
            self.scr.refresh()

        text_y = art_y + art_h + 1
        max_y = iy + ih - 2
        lines: list[str] = []
        for paragraph in scene["lines"]:
            lines.extend(wrap_text(paragraph, max(12, iw - 2)))
            lines.append("")
        if lines and not lines[-1]:
            lines.pop()
        lines = lines[: max(0, max_y - text_y)]
        if not fast:
            for row, line in enumerate(lines):
                if not self.scr:
                    break
                action = self._intro_type_line(text_y + row, ix, line, iw - 2, frame)
                if action:
                    if action in ("skip", "next"):
                        return action
                    if action == "fast":
                        fast = True
                        break
        if fast:
            for row, line in enumerate(lines):
                if text_y + row >= max_y:
                    break
                self.put(text_y + row, ix, fit_text(line, iw - 2), "white", panel=True)
            self.scr.refresh()

        phase = 0
        while True:
            if self.animations:
                self._intro_particles(x, width, color, symbols, index, phase)
            self._intro_footer(frame, index, total, color, phase)
            self.scr.refresh()
            action = self._intro_action(self.poll_key(420))
            if action in ("skip", "next", "fast"):
                return action if action == "skip" else "next"
            phase += 1

    @blocking_modal
    def intro_scene(self, player: Player) -> None:
        """Восемь глав вступления с анимацией; Esc пропускает."""
        self.music.play("intro")
        self.sfx.play("theme")
        race_data = RACE_DATA[player.race]
        class_data = CLASS_DATA[player.player_class]
        school_data = ALL_SCHOOLS[player.school]
        arch_data = ARCHETYPE_DATA[player.archetype]
        origin_data = ORIGIN_DATA.get(
            player.origin,
            {"title": "Безымянный", "short": "без рода", "lore": ""},
        )
        scenes = [
            {
                "title": "СОЛЬ И КАМЕНЬ",
                "art": "castle",
                "color": "gold",
                "ambient": "ash",
                "lines": [
                    "Тандерхейм заложили в 412 году от Основания. Инженер Ортан Вейл нашёл под холмом соляной шов и убедил семь домов, что крепость окупится за одно поколение.",
                    "Соль держала дороги, дороги держали караваны, караваны держали семь домов. Крепость была не святыней, а сделкой — с мостом, гарнизоном и счётной книгой.",
                    "Когда соль просела, трещины пошли по фундаменту. Но первым треснул не камень. Треснуло слово.",
                ],
            },
            {
                "title": "СЕМЬ ПЕЧАТЕЙ",
                "art": "seal",
                "color": "blue",
                "ambient": "runes",
                "lines": [
                    "Договор Семи Печатей не запирал тьму. Он фиксировал доли: кто платит за мост, кто кормит гарнизон, кто отвечает за Соляной тракт.",
                    "Каждый дом оставил в печати имя. Не подпись и не кровь — имя. Сборщики говорят, что имя в договоре живёт дольше человека.",
                    "Когда дом Аэлиндала отказался платить, трещина прошла по буквам. С тех пор крепость собирает долг не золотом. Именами.",
                ],
            },
            {
                "title": "ДОМ АЭЛИНДАЛА",
                "art": "ruins",
                "color": "cyan",
                "ambient": "fog",
                "lines": [
                    "Архонт Ирма Эйлен объявила договор кабальным и заперла мост. Она хотела спасти город от поборов.",
                    "Канцлер Тарн открыл ворота людям короля, но не спас ни город, ни себя. В зале совета остался расколотый герб.",
                    "Руины Аэлиндала не прокляты. Они просто помнят, чем заканчивается попытка выйти из долга, не заплатив.",
                ],
            },
            {
                "title": "СБОРЩИКИ ИМЁН",
                "art": "skull",
                "color": "magenta",
                "ambient": "motes",
                "lines": [
                    "Те, кого в Люгенбурге зовут некромантами, называют себя сборщиками. Они приходят с книгой, а не с косой.",
                    "Пепельная мать учит: мёртвые возвращаются не из злобы. Они возвращаются за невыплаченным — и забирают то, что осталось.",
                    "Теперь на кладбище поднимаются те, чьи имена вычеркнули из книг. Сборщики говорят, что это не армия. Это очередь.",
                ],
            },
            {
                "title": "ПОСЛЕДНИЙ ОГОНЬ",
                "art": "throne",
                "color": "orange",
                "ambient": "embers",
                "lines": [
                    "Люгенбург держится на семи опорах Старого моста. Капитан Рейн держит стражу, летописец Аврелий — имена, трактирщик — долги.",
                    "В Нижнем городе не спрашивают, откуда пришёл путник, если он платит за ночлег. Здесь можно купить карту, слух и молчание.",
                    "Когда ворота закрывают, город становится похож на сундук: снаружи дорого, внутри тесно. Но огонь ещё горит.",
                ],
            },
            {
                "title": "ПЯТЬ ДОРОГ",
                "art": "map",
                "color": "green",
                "ambient": "fog",
                "lines": [
                    "От Люгенбурга расходятся пять дорог. Северная ведёт в Вельс, к Коллегии. Восточная — в Марроу, к серебряным шахтам.",
                    "Южная — в Кельн, речной порт, где соль меняют на лес. Западная — к Штормовому перевалу, где погода решает, кто дойдёт.",
                    "Пятая, Старая, давно заросла. На картах её рисуют пунктиром. Именно она ведёт к Тандерхейму.",
                ],
            },
            {
                "title": "У ВОРОТ",
                "art": "road",
                "color": "green",
                "ambient": "rain",
                "lines": [
                    "Дорога в Тандерхейм начинается у ворот Люгенбурга. Она помнит больше путников, чем любая книга.",
                    "Три слуха ходят о крепости: там спит сокровище, там спит проклятие, там спит тот, кто ждал тебя. Проверять придётся самому.",
                    "Герои не появляются из легенд. Они входят в них — с долгами, привычками и чужими именами за спиной.",
                ],
            },
            {
                "title": "ПРОБУЖДЕНИЕ",
                "art": f"class:{player.player_class}",
                "color": class_data["color"],
                "ambient": "stars",
                "lines": [
                    f"{player.name}, {race_data['title']} · {class_data['title']} · {origin_data['title']}.",
                    f"{origin_data['lore']}",
                    f"{RACE_OMENS.get(player.race, '')} {SCHOOL_OMENS.get(player.school, '')}",
                    f"{arch_data['title']}: {arch_data['desc']}",
                    "Ты не герой пророчества. Ты — новый голос в счёте. Впереди — крепость, которая слишком долго ждала.",
                ],
            },
        ]
        for index, scene in enumerate(scenes, 1):
            if not self.size_ok():
                return
            action = self.show_intro_scene(index, len(scenes), scene)
            if action == "skip":
                return
        self.notice("Хроника окончена. Ворота Люгенбурга открыты.", "gold", 0.9)

    def draw_character_setup(
        self,
        name: str,
        cursor: int,
        focus: int,
        race: str,
        player_class: str,
        archetype: str,
        origin: str,
        school: str,
        spell: str,
        stats: dict,
        remaining: int,
    ) -> None:
        self.fill(0, 0, self.h, self.w, "default", panel=False)
        self.center(0, "СОЗДАНИЕ ГЕРОЯ", "accent", bold=True)
        left_w = min(48, max(38, self.w // 2 - 3))
        left_x = 2
        top = 2
        height = self.h - 4
        inner = self.box(top, left_x, height, left_w, "ГЕРОЙ", "accent")
        iy, ix, ih, iw = inner
        arch_data = ARCHETYPE_DATA[archetype]
        origin_data = ORIGIN_DATA[origin]
        school_data = ALL_SCHOOLS[school]
        spell_label = "Приём" if school_data.get("kind") == "martial" else "Заклинание"
        rows = [
            ("name", "Имя", name),
            ("race", "Раса", RACE_DATA[race]["title"]),
            ("class", "Класс", CLASS_DATA[player_class]["title"]),
            ("archetype", "Архетип", arch_data["title"]),
            ("origin", "Происхождение", origin_data["title"]),
            ("school", "Школа", school_data["name"]),
            ("spell", spell_label, SPELL_DATA[spell]["name"]),
            ("power", "Сила", str(stats["power"])),
            ("agility", "Ловкость", str(stats["agility"])),
            ("wisdom", "Мудрость", str(stats["wisdom"])),
            ("endurance", "Выносливость", str(stats["endurance"])),
            ("points", f"Очки (макс {STAT_CAP})", f"{remaining} свободно"),
        ]
        value_x = ix + 18
        for row_index, (field, label, value) in enumerate(rows):
            selected = row_index == focus and field != "points"
            y = iy + row_index
            if selected:
                self.fill(y, ix, 1, iw, "selected_panel", panel=True)
                self.put(y, ix, "▶", "selected_panel", panel=True, bold=True)
            else:
                self.put(y, ix, " ", "default", panel=True)
            label_color = "gold" if selected else "gray"
            value_color = "selected_panel" if selected else "white"
            self.put(y, ix + 2, f"{label}:", label_color, panel=not selected, bold=True)
            if field == "name":
                shown = "  " + (
                    name[:cursor] + "|" + name[cursor:] if selected else name
                )
                self.put(
                    y,
                    value_x,
                    fit_text(shown, iw - 19),
                    value_color,
                    panel=not selected,
                )
            elif field == "points":
                self.put(
                    y,
                    value_x,
                    fit_text(value, iw - 19),
                    "yellow" if remaining else "green",
                    panel=not selected,
                    bold=True,
                )
            elif field in ("race", "class", "archetype", "origin", "school", "spell"):
                self.put(
                    y,
                    value_x,
                    fit_text(f"◀ {value} ▶", iw - 19),
                    value_color,
                    panel=not selected,
                    bold=True,
                )
            else:
                bar_width = 10
                filled = max(
                    0,
                    min(
                        bar_width,
                        round((stats[field] - 3) / (STAT_CAP - 3) * bar_width),
                    ),
                )
                self.put(
                    y,
                    value_x,
                    "█" * filled + "░" * (bar_width - filled),
                    "hp",
                    panel=not selected,
                )
                self.put(
                    y,
                    value_x + bar_width + 1,
                    f"{stats[field]:>2}",
                    value_color,
                    panel=not selected,
                    bold=True,
                )

        button_y = iy + ih - 3
        label = (
            " НАЧАТЬ ПРИКЛЮЧЕНИЕ "
            if remaining == 0
            else f" РАСПРЕДЕЛИТЕ {remaining} ОЧКОВ "
        )
        bx = ix + max(0, (iw - len(label)) // 2)
        if focus == 10:
            self.fill(button_y, ix, 1, iw, "selected_panel", panel=True)
            self.put(button_y, bx, label, "selected_panel", panel=True, bold=True)
        else:
            self.put(
                button_y,
                bx,
                label,
                "green" if remaining == 0 else "yellow",
                panel=True,
                bold=True,
            )

        hint_y = iy + ih - 2
        hints = [
            "↑↓ поле · ←→ изменить · +/- очки",
            "R — случайный · X — сброс · Esc — назад",
        ]
        for index, line in enumerate(hints):
            if hint_y + index < iy + ih:
                self.put(
                    hint_y + index, ix, fit_text(line, iw), "dim", panel=True, dim=True
                )

        right_x = left_x + left_w + 2
        right_w = self.w - right_x - 2
        if right_w < 36:
            self.scr.refresh()
            return
        class_data = CLASS_DATA[player_class]
        race_data = RACE_DATA[race]
        box = self.box(top, right_x, height, right_w, "ПОРТРЕТ ГЕРОЯ", "accent")
        py, px, ph, pw = box
        art_area = min(23, max(13, ph - 9))
        class_lines = get_art(f"class:{player_class}")
        race_lines = get_art(f"race:{race}")
        school_lines = get_art(f"school:{school}")
        arch_lines = get_art(f"archetype:{archetype}")
        side_w = max(art_width(race_lines), art_width(school_lines))
        if pw < 52:
            race_lines = []
            school_lines = []
            side_w = 0
        max_center = max(12, pw - 2 * (side_w + 3)) if side_w else pw - 2
        class_w = min(art_width(class_lines), max_center)
        class_h = min(len(class_lines), max(6, art_area - 6))
        class_x = px + max(0, (pw - class_w) // 2)
        if race_lines:
            self.put(py, px + 1, "РАСА", "dim", panel=True, dim=True)
            self.art(
                py + 1,
                px + 1,
                race_lines,
                race_data["color"],
                panel=True,
                max_h=7,
                colors=self.art_colors(race_lines[:7], race_data["color"]),
            )
        if school_lines:
            self.put(py, px + pw - 7, "ШКОЛА", "dim", panel=True, dim=True)
            school_x = px + pw - 1 - art_width(school_lines)
            self.art(
                py + 1,
                school_x,
                school_lines,
                school_data["color"],
                panel=True,
                max_h=7,
                colors=self.art_colors(school_lines[:7], school_data["color"]),
            )
        self.art(
            py + 2,
            class_x,
            class_lines,
            class_data["color"],
            panel=True,
            max_h=class_h,
            max_w=class_w,
            colors=self.art_colors(class_lines[:class_h], class_data["color"]),
        )
        if arch_lines:
            arch_w = art_width(arch_lines)
            arch_x = px + max(0, (pw - arch_w) // 2)
            arch_y = py + art_area - len(arch_lines)
            self.put(
                arch_y - 1,
                px + max(0, (pw - 7) // 2),
                "АРХЕТИП",
                "dim",
                panel=True,
                dim=True,
            )
            self.art(
                arch_y,
                arch_x,
                arch_lines,
                arch_data["color"],
                panel=True,
                colors=self.art_colors(arch_lines, arch_data["color"]),
            )
        preview = self.preview_player(
            race,
            player_class,
            stats["power"],
            stats["agility"],
            stats["wisdom"],
            school,
            archetype,
            spell,
            endurance=stats["endurance"],
            origin=origin,
        )
        info_y = py + art_area + 1
        info = [
            (f"{race_data['title']} · {class_data['title']} · {origin_data['short']}", "gold"),
            (origin_data["desc"], "white"),
            (race_data["desc"], "gray"),
            (f"{arch_data['title']}: {arch_data['desc']}", arch_data["color"]),
            (
                f"Школа {school_data['name']}: {school_data['desc']}",
                school_data["color"],
            ),
            (
                f"{spell_label}: {SPELL_DATA[spell]['name']} — {SPELL_DATA[spell]['desc']}",
                "gold",
            ),
            (
                f"HP {preview.max_hp} MP {preview.max_mana} · Сил {preview.power} Лов {preview.agility} Муд {preview.wisdom} Вын {preview.endurance}",
                "green",
            ),
            (
                f"Атака {preview.physical_power():.0f}   Крит {preview.crit_chance * 100:.0f}%   Уклон {preview.dodge_chance * 100:.0f}%",
                "cyan",
            ),
            (f"Старт: {', '.join(s.name for s in preview.spells.values())}", "gray"),
        ]
        for offset, (line, color) in enumerate(info):
            if info_y + offset >= py + ph:
                break
            self.put(info_y + offset, px, fit_text(line, pw), color, panel=True)
        self.scr.refresh()

    def load_screen(self) -> None:
        saves = list_saves()
        while True:
            if not saves:
                self.notice("Сохранений пока нет. Создайте героя.", "yellow", 0.9)
                return
            items = []
            for path in saves:
                info = save_info(path)
                items.append(
                    {
                        "label": f"{info['name']} · {info['level']} ур. · {info['class']}",
                        "desc": f"{info['location']} · день {info['day']} · {info['date']}",
                        "value": path,
                        "color": "white",
                    }
                )
            selected = self.choose(
                "ЗАГРУЗИТЬ ИГРУ", items, "Enter — загрузить · Esc — назад"
            )
            if selected is None:
                return
            self.load_selected(selected)
            return

    def load_selected(self, path) -> None:
        try:
            player, world = load_game(path)
        except (OSError, ValueError, KeyError, TypeError) as error:
            self.notice(f"Не удалось загрузить: {error}", "red", 1.2)
            return
        self.start_game(player, world, autosave=False)

    def start_game(
        self, player: Player, world: WorldState, autosave: bool = True
    ) -> None:
        self.player = player
        self.world = world
        self.session = GameSession(player, world, self.rng)
        self.world_index = 0
        self.battle_index = 0
        self.player.terrain = world.location.terrain
        if autosave:
            try:
                save_game(player, world)
            except OSError:
                pass
        self.session.emit("info", f"{player.name} вступает в Тандерхейм.")
        self.game_loop()

    @blocking_modal
    def settings_screen(self) -> None:
        index = 0
        while True:
            self.fill(0, 0, self.h, self.w, "default", panel=False)
            width = min(68, self.w - 8)
            height = 18
            x = (self.w - width) // 2
            y = max(2, (self.h - height) // 2)
            inner = self.box(y, x, height, width, "НАСТРОЙКИ", "accent")
            iy, ix, ih, iw = inner
            rows = [
                ("Анимации", "включены" if self.animations else "выключены"),
                (
                    "Палитра",
                    {"midnight": "Полночь", "ember": "Уголь", "forest": "Лес"}[
                        self.palette
                    ],
                ),
                (
                    "Музыка",
                    "выключена"
                    if not self.music.enabled
                    else ("включена" if self.music.available else "нет плеера"),
                ),
                ("Громкость", f"{self.music.volume}%"),
                ("Звуки", "включены" if self.sfx.enabled else "выключены"),
            ]
            for row_index, (label, value) in enumerate(rows):
                selected = row_index == index
                if selected:
                    self.fill(
                        iy + row_index * 2, ix, 1, iw, "selected_panel", panel=True
                    )
                prefix = "▶ " if selected else "  "
                self.put(
                    iy + row_index * 2,
                    ix,
                    prefix,
                    "selected_panel" if selected else "default",
                    panel=not selected,
                    bold=selected,
                )
                self.put(
                    iy + row_index * 2,
                    ix + 2,
                    f"{label}:",
                    "selected_panel" if selected else "gray",
                    panel=not selected,
                    bold=True,
                )
                self.put(
                    iy + row_index * 2,
                    ix + 20,
                    f"◀ {value} ▶",
                    "selected_panel" if selected else "white",
                    panel=not selected,
                    bold=True,
                )
            self.put(
                iy + ih - 2,
                ix,
                "←→ или Enter — изменить · Esc — назад",
                "dim",
                panel=True,
                dim=True,
            )
            self.put(
                iy + ih - 1,
                ix,
                "Настройки сохраняются автоматически",
                "gray",
                panel=True,
            )
            self.scr.refresh()
            key = self.getkey()
            if key == -1:
                continue
            if key == curses.KEY_RESIZE:
                self.update_size()
            elif key == curses.KEY_UP:
                index = (index - 1) % len(rows)
                self.sfx.play("move")
            elif key == curses.KEY_DOWN:
                index = (index + 1) % len(rows)
                self.sfx.play("move")
            elif key in (
                curses.KEY_LEFT,
                curses.KEY_RIGHT,
                10,
                13,
                curses.KEY_ENTER,
                32,
            ):
                if index == 0:
                    self.animations = not self.animations
                    self.settings["animations"] = self.animations
                    self.sfx.play("select")
                elif index == 1:
                    palettes = ["midnight", "ember", "forest"]
                    direction = -1 if key == curses.KEY_LEFT else 1
                    self.palette = palettes[
                        (palettes.index(self.palette) + direction) % len(palettes)
                    ]
                    self.settings["palette"] = self.palette
                    self.setup_colors()
                    try:
                        self.scr.bkgd(" ", self.attr("default"))
                    except curses.error:
                        pass
                    self.sfx.play("select")
                elif index == 2:
                    self.music.toggle()
                    self.settings["music"] = self.music.enabled
                    self.sfx.play("select")
                elif index == 3:
                    direction = -1 if key == curses.KEY_LEFT else 1
                    volume = max(0, min(100, self.music.volume + direction * 10))
                    self.music.set_volume(volume)
                    self.sfx.set_volume(volume)
                    self.settings["music_volume"] = volume
                    self.sfx.play("move")
                else:
                    self.sfx.enabled = not self.sfx.enabled
                    self.settings["sfx"] = self.sfx.enabled
                    self.sfx.play("select")
                save_settings(self.settings)
            elif key in (27, ord("q")):
                self.sfx.play("cancel")
                return

    def help_screen(self) -> None:
        lines = [
            ("УПРАВЛЕНИЕ В МИРЕ", "gold"),
            "T — карта и путешествие        E — исследовать",
            "N — разговор с NPC             M — магазин (город)",
            "R — отдых (город)              K — ремесло (город)",
            "U — учёба (Коллегия магов)     I — инвентарь",
            "J — журнал заданий             C — лист героя",
            "S — сохранить                 B — музыка",
            "Y — сменить тему              G — автотема",
            "-/+ — громкость",
            "? — помощь                     Q — выход",
            "",
            ("УПРАВЛЕНИЕ В БОЮ", "gold"),
            "A — атака                      M — заклинания",
            "K — умения класса              I — предметы",
            "D — защита                     F — побег",
            "V — анализ врага               Enter — выбрать в списке",
            "",
            ("БОЙ", "gold"),
            "У врага видно намерение. «Готовит» означает сильный удар:",
            "защита снижает его урон почти вдвое. Крит зависит от ловкости,",
            "уклонение — тоже. Броня смягчает физический урон.",
            "",
            ("СТИХИИ", "gold"),
            "Кольцо: огонь → лёд → природа → электричество → металл → яд →",
            "кровь → свет → тьма → дух → огонь. Сильная стихия наносит 1.5x,",
            "слабая — 0.67x. Анализ (V) показывает слабости врага.",
            "",
            ("ЭФФЕКТЫ", "gold"),
            "Яд, горение и кровотечение снимают здоровье каждый ход.",
            "Заморозка и оглушение отнимают ход. Слабость и проклятие",
            "меняют урон. Регенерация и благословение помогают вам.",
            "Противоядие снимает яд, горение и кровотечение.",
            "",
            ("КВЕСТЫ И МИР", "gold"),
            "Исследование (E) может найти добычу или начать бой.",
            "Кладбище опасно на 2, руины — на 2, подземелье — на 3.",
            "Коллегия магов безопасна; Штормовой перевал опасен.",
            "Дракон в подземелье ждёт героя 5 уровня и выше.",
            "В городе есть магазин, таверна и кузница.",
            "",
            ("СОВЕТЫ", "gold"),
            "Перед подземельем купите зелья и почините снаряжение.",
            "Защита восстанавливает немного маны.",
            "Умения имеют перезарядку — не тратьте их впустую.",
            "Сохраняйтесь перед опасной дорогой.",
        ]
        self.text_screen(
            "КАК ИГРАТЬ", lines, "↑↓ прокрутка · Esc назад", background=False
        )

    # ------------------------------------------------------------------
    # Игровой цикл
    # ------------------------------------------------------------------

    def quit_dialog(self) -> None:
        items = [
            {
                "label": "Сохранить и выйти",
                "value": "save",
                "desc": "Записать прогресс в saves/.",
            },
            {
                "label": "Выйти без сохранения",
                "value": "exit",
                "desc": "Несохранённый прогресс будет потерян.",
            },
            {"label": "Отмена", "value": "cancel", "desc": "Вернуться в игру."},
        ]
        choice = self.choose(
            "ВЫХОД ИЗ ИГРЫ",
            items,
            "Enter — выбрать · Esc — отмена",
            background=bool(self.session),
        )
        if choice == "save" and self.player and self.world:
            try:
                save_game(self.player, self.world)
            except OSError as error:
                self.notice(f"Ошибка сохранения: {error}", "red", 1.0)
                return
            self.running = False
        elif choice == "exit":
            self.running = False

    def music_context(self) -> str:
        if self.music_override:
            return self.music_override
        if self.session and self.session.enemy:
            enemy = self.session.enemy
            if enemy.boss:
                if self.world and self.world.location_id == "dungeon":
                    return "final_boss"
                return "boss"
            element = getattr(enemy, "element", "")
            if element == "огонь":
                return "fire"
            if element == "лёд":
                return "ice"
            if element in ("тьма", "кровь", "яд"):
                return "abyss"
            return "battle"
        if self.player and self.player.story_progress >= 6:
            if self.world and self.world.location_id == "lugenburg":
                return "celestial"
            return "epilogue"
        if self.world:
            weather = self.world.weather
            weather_tracks = {
                "гроза": "storm",
                "снег": "snow",
                "холод": "cold",
                "жара": "heat",
                "ветер": "wind",
                "туман": "fog",
            }
            if weather in weather_tracks:
                return weather_tracks[weather]
            if weather == "дождь":
                if self.world.location_id == "forest":
                    return "swamp"
                return "rain"
            if self.world.location_id == "ruins" and weather == "ясно":
                return "mountain"
            return {
                "forest": "forest",
                "cemetery": "cemetery",
                "ruins": "ruins",
                "dungeon": "dungeon",
                "collegium": "collegium",
                "storm_peak": "storm",
                "coast": "world",
                "swamp": "swamp",
            }.get(self.world.location_id, "world")
        return "world"

    def cycle_music_theme(self) -> None:
        tracks = list(TRACKS)
        current = self.music_override or self.music.track
        if current not in tracks:
            current = "menu"
        next_track = tracks[(tracks.index(current) + 1) % len(tracks)]
        self.music_override = next_track
        self.music.play(next_track)
        self.sfx.play("theme")
        self.notice(
            f"Музыкальная тема: {next_track.replace('_', ' ')}. G — авто.", "cyan", 1.0
        )

    def change_volume(self, delta: int) -> None:
        value = max(0, min(100, self.music.volume + delta))
        self.music.set_volume(value)
        self.sfx.set_volume(value)
        self.settings["music_volume"] = value
        save_settings(self.settings)
        self.sfx.play("move")
        self.notice(f"Громкость: {value}%", "gold", 0.5)

    def game_loop(self) -> None:
        self.set_timeout(160 if self.animations else -1)
        self.session.emit("info", "T — карта, E — исследовать, ? — помощь.")
        while self.running:
            self.music.play(self.music_context())
            if not self.size_ok():
                self.draw_too_small()
                key = self.getkey()
                if key == curses.KEY_RESIZE:
                    self.update_size()
                continue
            self.draw_game()
            key = self.pending_key
            self.pending_key = None
            if key is None:
                key = self.getkey()
            if key == -1:
                self.frame += 1
                continue
            if key == curses.KEY_RESIZE:
                self.update_size()
                continue
            if key in (ord("-"), ord("_"), ord("="), ord("+")):
                self.change_volume(-10 if key in (ord("-"), ord("_")) else 10)
                continue
            if key in (ord("y"), ord("Y")):
                self.cycle_music_theme()
                continue
            if key in (ord("g"), ord("G")):
                self.music_override = None
                self.notice("Музыка снова следует за сценой.", "green", 0.8)
                continue
            if self.session and self.session.enemy:
                self.handle_battle_key(key)
            else:
                self.handle_world_key(key)
            if not self.running:
                break
            if not self.session:
                break
            events = self.session.drain_events()
            if events:
                self.play_events(events)

    # ------------------------------------------------------------------
    # Отрисовка игры
    # ------------------------------------------------------------------

    def body_bounds(self) -> tuple[int, int, int, int]:
        if self.h >= 30:
            log_h = 5
        elif self.h >= 26:
            log_h = 4
        else:
            log_h = 3
        footer_y = self.h - 1
        log_y = footer_y - log_h
        return 1, log_y - 1, log_y, log_h

    def draw_game(self) -> None:
        if not (self.player and self.world and self.session):
            return
        self.update_size()
        self.fill(0, 0, self.h, self.w, "default", panel=False)
        self.layout = {}
        self.draw_header()
        if self.session.enemy:
            self.draw_battle()
        else:
            self.draw_world()
        self.draw_log()
        self.draw_footer()
        self.scr.refresh()

    def draw_header(self) -> None:
        self.fill(0, 0, 1, self.w, "panel", panel=True)
        self.put(0, 1, " ZITADELLE ", "selected", bold=True)
        location = self.world.location
        weather = WEATHER_DATA.get(
            self.world.weather,
            {"icon": ("·", "·"), "color": "cyan", "short": self.world.weather},
        )
        if self.session.enemy:
            middle = (
                f"БОЙ · {self.session.enemy.name} · ход {self.session.turn + 1}"
            )
        else:
            middle = (
                f"{location.name} · {weather['short']} · день {self.world.day}"
            )
        self.center(0, middle, "white", panel=True, bold=True)
        right = f"ур. {self.player.level} · {self.player.gold} зол."
        self.put(
            0, max(2, self.w - len(right) - 2), right, "gold", panel=True, bold=True
        )
        icon = weather["icon"][self.frame % len(weather["icon"])]
        self.put(
            0,
            max(2, self.w - len(right) - 6),
            icon,
            weather.get("color", "cyan"),
            panel=True,
            bold=True,
        )

    def draw_world(self) -> None:
        top, bottom, _, _ = self.body_bounds()
        body_h = max(1, bottom - top + 1)
        left_x = 1
        left_w = 34 if self.w >= 100 else 29
        right_x = left_x + left_w + 1
        right_w = self.w - right_x - 1
        if right_w < 32:
            left_w = max(24, self.w // 3)
            right_x = left_x + left_w + 1
            right_w = self.w - right_x - 1
        commands = self.world_commands()
        rows = max(1, (len(commands) + 3) // 4)
        bar_h = min(rows + 3, max(4, body_h - 8))
        location_h = max(7, body_h - bar_h - 1)

        self.draw_character(top, left_x, body_h, left_w)
        self.draw_location(top, right_x, location_h, right_w)
        self.draw_world_commands(top + location_h + 1, right_x, bar_h, right_w)
        self.layout["player"] = (top, left_x, body_h, left_w)
        self.layout["location"] = (top, right_x, location_h, right_w)

    def draw_character(self, y: int, x: int, height: int, width: int) -> None:
        inner = self.box(y, x, height, width, "ГЕРОЙ", "accent")
        iy, ix, ih, iw = inner
        player = self.player
        bar_w = max(6, iw - 14)
        row = 0

        self.put(iy, ix, fit_text(player.name, iw), "gold", panel=True, bold=True)
        self.put(
            iy + 1,
            ix,
            fit_text(
                f"{player.race_data['title']} · {player.class_data['title']} · {player.level} ур.",
                iw,
            ),
            "gray",
            panel=True,
        )
        school_name = ALL_SCHOOLS.get(player.school, {}).get("name", "без школы")
        archetype_name = player.archetype_data.get("title", "без архетипа")
        origin_name = player.origin_data.get("short", "")
        role_line = f"{school_name} · {archetype_name}"
        if origin_name:
            role_line += f" · {origin_name}"
        self.put(
            iy + 2,
            ix,
            fit_text(role_line, iw),
            "cyan",
            panel=True,
            dim=True,
        )

        hp_color = "hp" if player.hp / max(1, player.max_hp) > 0.35 else "red"
        self.put(iy + 3, ix, "HP", hp_color, panel=True, bold=True)
        self.bar(iy + 3, ix + 3, bar_w, player.hp, player.max_hp, hp_color, panel=True)
        self.put(
            iy + 3,
            ix + 3 + bar_w + 1,
            fit_text(f"{player.hp:.0f}/{player.max_hp:.0f}", iw - bar_w - 4),
            "white",
            panel=True,
        )

        self.put(iy + 4, ix, "MP", "mp", panel=True, bold=True)
        self.bar(iy + 4, ix + 3, bar_w, player.mana, player.max_mana, "mp", panel=True)
        self.put(
            iy + 4,
            ix + 3 + bar_w + 1,
            fit_text(f"{player.mana:.0f}/{player.max_mana:.0f}", iw - bar_w - 4),
            "white",
            panel=True,
        )

        self.put(iy + 5, ix, "XP", "xp", panel=True, bold=True)
        self.bar(iy + 5, ix + 3, bar_w, player.xp, player.xp_to_next, "xp", panel=True)
        self.put(
            iy + 5,
            ix + 3 + bar_w + 1,
            fit_text(f"{player.xp}/{player.xp_to_next}", iw - bar_w - 4),
            "gray",
            panel=True,
        )

        self.put(
            iy + 7,
            ix,
            fit_text(
                f"СИЛ {player.power} ЛОВ {player.agility} МУД {player.wisdom} ВЫН {player.endurance}",
                iw,
            ),
            "white",
            panel=True,
        )
        self.put(
            iy + 8,
            ix,
            fit_text(
                f"Атака {player.physical_power():.0f} · Защита {player.armor:.0f}", iw
            ),
            "gray",
            panel=True,
        )
        self.put(
            iy + 9,
            ix,
            fit_text(
                f"Крит {player.crit_chance * 100:.0f}% · Уклон {player.dodge_chance * 100:.0f}%",
                iw,
            ),
            "gray",
            panel=True,
        )
        self.put(
            iy + 10,
            ix,
            fit_text(f"Золото: {player.gold}", iw),
            "gold",
            panel=True,
            bold=True,
        )

        self.put(iy + 12, ix, "─" * iw, "gray", panel=True, dim=True)
        weapon = player.weapon
        armor = player.armor_item
        self.put(
            iy + 13,
            ix,
            fit_text(f"Оружие: {weapon.name if weapon else 'нет'}", iw),
            "white",
            panel=True,
        )
        if weapon:
            self.put(
                iy + 14,
                ix,
                fit_text(
                    f"  урон {weapon.damage:.0f} · прочность {weapon.durability:.0f}%",
                    iw,
                ),
                "gray",
                panel=True,
                dim=True,
            )
        self.put(
            iy + 15,
            ix,
            fit_text(f"Броня: {armor.name if armor else 'нет'}", iw),
            "white",
            panel=True,
        )
        if armor:
            self.put(
                iy + 16,
                ix,
                fit_text(f"  защита {armor.defense:.0f}", iw),
                "gray",
                panel=True,
                dim=True,
            )
        effects = (
            " ".join(
                f"{effect.short}{effect.turns}" for effect in player.effects.values()
            )
            or "нет"
        )
        self.put(
            iy + 18,
            ix,
            fit_text(f"Эффекты: {effects}", iw),
            "magenta" if player.effects else "gray",
            panel=True,
        )
        if player.shield > 0:
            self.put(
                iy + 19,
                ix,
                fit_text(f"Барьер: {player.shield:.0f}", iw),
                "cyan",
                panel=True,
                bold=True,
            )
        if ih > 21:
            self.put(
                iy + ih - 1,
                ix,
                fit_text(player.story(), iw),
                "gray",
                panel=True,
                dim=True,
            )

    def current_hint(self) -> str:
        for quest in self.player.quests.values():
            if not quest.completed:
                return f"Цель: {quest.hint or quest.description}"
        if self.player.quests:
            return "Все записанные задания выполнены. Ищите новых квестодателей."
        return "Нет записанных заданий. Поговорите с NPC в городах и лесах."

    def draw_location(self, y: int, x: int, height: int, width: int) -> None:
        location = self.world.location
        weather = WEATHER_DATA.get(
            self.world.weather,
            {"icon": ("·", "·"), "color": "cyan", "short": self.world.weather,
             "effect": "без эффекта"},
        )
        title = f"{location.name.upper()} · {weather['short'].upper()}"
        inner = self.box(y, x, height, width, title, "accent")
        iy, ix, ih, iw = inner
        if ih < 3:
            return
        art_lines = get_art(f"location:{location.art}")
        desc_lines = wrap_text(location.description, iw)[:2]
        weather_h = 1 if ih >= 10 else 0
        art_h = ih - len(desc_lines) - 2 - weather_h
        if art_h >= 4 and art_lines:
            art_x = ix + max(0, (iw - art_width(art_lines)) // 2)
            self.art(
                iy,
                art_x,
                art_lines,
                location.color,
                panel=True,
                max_h=art_h,
                max_w=iw,
                colors=self.art_colors(art_lines[:art_h], location.color),
            )
        tag_y = iy + max(0, art_h if art_h >= 4 else 0)
        if tag_y < iy + ih - len(desc_lines) - 1:
            self.put(
                tag_y, ix, fit_text(location.tagline, iw), "gray", panel=True, dim=True
            )
        row = tag_y + 1
        for line in desc_lines:
            if row >= iy + ih - 1 - weather_h:
                break
            self.put(row, ix, line, "white", panel=True)
            row += 1
        if weather_h:
            icon = weather["icon"][self.frame % len(weather["icon"])]
            weather_line = f"{icon} {weather['short']} · {weather['effect']}"
            self.put(
                iy + ih - 2,
                ix,
                fit_text(weather_line, iw),
                weather.get("color", "cyan"),
                panel=True,
                dim=True,
            )
        self.put(iy + ih - 1, ix, fit_text(self.current_hint(), iw), "gold", panel=True)
        self.draw_weather_border(y, x, width, weather)

    def draw_weather_border(
        self, y: int, x: int, width: int, weather: dict
    ) -> None:
        glyphs = {
            "дождь": ("/", "\\", "/"),
            "гроза": ("/", "!", "\\"),
            "снег": ("*", "·", "*"),
            "холод": ("+", "×", "+"),
            "жара": ("~", "!", "~"),
            "туман": ("~", "≈", "~"),
            "ветер": (">", "~", ">"),
        }.get(self.world.weather)
        if not glyphs:
            return
        span = max(1, width - max(12, width // 2) - 2)
        start = x + max(12, width // 2)
        for index, glyph in enumerate(glyphs):
            px = start + (self.frame * 7 + self.world.day + index * 13) % span
            self.put(
                y,
                min(x + width - 2, px),
                glyph,
                weather.get("color", "cyan"),
                panel=True,
                dim=True,
            )

    def world_commands(self) -> list[dict]:
        location = self.world.location
        has_npc = any(key in NPCS for key in location.npcs)
        commands = [
            {
                "key": "T",
                "label": "Путь",
                "action": "travel",
                "desc": "Карта и переходы между локациями.",
            },
            {
                "key": "E",
                "label": "Искать",
                "action": "explore",
                "desc": "Исследовать место: добыча или бой.",
            },
        ]
        if has_npc:
            commands.append(
                {
                    "key": "N",
                    "label": "Говорить",
                    "action": "talk",
                    "desc": "Поговорить с местными.",
                }
            )
        commands += [
            {
                "key": "I",
                "label": "Сумка",
                "action": "inventory",
                "desc": "Предметы и снаряжение.",
            },
            {
                "key": "J",
                "label": "Журнал",
                "action": "journal",
                "desc": "Задания, цели и репутация.",
            },
            {
                "key": "C",
                "label": "Герой",
                "action": "character",
                "desc": "Подробный лист персонажа.",
            },
        ]
        if location.shop:
            commands.append(
                {
                    "key": "M",
                    "label": "Магазин",
                    "action": "shop",
                    "desc": "Купить или продать снаряжение.",
                }
            )
        if location.rest:
            commands.append(
                {
                    "key": "R",
                    "label": "Отдых",
                    "action": "rest",
                    "desc": "Комната в таверне за 12 золота.",
                }
            )
        if location.craft:
            commands.append(
                {
                    "key": "K",
                    "label": "Крафт",
                    "action": "craft",
                    "desc": "Создать предметы из материалов.",
                }
            )
        if location.study:
            commands.append(
                {
                    "key": "U",
                    "label": "Учёба",
                    "action": "study",
                    "desc": "Изучать заклинания за золото и ману.",
                }
            )
        commands += [
            {
                "key": "S",
                "label": "Сохр",
                "action": "save",
                "desc": "Записать прогресс.",
            },
            {
                "key": "B",
                "label": "Музыка",
                "action": "music",
                "desc": "Включить или выключить 8-битную тему.",
            },
            {
                "key": "?",
                "label": "Помощь",
                "action": "help",
                "desc": "Управление и правила.",
            },
            {"key": "Q", "label": "Выход", "action": "quit", "desc": "Выйти из игры."},
        ]
        return commands

    def draw_world_commands(self, y: int, x: int, height: int, width: int) -> None:
        commands = self.world_commands()
        self.world_index %= len(commands)
        inner = self.box(y, x, height, width, "ДЕЙСТВИЯ", "accent")
        iy, ix, ih, iw = inner
        cols = 4
        cell_w = max(8, iw // cols)
        for index, command in enumerate(commands):
            row = index // cols
            col = index % cols
            if row >= ih:
                break
            cell_x = ix + col * cell_w
            text = fit_text(f"[{command['key']}] {command['label']}", cell_w - 1)
            if index == self.world_index:
                self.fill(iy + row, cell_x, 1, cell_w, "selected_panel", panel=True)
                self.put(
                    iy + row,
                    cell_x,
                    fit_text(text, cell_w),
                    "selected_panel",
                    panel=True,
                    bold=True,
                )
            else:
                self.put(iy + row, cell_x, fit_text(text, cell_w), "white", panel=True)
                self.put(iy + row, cell_x, f"[{command['key']}]", "gold", panel=True)
        selected = commands[self.world_index]
        rows = (len(commands) + 3) // 4
        if ih > rows:
            desc = selected.get("desc", "")
            self.put(iy + ih - 1, ix, fit_text(desc, iw), "gray", panel=True, dim=True)

    def draw_battle(self) -> None:
        top, bottom, _, _ = self.body_bounds()
        body_h = max(1, bottom - top + 1)
        left_x = 1
        left_w = 38 if self.w >= 100 else 32
        right_x = left_x + left_w + 1
        right_w = self.w - right_x - 1
        if right_w < 34:
            left_w = max(26, self.w // 3)
            right_x = left_x + left_w + 1
            right_w = self.w - right_x - 1
        if body_h >= 20:
            player_h = 8
        elif body_h >= 17:
            player_h = 7
        else:
            player_h = 6
        action_h = body_h - player_h - 1

        self.draw_battle_player(top, left_x, player_h, left_w)
        self.draw_battle_actions(top + player_h + 1, left_x, action_h, left_w)
        self.draw_enemy(top, right_x, body_h, right_w)
        self.layout["player"] = (top, left_x, player_h, left_w)
        self.layout["enemy"] = (top, right_x, body_h, right_w)
        self.layout["player_side"] = (top, left_x, body_h, left_w)

    def draw_battle_player(self, y: int, x: int, height: int, width: int) -> None:
        player = self.player
        inner = self.box(y, x, height, width, "ГЕРОЙ", "accent")
        iy, ix, ih, iw = inner
        bar_w = max(6, iw - 14)
        self.put(
            iy,
            ix,
            fit_text(
                f"{player.name} · {player.class_data['title']} · {player.level} ур.", iw
            ),
            "gold",
            panel=True,
            bold=True,
        )
        hp_color = "hp" if player.hp / max(1, player.max_hp) > 0.35 else "red"
        self.put(iy + 1, ix, "HP", hp_color, panel=True, bold=True)
        self.bar(iy + 1, ix + 3, bar_w, player.hp, player.max_hp, hp_color, panel=True)
        self.put(
            iy + 1,
            ix + 3 + bar_w + 1,
            fit_text(f"{player.hp:.0f}/{player.max_hp:.0f}", iw - bar_w - 4),
            "white",
            panel=True,
        )
        self.put(iy + 2, ix, "MP", "mp", panel=True, bold=True)
        self.bar(iy + 2, ix + 3, bar_w, player.mana, player.max_mana, "mp", panel=True)
        self.put(
            iy + 2,
            ix + 3 + bar_w + 1,
            fit_text(f"{player.mana:.0f}/{player.max_mana:.0f}", iw - bar_w - 4),
            "white",
            panel=True,
        )
        combo_bonus = min(0.30, self.session.combo * 0.04) * 100
        extra = (
            f"Барьер {player.shield:.0f} · серия {self.session.combo} "
            f"(+{combo_bonus:.0f}%)"
        )
        self.put(iy + 3, ix, fit_text(extra, iw), "cyan", panel=True)
        effects = (
            " ".join(
                f"{effect.short}{effect.turns}" for effect in player.effects.values()
            )
            or "нет"
        )
        self.put(
            iy + 4,
            ix,
            fit_text(f"Эффекты: {effects}", iw),
            "magenta" if player.effects else "gray",
            panel=True,
        )
        if ih > 5:
            self.put(
                iy + 5,
                ix,
                fit_text(
                    f"Урон ~{player.physical_power() * 0.9:.0f}-{player.physical_power() * 1.1:.0f}"
                    f" · крит {player.crit_chance * 100:.0f}%",
                    iw,
                ),
                "gray",
                panel=True,
                dim=True,
            )

    def draw_enemy(self, y: int, x: int, height: int, width: int) -> None:
        enemy = self.session.enemy
        if not enemy:
            return
        element_color = ELEMENT_COLORS.get(enemy.element or "физический", "white")
        title = f"ВРАГ · {enemy.name} · {enemy.level} ур."
        inner = self.box(
            y, x, height, width, title, "danger" if enemy.boss else "accent"
        )
        iy, ix, ih, iw = inner
        if ih < 4:
            return
        bar_w = max(8, iw - 18)
        self.put(iy, ix, "HP", "red", panel=True, bold=True)
        self.bar(
            iy,
            ix + 3,
            bar_w,
            enemy.hp,
            enemy.max_hp,
            "red" if enemy.hp_ratio < 0.35 else "hp",
            panel=True,
        )
        self.put(
            iy,
            ix + 3 + bar_w + 1,
            fit_text(f"{enemy.hp:.0f}/{enemy.max_hp:.0f}", iw - bar_w - 4),
            "white",
            panel=True,
        )

        intent = enemy.intent
        intent_color = "gray"
        if intent:
            if intent.kind in ("charge", "release"):
                intent_color = "red"
            elif intent.kind in ("heal",):
                intent_color = "green"
            elif intent.kind in ("ability",):
                intent_color = "magenta"
            elif intent.kind == "attack":
                intent_color = "gray"
            text = intent.text()
            if intent.kind in ("charge", "release"):
                text += " · D снизит урон"
        else:
            text = "Намерение: неизвестно"
        self.put(
            iy + 1,
            ix,
            fit_text(text, iw),
            intent_color,
            panel=True,
            bold=intent_color in ("red", "magenta"),
        )

        if self.session.analyzed:
            resist = (
                " ".join(
                    f"{element}{value:+d}%"
                    for element, value in enemy.resistances.items()
                )
                or "нет слабостей"
            )
            analyzed_line = f"Анализ: {enemy.arch_data['title']} · {resist}"
        else:
            if intent and intent.kind in ("attack", "charge", "release", "ability"):
                forecast = enemy.damage * (intent.power if intent else 1.0)
                analyzed_line = (
                    f"Стихия: {enemy.element or 'физическая'} · урон ~{forecast:.0f} "
                    f"· броня {enemy.armor:.0f} · V — анализ"
                )
            else:
                analyzed_line = (
                    f"Стихия: {enemy.element or 'физическая'} · "
                    f"броня {enemy.armor:.0f} · V — анализ"
                )
        bottom_rows = 2
        art_h = ih - 2 - bottom_rows
        art_lines = get_art(f"enemy:{enemy.arch_data['art']}")
        if art_h >= 3 and art_lines:
            art_w = art_width(art_lines)
            art_x = ix + max(0, (iw - min(art_w, iw)) // 2)
            base_color = enemy.arch_data["color"]
            self.art(
                iy + 2,
                art_x,
                art_lines,
                base_color,
                panel=True,
                max_h=art_h,
                max_w=iw,
                colors=self.art_colors(art_lines[:art_h], base_color),
            )
        effects = (
            " ".join(
                f"{effect.short}{effect.turns}" for effect in enemy.effects.values()
            )
            or "нет"
        )
        self.put(
            iy + ih - 2,
            ix,
            fit_text(f"Эффекты: {effects}", iw),
            "magenta" if enemy.effects else "gray",
            panel=True,
        )
        self.put(
            iy + ih - 1,
            ix,
            fit_text(analyzed_line, iw),
            element_color if self.session.analyzed else "gray",
            panel=True,
            dim=not self.session.analyzed,
        )

    def battle_commands(self) -> list[dict]:
        player = self.player
        enemy = self.session.enemy
        ready = sum(1 for skill in player.skills.values() if skill.ready)
        total_skills = len(player.skills)
        flee_chance = (
            0
            if enemy and enemy.boss
            else min(85, int((0.32 + player.agility * 0.025) * 100))
        )
        damage = player.physical_power()
        return [
            {
                "key": "A",
                "label": "Атака",
                "action": "attack",
                "desc": (
                    f"Физический удар: ~{damage * 0.9:.0f}-{damage * 1.1:.0f}, "
                    f"крит {player.crit_chance * 100:.0f}%, серия +{min(30, self.session.combo * 4):.0f}%."
                ),
            },
            {
                "key": "M",
                "label": f"{'Магия' if player.uses_magic else 'Приёмы'} ({len(player.spells)})",
                "action": "spells",
                "desc": f"{'Заклинания' if player.uses_magic else 'Боевые приёмы'}. Мана {player.mana:.0f}/{player.max_mana:.0f}.",
            },
            {
                "key": "K",
                "label": f"Умения ({ready}/{total_skills})",
                "action": "skills",
                "desc": "Классовые умения с перезарядкой.",
            },
            {
                "key": "I",
                "label": f"Предметы ({len(player.inventory)})",
                "action": "items",
                "desc": "Зелья, бомбы и снаряжение.",
            },
            {
                "key": "D",
                "label": "Защита",
                "action": "defend",
                "desc": "Снизить следующий урон на 55% и вернуть 5% маны.",
            },
            {
                "key": "F",
                "label": f"Побег ({flee_chance}%)" if flee_chance else "Побег (нельзя)",
                "action": "flee",
                "desc": "Покинуть бой. Боссы не отпускают.",
            },
            {
                "key": "V",
                "label": "Анализ",
                "action": "analyze",
                "desc": "Узнать слабости и способности врага. Не тратит ход.",
            },
        ]

    def draw_battle_actions(self, y: int, x: int, height: int, width: int) -> None:
        commands = self.battle_commands()
        self.battle_index %= len(commands)
        inner = self.box(y, x, height, width, "ДЕЙСТВИЯ", "accent")
        iy, ix, ih, iw = inner
        for index, command in enumerate(commands):
            if index >= ih - 1:
                break
            selected = index == self.battle_index
            text = f"[{command['key']}] {command['label']}"
            if selected:
                self.fill(iy + index, ix, 1, iw, "selected_panel", panel=True)
                self.put(
                    iy + index,
                    ix,
                    fit_text(text, iw),
                    "selected_panel",
                    panel=True,
                    bold=True,
                )
            else:
                self.put(iy + index, ix, fit_text(text, iw), "white", panel=True)
                self.put(iy + index, ix, f"[{command['key']}]", "gold", panel=True)
        if ih > len(commands):
            selected = commands[self.battle_index]
            self.put(
                iy + ih - 1,
                ix,
                fit_text(selected.get("desc", ""), iw),
                "gray",
                panel=True,
                dim=True,
            )

    def draw_log(self) -> None:
        _, _, log_y, log_h = self.body_bounds()
        width = self.w - 2
        inner = self.box(log_y, 1, log_h, width, "ЖУРНАЛ", "accent")
        iy, ix, ih, iw = inner
        entries = self.session.log[-(ih):] if self.session.log else []
        if not entries:
            self.put(
                iy,
                ix,
                "Приключение начинается. Идите вперёд.",
                "gray",
                panel=True,
                dim=True,
            )
            return
        visible = entries[-ih:]
        for index, event in enumerate(visible):
            color = EVENT_COLORS.get(event.kind, "white")
            prefix = "· "
            text = fit_text(prefix + event.text, iw)
            self.put(
                iy + index,
                ix,
                text,
                color,
                panel=True,
                bold=event.kind in ("victory", "defeat", "levelup", "quest"),
            )

    def draw_footer(self) -> None:
        self.fill(self.h - 1, 0, 1, self.w, "panel", panel=True)
        if self.session and self.session.enemy:
            hint = "A атака · M магия · K умения · I предметы · D защита · F побег · V анализ · ? помощь"
        else:
            hint = (
                "←→↑↓ выбор · Enter действие · T карта · E искать · ? помощь · Q выход"
            )
        self.put(
            self.h - 1, 2, fit_text(hint, max(10, self.w - 36)), "gray", panel=True
        )
        if self.music.enabled:
            theme = self.music.track.replace("_", " ")[:8]
            label = f"♪ {theme} {self.music.volume}%"
            self.put(
                self.h - 1,
                max(2, self.w - 34),
                fit_text(label, 20),
                "accent",
                panel=True,
                bold=True,
            )
        self.put(
            self.h - 1,
            max(2, self.w - 12),
            "ZITADELLE",
            "accent",
            panel=True,
            bold=True,
        )

    # ------------------------------------------------------------------
    # Управление в мире и бою
    # ------------------------------------------------------------------

    def handle_world_key(self, key) -> None:
        commands = self.world_commands()
        count = len(commands)
        if key == curses.KEY_LEFT:
            self.world_index = (self.world_index - 1) % count
            return
        if key == curses.KEY_RIGHT:
            self.world_index = (self.world_index + 1) % count
            return
        if key == curses.KEY_UP:
            self.world_index = (self.world_index - 4) % count
            return
        if key == curses.KEY_DOWN:
            self.world_index = (self.world_index + 4) % count
            return
        action = None
        if key in (10, 13, curses.KEY_ENTER, 32):
            action = commands[self.world_index]["action"]
        elif 0 <= key < 256:
            char = chr(key)
            if char == "?":
                action = "help"
            elif char.isalpha():
                for command in commands:
                    if char.lower() == command["key"].lower():
                        action = command["action"]
                        self.world_index = commands.index(command)
                        break
        if action:
            self.world_action(action)

    def world_action(self, action: str) -> None:
        if action in (
            "inventory",
            "journal",
            "character",
            "shop",
            "craft",
            "study",
            "travel",
            "help",
        ):
            self.sfx.play("open")
        if action == "travel":
            self.travel_screen()
        elif action == "explore":
            self.session.explore()
        elif action == "talk":
            self.talk_screen()
        elif action == "inventory":
            self.inventory_screen(battle=False)
        elif action == "journal":
            self.journal_screen()
        elif action == "character":
            self.character_screen()
        elif action == "shop":
            self.shop_screen()
        elif action == "rest":
            self.session.rest()
        elif action == "craft":
            self.craft_screen()
        elif action == "study":
            self.study_screen()
        elif action == "save":
            self.save_action()
        elif action == "music":
            enabled = self.music.toggle()
            self.settings["music"] = enabled
            save_settings(self.settings)
            if enabled and not self.music.available:
                self.notice(
                    "Музыка включена, но аудиоплеер не найден (нужен paplay, aplay или ffplay).",
                    "yellow",
                    1.2,
                )
            else:
                self.notice(
                    "Музыка включена." if enabled else "Музыка выключена.",
                    "green" if enabled else "gray",
                    0.7,
                )
        elif action == "help":
            self.help_screen()
        elif action == "quit":
            self.quit_dialog()

    def save_action(self) -> None:
        if self.session and self.session.enemy:
            self.notice(
                "В бою сохраняться нельзя. Победите или сбегите.", "yellow", 0.9
            )
            return
        try:
            path = save_game(self.player, self.world)
        except OSError as error:
            self.notice(f"Ошибка сохранения: {error}", "red", 1.0)
            return
        self.notice(f"Игра сохранена: {path.name}", "green", 0.8)

    def handle_battle_key(self, key) -> None:
        commands = self.battle_commands()
        count = len(commands)
        if key == curses.KEY_UP:
            self.battle_index = (self.battle_index - 1) % count
            return
        if key == curses.KEY_DOWN:
            self.battle_index = (self.battle_index + 1) % count
            return
        if key in (curses.KEY_LEFT, curses.KEY_PPAGE):
            self.battle_index = (self.battle_index - 1) % count
            return
        if key in (curses.KEY_RIGHT, curses.KEY_NPAGE):
            self.battle_index = (self.battle_index + 1) % count
            return
        action = None
        if key in (10, 13, curses.KEY_ENTER, 32):
            action = commands[self.battle_index]["action"]
        elif 0 <= key < 256:
            char = chr(key)
            if char == "?":
                self.help_screen()
                return
            if char.lower() == "q":
                self.notice(
                    "Из боя нельзя выйти: только победа, побег или поражение.",
                    "yellow",
                    1.0,
                )
                return
            if char.isalpha():
                for command in commands:
                    if char.lower() == command["key"].lower():
                        action = command["action"]
                        self.battle_index = commands.index(command)
                        break
        if action:
            self.battle_action(action)

    def battle_action(self, action: str) -> None:
        if action == "attack":
            self.session.attack()
        elif action == "spells":
            self.spellbook_screen(battle=True)
        elif action == "skills":
            self.skills_screen(battle=True)
        elif action == "items":
            self.inventory_screen(battle=True)
        elif action == "defend":
            self.session.defend()
        elif action == "flee":
            self.session.flee()
        elif action == "analyze":
            self.session.analyze()
        if not self.session.enemy:
            self.battle_index = 0

    # ------------------------------------------------------------------
    # Экраны: сумка, магия, умения, журнал, герой
    # ------------------------------------------------------------------

    @blocking_modal
    def inventory_screen(self, battle: bool = False) -> None:
        player = self.player
        if not player.inventory:
            self.notice("Сумка пуста. Ищите добычу в путешествиях.", "gray", 0.9)
            return
        keys = list(player.inventory)
        items = []
        for key in keys:
            item = player.inventory[key]
            if item.type == "weapon":
                desc = f"Урон {item.damage:.0f} · прочность {item.durability:.0f}% · {item.rarity}"
            elif item.type == "armor":
                desc = f"Защита {item.defense:.0f} · прочность {item.durability:.0f}% · {item.rarity}"
            else:
                desc = f"{item.desc} Цена продажи: {item.sell_price}."
            items.append(
                {
                    "label": f"{key}  ·  {item.type}",
                    "desc": desc,
                    "value": key,
                    "color": "white" if item.type != "material" else "gray",
                }
            )
        choice = self.choose(
            "ИНВЕНТАРЬ",
            items,
            "Enter — использовать/надеть · Esc — назад",
        )
        if choice is None:
            return
        item = player.inventory.get(str(choice))
        if not item:
            return
        if item.type in ("consumable", "weapon", "armor", "amulet", "ring"):
            self.session.use_item(str(choice))
        elif item.type == "material":
            self.notice(
                "Материал для кузницы. Откройте ремесло (K) в городе.", "gray", 0.9
            )
        else:
            self.notice("Этот предмет нельзя использовать.", "yellow", 0.8)

    @blocking_modal
    def spellbook_screen(self, battle: bool = False) -> None:
        player = self.player
        if not player.spells:
            self.notice("Вы пока не изучили ни одного заклинания.", "gray", 0.9)
            return
        items = []
        for key, spell in player.spells.items():
            signature = player.uses_magic and spell.school == player.school
            if spell.kind in ("damage", "damage_heal", "drain"):
                effect = f"Урон ~{player.spell_damage(spell):.0f}"
                if spell.effect:
                    effect += f" · {spell.effect}"
            elif spell.kind == "heal":
                effect = f"Лечение ~{player.spell_heal(spell):.0f}"
            elif spell.kind == "mana":
                effect = f"Мана ~{spell.base + player.wisdom:.0f}"
            elif spell.kind == "shield":
                effect = f"Барьер ~{player.spell_shield(spell):.0f}"
            elif spell.kind == "buff":
                effect = f"Эффект: {spell.effect}"
            elif spell.kind == "debuff":
                effect = f"Накладывает: {spell.effect}"
            else:
                effect = "Побег из боя"
            element = f" · {spell.element}" if spell.element else ""
            school_name = spell.school_name
            if signature:
                school_name += " · сигнатура"
            color = SPELL_SCHOOLS.get(spell.school, {}).get("color", "cyan")
            items.append(
                {
                    "label": f"{'★ ' if signature else ''}{spell.name}  ·  {spell.cost:.0f} MP  ·  {school_name}",
                    "desc": f"{effect}{element}. {spell.desc}",
                    "value": key,
                    "color": color if player.mana >= spell.cost else "gray",
                }
            )
        school_title = ALL_SCHOOLS.get(player.school, {}).get("name", "без школы")
        book_title = "КНИГА ЗАКЛИНАНИЙ" if player.uses_magic else "КНИГА ПРИЁМОВ"
        choice = self.choose(
            f"{book_title} · {school_title}",
            items,
            f"Мана {player.mana:.0f}/{player.max_mana:.0f} · Enter — применить · Esc — назад",
        )
        if choice is None:
            return
        if battle:
            self.session.cast(str(choice))
        else:
            self.notice(
                "Заклинания применяются в бою. Исключение — отдых и зелья.", "gray", 1.0
            )

    @blocking_modal
    def skills_screen(self, battle: bool = False) -> None:
        player = self.player
        if not player.skills:
            self.notice("Умения откроются на 4 уровне.", "gray", 0.9)
            return
        items = []
        for key, skill in player.skills.items():
            data = SKILL_DATA[key]
            state = "готово" if skill.ready else f"перезарядка {skill.remaining}"
            items.append(
                {
                    "label": f"{skill.name}  ·  {state}",
                    "desc": f"{data['desc']} Перезарядка: {data['cooldown']} х.",
                    "value": key,
                    "color": "green" if skill.ready else "gray",
                }
            )
        choice = self.choose(
            "УМЕНИЯ КЛАССА",
            items,
            "Enter — применить · Esc — назад",
        )
        if choice is None:
            return
        if battle:
            self.session.skill(str(choice))
        else:
            self.notice("Умения класса применяются только в бою.", "gray", 0.9)

    @blocking_modal
    def journal_screen(self) -> None:
        lines: list = [("ЗАДАНИЯ", "gold")]
        if not self.player.quests:
            lines.append("Нет записанных заданий. Поговорите с NPC в городах и лесах.")
        for quest in self.player.quests.values():
            mark = "[x]" if quest.completed else "[ ]"
            color = "green" if quest.completed else "white"
            lines.append(
                (f"{mark} {quest.name}  —  {quest.progress}/{quest.count}", color)
            )
            lines.append((f"    {quest.description}", "gray"))
            if not quest.completed:
                bar = self.text_bar(quest.ratio, 10)
                lines.append((f"    {bar}  {quest.hint}", "cyan"))
            else:
                lines.append(("    Награда получена.", "gray"))
        lines.append("")
        lines.append(("РЕПУТАЦИЯ", "gold"))
        for faction, data in self.player.factions.items():
            relation = int(data.get("relation", 0))
            color = "green" if relation >= 70 else "yellow" if relation >= 40 else "red"
            bar = self.text_bar(relation / 100, 10)
            rank = (
                "союзник"
                if relation >= 80
                else "друг"
                if relation >= 60
                else "нейтрал"
                if relation >= 30
                else "настороженность"
                if relation >= 10
                else "вражда"
            )
            lines.append(
                (
                    f"{faction:<18} {bar} {relation:>3} {rank:<15} {data.get('desc', '')}",
                    color,
                )
            )
        lines.append("")
        lines.append(("ИСТОРИЯ", "gold"))
        lines.append((self.player.story(), "cyan"))
        lines.append("")
        lines.append(("ПОДСКАЗКА", "gold"))
        lines.append((self.current_hint(), "white"))
        self.text_screen("ЖУРНАЛ ПРИКЛЮЧЕНИЯ", lines, "↑↓ прокрутка · Esc назад")

    @staticmethod
    def text_bar(ratio: float, width: int = 10) -> str:
        filled = int(round(clamp(ratio, 0, 1) * width))
        return "█" * filled + "░" * (width - filled)

    @blocking_modal
    def character_screen(self) -> None:
        player = self.player
        lines: list = []
        art_lines = get_art(f"class:{player.player_class}")
        pad = max(0, (min(self.w - 8, 88) - art_width(art_lines)) // 2)
        for line in art_lines:
            lines.append((" " * pad + line.rstrip(), player.class_data["color"]))
        lines.append(("", "white"))
        lines.append(
            (
                f"{player.name} · {player.race_data['title']} · {player.class_data['title']} · {player.level} ур.",
                "gold",
            )
        )
        school_name = ALL_SCHOOLS.get(player.school, {}).get("name", "без школы")
        archetype_name = ARCHETYPE_DATA.get(player.archetype, {}).get(
            "title", "без архетипа"
        )
        lines.append((f"Школа: {school_name}  ·  Архетип: {archetype_name}", "cyan"))
        if player.origin_data:
            lines.append(
                (
                    f"Происхождение: {player.origin_data.get('title', 'неизвестно')} — "
                    f"{player.origin_data.get('desc', '')}",
                    "gold",
                )
            )
        lines.append((f"История: {player.story()}", "gray"))
        lines.append(("", "white"))
        lines.append(
            (
                f"HP {player.hp:.0f}/{player.max_hp:.0f}    MP {player.mana:.0f}/{player.max_mana:.0f}    Барьер {player.shield:.0f}",
                "green",
            )
        )
        lines.append(
            (f"Опыт {player.xp}/{player.xp_to_next}    Золото {player.gold}", "yellow")
        )
        lines.append(("", "white"))
        lines.append(
            (
                f"Сила {player.power}  ·  Ловкость {player.agility}  ·  Мудрость {player.wisdom}  ·  Выносливость {player.endurance}",
                "white",
            )
        )
        lines.append(
            (
                f"Атака {player.physical_power():.0f}  ·  Защита {player.armor:.0f}  ·  Крит {player.crit_chance * 100:.0f}%  ·  Уклон {player.dodge_chance * 100:.0f}%",
                "white",
            )
        )
        lines.append(("", "white"))
        weapon = player.weapon
        armor = player.armor_item
        lines.append((f"Оружие: {weapon.name if weapon else 'нет'}", "white"))
        if weapon:
            lines.append(
                (
                    f"    урон {weapon.damage:.1f}, прочность {weapon.durability:.0f}%, редкость {weapon.rarity}",
                    "gray",
                )
            )
        lines.append((f"Броня: {armor.name if armor else 'нет'}", "white"))
        if armor:
            resist = (
                ", ".join(
                    f"{key} {value:+d}%" for key, value in armor.element_resist.items()
                )
                or "нет"
            )
            lines.append(
                (
                    f"    защита {armor.defense:.1f}, прочность {armor.durability:.0f}%, сопротивления: {resist}",
                    "gray",
                )
            )
        lines.append(("", "white"))
        lines.append(("УМЕНИЯ", "gold"))
        for skill in player.skills.values():
            state = "готово" if skill.ready else f"перезарядка {skill.remaining}"
            lines.append((f"{skill.name}: {skill.desc} ({state})", "white"))
        lines.append(("", "white"))
        lines.append(("ЗАКЛИНАНИЯ" if player.uses_magic else "ПРИЁМЫ", "gold"))
        for spell in player.spells.values():
            mark = "★ " if player.uses_magic and spell.school == player.school else ""
            lines.append(
                (
                    f"{mark}{spell.name} [{spell.school_name}] — {spell.cost:.0f} MP: {spell.desc}",
                    "cyan",
                )
            )
        lines.append(("", "white"))
        lines.append(("МАТЕРИАЛЫ", "gold"))
        if player.materials:
            for material, amount in sorted(player.materials.items()):
                lines.append(
                    (
                        f"{material}: {amount}  —  {MATERIALS.get(material, {}).get('desc', '')}",
                        "green",
                    )
                )
        else:
            lines.append(("Пока пусто. Материалы выпадают из врагов.", "gray"))
        lines.append(("", "white"))
        lines.append(
            (
                f"Убито врагов: {player.stats.get('enemies_killed', 0)}  ·  Смертей: {player.stats.get('deaths', 0)}",
                "gray",
            )
        )
        lines.append(
            (
                f"Нанесено урона: {player.stats.get('damage_dealt', 0):.0f}  ·  Критов: {player.stats.get('crits', 0)}",
                "gray",
            )
        )
        lines.append(
            (
                f"Собрано золота: {player.stats.get('gold_earned', 0)}  ·  Заклинаний: {player.stats.get('spells_cast', 0)}",
                "gray",
            )
        )
        self.text_screen(
            "ЛИСТ ГЕРОЯ", lines, "↑↓ прокрутка · Esc назад", background=False
        )

    # ------------------------------------------------------------------
    # Карта, магазин, ремесло, диалоги
    # ------------------------------------------------------------------

    @blocking_modal
    def travel_screen(self) -> None:
        location = self.world.location
        neighbours = list(location.neighbours)
        if not neighbours:
            self.notice("Отсюда нет дорог.", "gray", 0.8)
            return
        self.music.play("road")
        index = 0
        labels = {
            "dungeon": "[ПОДЗЕМЕЛЬЕ]",
            "ruins": "[РУИНЫ]",
            "lugenburg": "[ЛЮГЕНБУРГ]",
            "forest": "[ЛЕС]",
            "cemetery": "[КЛАДБИЩЕ]",
            "collegium": "[КОЛЛЕГИЯ]",
            "storm_peak": "[ШТОРМ]",
            "coast": "[БЕРЕГ]",
            "swamp": "[ТОПЬ]",
        }

        def danger_label(value: int) -> str:
            return {
                0: "спокойно",
                1: "слухи",
                2: "опасно",
                3: "смертельно",
            }.get(value, "неизвестно")

        while True:
            self.fill(0, 0, self.h, self.w, "default", panel=False)
            self.center(0, "ПЯТЬ ДОРОГ · КАРТА ПУТЕЙ", "accent", bold=True)
            map_w = art_width(MAP_LINES) + 6
            map_h = len(MAP_LINES) + 2
            map_x = max(1, (self.w - map_w) // 2)
            map_y = 2
            inner = self.box(map_y, map_x, map_h, map_w, "СЕМИДОРОЖЬЕ", "accent")
            my, mx, mh, mw = inner
            art_x = mx + max(0, (mw - art_width(MAP_LINES)) // 2)
            self.art(my, art_x, MAP_LINES, "gray", panel=True, dim=True)
            for loc_id, (lx, ly) in MAP_NODES.items():
                label = labels.get(loc_id, loc_id.upper())
                if loc_id == self.world.location_id:
                    color = "gold"
                elif loc_id in neighbours:
                    color = "green"
                elif loc_id in self.world.discovered:
                    color = "white"
                else:
                    color = "gray"
                self.put(
                    my + ly,
                    art_x + lx,
                    label,
                    color,
                    panel=True,
                    bold=loc_id == self.world.location_id,
                )

            list_y = map_y + map_h + 1
            list_h = max(5, self.h - list_y - 2)
            list_w = min(self.w - 6, 82)
            list_x = (self.w - list_w) // 2
            inner = self.box(list_y, list_x, list_h, list_w, "КУДА ИДТИ", "accent")
            ly, lx, lh, lw = inner
            for row, target in enumerate(neighbours):
                if row >= max(1, lh - 5):
                    break
                target_loc = LOCATIONS[target]
                selected = row == index
                text = (
                    f"{target_loc.name}  ·  {target_loc.terrain}  ·  "
                    f"{danger_label(target_loc.danger)}"
                )
                if selected:
                    self.fill(ly + row, lx, 1, lw, "selected_panel", panel=True)
                    self.put(
                        ly + row,
                        lx,
                        fit_text("▶ " + text, lw),
                        "selected_panel",
                        panel=True,
                        bold=True,
                    )
                else:
                    self.put(
                        ly + row, lx, fit_text("  " + text, lw), "white", panel=True
                    )
            selected_loc = LOCATIONS[neighbours[index]]
            current_weather = WEATHER_DATA.get(
                self.world.weather,
                {"effect": "без эффекта"},
            )
            forecast = "/".join(
                WEATHER_BY_TERRAIN.get(selected_loc.terrain, (self.world.weather,))
            )
            self.put(
                ly + max(0, lh - 4),
                lx,
                fit_text(
                    f"Вы здесь: {location.name} · {self.world.weather} · "
                    f"{current_weather['effect']} · день {self.world.day}",
                    lw,
                ),
                "gray",
                panel=True,
                dim=True,
            )
            self.put(
                ly + max(0, lh - 3),
                lx,
                fit_text(
                    f"{selected_loc.name}: {selected_loc.tagline or selected_loc.description}",
                    lw,
                ),
                "cyan",
                panel=True,
            )
            self.put(
                ly + max(0, lh - 2),
                lx,
                fit_text(f"Прогноз: {forecast} · {selected_loc.description}", lw),
                "gray",
                panel=True,
            )
            self.put(
                ly + lh - 1,
                lx,
                "★ вы здесь · зелёная дорога · серая — неизвестно · Enter — идти · Esc — остаться",
                "dim",
                panel=True,
                dim=True,
            )
            self.scr.refresh()
            key = self.getkey()
            if key == -1:
                continue
            if key == curses.KEY_RESIZE:
                self.update_size()
            elif key == curses.KEY_UP:
                index = (index - 1) % len(neighbours)
            elif key == curses.KEY_DOWN:
                index = (index + 1) % len(neighbours)
            elif key in (10, 13, curses.KEY_ENTER, 32):
                self.session.travel(neighbours[index])
                self.music.play(self.music_context())
                return
            elif key in (27, ord("q")):
                self.music.play(self.music_context())
                return

    @blocking_modal
    def study_screen(self) -> None:
        if self.world.location_id != "collegium":
            self.notice(
                "Изучать заклинания можно только в Коллегии магов.", "yellow", 0.9
            )
            return
        offers = self.session.study_offers()
        if not offers:
            self.notice("Все доступные заклинания уже изучены.", "gray", 0.9)
            return
        items = []
        for offer in offers:
            affordable = (
                self.player.gold >= offer["gold"] and self.player.mana >= offer["mana"]
            )
            items.append(
                {
                    "label": (
                        f"{offer['name']} · {offer['school']} · "
                        f"{offer['gold']} зол. / {offer['mana']} маны"
                    ),
                    "desc": offer["desc"],
                    "value": offer["key"],
                    "color": "green" if affordable else "gray",
                }
            )
        choice = self.choose(
            "КОЛЛЕГИЯ МАГОВ",
            items,
            f"Золото {self.player.gold} · Мана {self.player.mana:.0f}/{self.player.max_mana:.0f} · Enter — изучить",
        )
        if choice is None:
            return
        if self.session.study_spell(str(choice)):
            self.sfx.play("open")
            self.notice("Заклинание изучено.", "green", 1.0)
        else:
            self.notice("Не хватает золота или маны.", "yellow", 0.9)

    @blocking_modal
    def shop_screen(self) -> None:
        if not self.session.merchant_available:
            self.notice("Торговец ждёт в Люгенбурге, вне боя.", "yellow", 0.9)
            return
        self.music.play("shop")
        self.sfx.play("open")
        tab = 0
        index = 0
        offset = 0
        status = "Добро пожаловать! Смотрите, не продешевите."
        rarity_colors = {
            "common": "white",
            "rare": "cyan",
            "epic": "magenta",
            "legendary": "gold",
        }
        while True:
            self.fill(0, 0, self.h, self.w, "default", panel=False)
            self.center(0, "ТОРГОВЕЦ ЛЮГЕНБУРГА", "accent", bold=True)
            width = min(self.w - 4, 90)
            height = self.h - 3
            x = (self.w - width) // 2
            y = 1
            inner = self.box(y, x, height, width, "ЛАВКА", "accent")
            iy, ix, ih, iw = inner
            self.put(
                iy, ix, f"Золото: {self.player.gold}", "gold", panel=True, bold=True
            )
            weather = WEATHER_DATA.get(self.world.weather)
            if weather:
                icon = weather["icon"][self.frame % len(weather["icon"])]
                self.put(
                    iy + 1,
                    ix,
                    fit_text(
                        f"{icon} {weather['short']} · {weather['effect']} · "
                        f"день {self.world.day}",
                        iw,
                    ),
                    weather["color"],
                    panel=True,
                    dim=True,
                )
            tabs = ["Зелья", "Оружие", "Броня", "Услуги", "Продажа", "Слухи"]
            tab_x = ix + 22
            for tab_index, title in enumerate(tabs):
                label = f" {title} "
                if tab_index == tab:
                    self.put(iy, tab_x, label, "selected", bold=True)
                else:
                    self.put(iy, tab_x, label, "gray", panel=True)
                tab_x += len(label) + 1

            entries = []
            categories = ["consumable", "weapon", "armor", "service"]
            if tab < len(categories):
                category = categories[tab]
                for offer_index, offer in enumerate(self.session.offers):
                    if offer.category != category:
                        continue
                    price = self.session.price_for(offer)
                    discount = self.session.discount_for(offer)
                    desc = offer.desc
                    color = "white"
                    if offer.item is not None:
                        owned = sum(
                            1
                            for item in self.player.inventory.values()
                            if item.name == offer.item.name
                        )
                        if owned:
                            desc += f" · в сумке: {owned}"
                        color = rarity_colors.get(offer.item.rarity, "white")
                        if offer.item.type == "weapon" and self.player.weapon:
                            current = self.player.weapon
                            delta = offer.item.damage - current.damage
                            desc += (
                                f" · сейчас: {current.damage:.0f} "
                                f"({delta:+.0f})"
                            )
                        elif offer.item.type == "armor" and self.player.armor_item:
                            current = self.player.armor_item
                            delta = offer.item.defense - current.defense
                            desc += (
                                f" · сейчас: {current.defense:.0f} "
                                f"({delta:+.0f})"
                            )
                    if discount:
                        desc += f"  ·  скидка {discount}%"
                    entries.append(
                        (
                            f"{offer.name}  ·  {price} зол.",
                            desc,
                            ("buy", offer_index),
                            color
                            if self.player.gold >= price
                            else "gray",
                        )
                    )
                if not entries:
                    entries.append(
                        ("Пусто", "В этом разделе пока нет товаров.", None, "gray")
                    )
            elif tab == len(categories):
                for key, item in self.player.inventory.items():
                    if item.type in ("quest", "material"):
                        continue
                    price = max(1, int(item.value * 0.65))
                    entries.append(
                        (
                            f"{item.name}  ·  {price} зол.",
                            f"{item.desc} Цена продажи: {price}.",
                            ("sell", key),
                            rarity_colors.get(item.rarity, "white"),
                        )
                    )
                if not entries:
                    entries.append(
                        ("Пусто", "Нет предметов для продажи.", None, "gray")
                    )
            else:
                for entry in LORE_ENTRIES:
                    entries.append(
                        (
                            entry["title"],
                            f"{entry['category']} · {entry['short']}",
                            ("lore", entry["id"]),
                            "gold",
                        )
                    )

            index %= len(entries)
            list_h = ih - 5
            art_lines = get_art("merchant")
            art_w = art_width(art_lines)
            show_art = bool(art_lines) and iw >= 68 and ih >= 16
            list_w = iw - art_w - 3 if show_art else iw
            offset = min(offset, index)
            if index >= offset + list_h:
                offset = index - list_h + 1
            for row in range(list_h):
                entry_index = offset + row
                if entry_index >= len(entries):
                    break
                label, desc, value, color = entries[entry_index]
                selected = entry_index == index
                if selected:
                    self.fill(
                        iy + 3 + row, ix, 1, list_w - 2, "selected_panel", panel=True
                    )
                    self.put(
                        iy + 3 + row, ix, "▶", "selected_panel", panel=True, bold=True
                    )
                    self.put(
                        iy + 3 + row,
                        ix + 2,
                        fit_text(label, list_w - 4),
                        "selected_panel",
                        panel=True,
                        bold=True,
                    )
                else:
                    self.put(iy + 3 + row, ix, " ", "default", panel=True)
                    self.put(
                        iy + 3 + row,
                        ix + 2,
                        fit_text(label, list_w - 4),
                        color,
                        panel=True,
                    )
            if show_art:
                visible = min(len(art_lines), ih - 8)
                art_x = ix + iw - art_w
                self.art(
                    iy + 2,
                    art_x,
                    art_lines,
                    "gold",
                    panel=True,
                    max_h=visible,
                    colors=self.art_colors(art_lines[:visible], "gold"),
                )
            label, desc, _, _ = entries[index]
            self.put(iy + ih - 3, ix, fit_text(desc, iw), "gray", panel=True)
            self.put(iy + ih - 2, ix, fit_text(status, iw), "gold", panel=True)
            self.put(
                iy + ih - 1,
                ix,
                "Tab/←→ — раздел · Enter — сделка/слух · Esc — выйти",
                "dim",
                panel=True,
                dim=True,
            )
            self.scr.refresh()
            key = self.getkey()
            if key == -1:
                continue
            if key == curses.KEY_RESIZE:
                self.update_size()
            elif key == curses.KEY_UP:
                index = (index - 1) % len(entries)
            elif key == curses.KEY_DOWN:
                index = (index + 1) % len(entries)
            elif key in (curses.KEY_LEFT, curses.KEY_RIGHT, 9):
                direction = -1 if key == curses.KEY_LEFT else 1
                tab = (tab + direction) % len(tabs)
                index = 0
                offset = 0
                self.sfx.play("move")
            elif key in (10, 13, curses.KEY_ENTER, 32):
                entry = entries[index]
                if entry[2] is None:
                    continue
                kind, value = entry[2]
                if kind == "lore":
                    lore_entry = next(
                        (item for item in LORE_ENTRIES if item["id"] == value),
                        None,
                    )
                    if lore_entry:
                        self.sfx.play("open")
                        lines = [(lore_entry["short"], "cyan"), ("", "white")]
                        lines.extend(
                            (line, "white")
                            for line in wrap_text(
                                lore_entry["text"], max(24, self.w - 16)
                            )
                        )
                        self.text_screen(
                            lore_entry["title"],
                            lines,
                            "↑↓ прокрутка · Esc — назад к торговцу",
                            background=False,
                        )
                    continue
                if kind == "buy":
                    done = self.session.buy(int(value))
                else:
                    done = self.session.sell(str(value))
                self.sfx.play("coin" if done else "error")
                events = self.session.drain_events()
                if events:
                    status = events[-1].text
            elif key in (27, ord("q")):
                self.sfx.play("cancel")
                self.music.play(self.music_context())
                return

    @blocking_modal
    def craft_screen(self) -> None:
        if not self.world.location.craft:
            self.notice("Кузница есть только в Люгенбурге.", "gray", 0.8)
            return
        index = 0
        status = "Материалы добываются в бою и при исследовании."
        while True:
            entries = list(CRAFT_RECIPES.items())
            index %= len(entries)
            self.fill(0, 0, self.h, self.w, "default", panel=False)
            self.center(0, "КУЗНИЦА", "accent", bold=True)
            width = min(self.w - 4, 80)
            height = self.h - 3
            x = (self.w - width) // 2
            inner = self.box(1, x, height, width, "РЕМЕСЛО", "accent")
            iy, ix, ih, iw = inner
            self.put(
                iy,
                ix,
                "Материалы: "
                + (
                    ", ".join(f"{k} {v}" for k, v in self.player.materials.items())
                    or "нет"
                ),
                "gray",
                panel=True,
            )
            for row, (name, recipe) in enumerate(entries):
                if row >= ih - 4:
                    break
                selected = row == index
                can = self.player.can_craft(recipe)
                text = f"{name}  ·  " + ", ".join(
                    f"{mat} ×{amount}" for mat, amount in recipe.items()
                )
                color = "green" if can else "gray"
                if selected:
                    self.fill(iy + 2 + row, ix, 1, iw, "selected_panel", panel=True)
                    self.put(
                        iy + 2 + row, ix, "▶", "selected_panel", panel=True, bold=True
                    )
                    self.put(
                        iy + 2 + row,
                        ix + 2,
                        fit_text(text, iw - 2),
                        "selected_panel",
                        panel=True,
                        bold=True,
                    )
                else:
                    self.put(iy + 2 + row, ix, " ", "default", panel=True)
                    self.put(
                        iy + 2 + row, ix + 2, fit_text(text, iw - 2), color, panel=True
                    )
            self.put(iy + ih - 2, ix, fit_text(status, iw), "gold", panel=True)
            self.put(
                iy + ih - 1,
                ix,
                "Enter — создать · ↑↓ выбор · Esc — назад",
                "dim",
                panel=True,
                dim=True,
            )
            self.scr.refresh()
            key = self.getkey()
            if key == -1:
                continue
            if key == curses.KEY_RESIZE:
                self.update_size()
            elif key == curses.KEY_UP:
                index = (index - 1) % len(entries)
            elif key == curses.KEY_DOWN:
                index = (index + 1) % len(entries)
            elif key in (10, 13, curses.KEY_ENTER, 32):
                self.session.craft(entries[index][0])
                events = self.session.drain_events()
                if events:
                    status = events[-1].text
            elif key in (27, ord("q")):
                return

    @blocking_modal
    def talk_screen(self) -> None:
        candidates = [NPCS[key] for key in self.world.location.npcs if key in NPCS]
        if not candidates:
            self.notice("Здесь не с кем поговорить.", "gray", 0.8)
            return
        if len(candidates) == 1:
            npc = candidates[0]
        else:
            items = [
                {
                    "label": f"{npc.name} · {npc.title}",
                    "desc": npc.dialogue[0],
                    "value": npc.id,
                    "color": npc.color,
                }
                for npc in candidates
            ]
            choice = self.choose(
                "С КЕМ ПОГОВОРИТЬ", items, "Enter — подойти · Esc — назад"
            )
            if choice is None:
                return
            npc = next(
                (item for item in candidates if item.id == choice), candidates[0]
            )
        self.session.talk(npc.id)
        events = self.session.drain_events()
        self.dialogue_screen(npc, events)

    @blocking_modal
    def dialogue_screen(self, npc, events: list) -> None:
        theme = {
            "thief": "guild",
            "mage": "guild",
            "captain": "temple",
            "keeper": "abyss",
        }.get(npc.id, "scene")
        self.music.play(theme)
        lines = []
        for event in events:
            if event.kind in ("npc", "quest", "info", "warning"):
                lines.append((event.text, EVENT_COLORS.get(event.kind, "white")))
        if not lines:
            lines = [(f"{npc.name} молча смотрит на вас.", "gray")]
        width = min(self.w - 4, 92)
        height = min(self.h - 3, 22)
        x = (self.w - width) // 2
        y = 1
        self.paint_backdrop()
        inner = self.box(y, x, height, width, f"{npc.name} · {npc.title}", "accent")
        iy, ix, ih, iw = inner
        art_lines = get_art(f"npc:{npc.id}")
        if art_lines and iw >= 66:
            art_w = min(30, art_width(art_lines))
            self.art(
                iy,
                ix + 1,
                art_lines,
                npc.color,
                panel=True,
                max_h=ih - 1,
                max_w=art_w,
                colors=self.art_colors(art_lines[: ih - 1], npc.color),
            )
            text_x = ix + art_w + 3
            text_w = iw - art_w - 3
        else:
            text_x = ix
            text_w = iw
        rows = []
        for text, color in lines:
            for chunk in wrap_text(text, text_w):
                rows.append((chunk, color))
        for index, (text, color) in enumerate(rows[: ih - 1]):
            self.put(iy + index, text_x, fit_text(text, text_w), color, panel=True)
        self.put(
            iy + ih - 1, ix, "Enter или Esc — продолжить", "dim", panel=True, dim=True
        )
        self.scr.refresh()
        self.getkey()
        self.music.play(self.music_context())

    # ------------------------------------------------------------------
    # Анимации и эффекты боя
    # ------------------------------------------------------------------

    def play_events(self, events: list) -> None:
        if not events:
            return
        if not self.animations:
            self.draw_game()
            return
        animated = 0
        for event in events:
            if not self.running:
                break
            if event.kind in ANIMATED and animated < 4:
                self.animate_event(event)
                animated += 1
        self.draw_game()
        self.set_timeout(160 if self.animations else -1)

    def animate_event(self, event) -> None:
        kind = event.kind
        if kind == "victory":
            self.fx_victory(event)
            return
        if kind == "defeat":
            self.fx_defeat(event)
            return
        if kind == "levelup":
            self.fx_levelup(event)
            return
        if kind == "quest":
            rect = self.layout.get("player")
            if rect:
                self.fx_quest(event)
            return
        if kind == "study":
            rect = self.layout.get("player")
            if rect:
                self.fx_sparkles(rect, "cyan", 0, "study")
            return
        if kind == "loot":
            self.fx_loot(event)
            return
        if kind == "charge":
            rect = self.layout.get("enemy")
            if rect:
                self.fx_charge(rect)
            return
        rect = (
            self.layout.get("enemy")
            if event.target == "enemy"
            else self.layout.get("player")
        )
        if not rect:
            return
        if kind == "attack_enemy":
            self.fx_hit(rect, event, "enemy")
        elif kind == "spell_enemy":
            self.fx_spell(
                rect, event.element or "физический", event.value, event.critical
            )
        elif kind == "attack_player":
            self.fx_hit(rect, event, "player")
        elif kind in ("ability", "summon"):
            self.fx_spell(rect, event.element or "тьма", 0, event.critical)
        elif kind in (
            "heal",
            "heal_enemy",
            "mana",
            "shield",
            "status_player",
            "status_enemy",
            "fury",
        ):
            color = (
                event.element
                if event.element in ELEMENT_COLORS.values()
                or event.element in ELEMENT_COLORS
                else EVENT_COLORS.get(kind, "green")
            )
            if color not in (
                "red",
                "green",
                "yellow",
                "blue",
                "magenta",
                "cyan",
                "white",
                "gray",
                "gold",
                "orange",
                "purple",
                "teal",
                "hp",
                "mp",
                "xp",
                "danger",
            ):
                color = EVENT_COLORS.get(kind, "green")
            self.fx_sparkles(rect, color, event.value, kind)

    def fx_hit(self, rect: tuple[int, int, int, int], event, target: str) -> None:
        self.sfx.play("hit")
        y, x, height, width = rect
        if height < 2 or width < 2:
            return
        color = (
            "gold" if event.critical else ("red" if target == "player" else "yellow")
        )
        text = ("КРИТ " if event.critical else "") + f"-{event.value:.0f}"
        for frame in range(9):
            self.draw_game()
            self.outline(
                rect, color if frame % 2 == 0 else "white", double=frame % 2 == 0
            )
            for _ in range(4):
                if target == "player":
                    px = x + (0 if self.rng.random() < 0.5 else width - 1)
                    py = y + self.rng.randrange(max(1, height))
                    self.put(
                        py, px, self.rng.choice(("*", "x", "+", "·")), color, bold=True
                    )
                else:
                    px = x + 1 + self.rng.randrange(max(1, width - 2))
                    py = y + 1 + self.rng.randrange(max(1, height - 2))
                    self.put(
                        py,
                        px,
                        self.rng.choice(("*", "x", "+", "·")),
                        color,
                        panel=True,
                        bold=True,
                    )
            ty = y + height - 3 if target == "player" else y + height // 2 - frame // 2
            tx = x + max(0, (width - len(text)) // 2)
            self.put(ty, tx, text, color, panel=True, bold=True)
            self.scr.refresh()
            if self.wait(28):
                break

    def fx_spell(
        self,
        rect: tuple[int, int, int, int],
        element: str,
        value: float,
        critical: bool = False,
    ) -> None:
        y, x, height, width = rect
        if height < 2 or width < 2:
            return
        chars, colors, rising = ELEMENT_FX.get(element, ELEMENT_FX["физический"])
        particles = [
            (
                x + 1 + self.rng.randrange(max(1, width - 2)),
                y + 1 + self.rng.randrange(max(1, height - 2)),
                self.rng.uniform(0.4, 1.3),
                self.rng.choice(chars),
                self.rng.choice(colors),
            )
            for _ in range(22)
        ]
        text = f"-{value:.0f}" if value else ""
        for frame in range(12):
            self.draw_game()
            self.outline(rect, colors[frame % len(colors)])
            for px, py, speed, glyph, particle_color in particles:
                if rising:
                    ny = int(py - frame * speed)
                else:
                    ny = int(py + frame * speed)
                nx = px + ((frame + px) % 3) - 1
                self.put(ny, nx, glyph, particle_color, panel=True, bold=True)
            if text:
                ty = y + height // 2 - frame // 2
                tx = x + max(0, (width - len(text)) // 2)
                color = "gold" if critical else colors[0]
                self.put(ty, tx, text, color, panel=True, bold=True)
            self.scr.refresh()
            if self.wait(26):
                break

    def fx_sparkles(
        self, rect: tuple[int, int, int, int], color: str, value: float, kind: str
    ) -> None:
        y, x, height, width = rect
        if height < 2 or width < 2:
            return
        glyph = {
            "heal": "+",
            "heal_enemy": "+",
            "mana": "*",
            "shield": "#",
            "fury": "!",
        }.get(kind, "*")
        particles = [
            (
                x + 1 + self.rng.randrange(max(1, width - 2)),
                y + min(height - 2, 4 + self.rng.randrange(max(1, height - 5))),
                self.rng.uniform(0.5, 1.2),
                self.rng.choice((glyph, "+", "*", "·")),
            )
            for _ in range(18)
        ]
        text = f"+{value:.0f}" if value else ""
        for frame in range(10):
            self.draw_game()
            self.outline(rect, color)
            for px, py, speed, particle in particles:
                ny = int(py - frame * speed)
                self.put(ny, px, particle, color, panel=True, bold=True)
            if text:
                ty = y + height - 3
                tx = x + max(0, (width - len(text)) // 2)
                self.put(ty, tx, text, color, panel=True, bold=True)
            self.scr.refresh()
            if self.wait(28):
                break

    def fx_charge(self, rect: tuple[int, int, int, int]) -> None:
        y, x, height, width = rect
        if height < 2 or width < 2:
            return
        label = "!!! ГОТОВИТ УДАР !!!"
        for frame in range(8):
            self.draw_game()
            self.outline(rect, "red" if frame % 2 == 0 else "gold")
            self.put(
                y + 1,
                x + max(0, (width - len(label)) // 2),
                label,
                "red",
                panel=True,
                bold=True,
            )
            self.scr.refresh()
            if self.wait(36):
                break

    def fx_loot(self, event) -> None:
        rect = self.layout.get("player")
        if not rect:
            return
        y, x, height, width = rect
        text = f"+{event.value:.0f}" if event.value else "добыча"
        color = "gold"
        for frame in range(8):
            self.draw_game()
            self.outline(rect, "gold")
            ty = y + height - 3
            tx = x + max(0, (width - len(text)) // 2)
            self.put(ty, tx, text, color, panel=True, bold=True)
            self.scr.refresh()
            if self.wait(30):
                break

    def fx_banner(
        self, title: str, lines: list[str], color: str = "gold", duration: int = 900
    ) -> None:
        self.draw_game()
        width = min(
            self.w - 4,
            max(44, min(68, max((len(line) for line in lines), default=10) + 6)),
        )
        height = min(self.h - 2, len(lines) + 4)
        y = max(1, (self.h - height) // 2)
        x = max(1, (self.w - width) // 2)
        self.box(y, x, height, width, title, color)
        for index, line in enumerate(lines[: height - 4]):
            self.put(
                y + 2 + index, x + 2, fit_text(line, width - 4), "white", panel=True
            )
        self.scr.refresh()
        self.wait(duration)

    def fx_victory(self, event) -> None:
        self.music.play("victory")
        burst_frames = 8
        for frame in range(burst_frames):
            self.draw_game()
            cx, cy = self.w // 2, max(4, self.h // 2 - 2)
            for _ in range(10):
                angle = self.rng.random() * 6.283
                distance = 2 + frame * 1.6
                px = int(cx + distance * math.cos(angle) * 1.8)
                py = int(cy + distance * math.sin(angle))
                self.put(
                    py, px, self.rng.choice(("*", "+", "✦", "·")), "gold", bold=True
                )
            self.scr.refresh()
            if self.wait(26):
                break
        lines = wrap_text(event.text, 60)
        lines.append("Добыча и опыт записаны в журнал.")
        self.fx_banner("ПОБЕДА", lines, "gold", 1000)
        self.music.play("world")

    def fx_levelup(self, event) -> None:
        self.sfx.play("levelup")
        rect = self.layout.get("player")
        if rect:
            self.fx_sparkles(rect, "gold", 0, "mana")
        lines = wrap_text(event.text, 56)
        lines.append("Характеристики выросли. Здоровье и мана восстановлены.")
        self.fx_banner("НОВЫЙ УРОВЕНЬ", lines, "accent2", 1100)

    def fx_defeat(self, event) -> None:
        self.music.play("defeat")
        self.draw_game()
        width = min(self.w - 4, 58)
        height = min(self.h - 3, len(get_art("skull")) + 6)
        x = (self.w - width) // 2
        y = 1
        self.box(y, x, height, width, "ПОРАЖЕНИЕ", "red")
        art_lines = get_art("skull")
        art_x = x + max(2, (width - art_width(art_lines)) // 2)
        self.art(y + 1, art_x, art_lines, "red", panel=True, max_h=height - 5)
        lines = wrap_text(event.text, width - 4)
        text_y = y + height - 3
        for index, line in enumerate(lines[:2]):
            self.put(
                text_y + index, x + 2, fit_text(line, width - 4), "white", panel=True
            )
        self.scr.refresh()
        self.wait(1600)
        self.music.play("world")

    def fx_quest(self, event) -> None:
        self.draw_game()
        sparkle_rect = (2, max(1, (self.w - 40) // 2), 3, min(40, self.w - 2))
        self.fx_sparkles(sparkle_rect, "gold", 0, "mana")
        text = event.text
        width = min(self.w - 4, max(48, min(78, len(text) + 6)))
        x = (self.w - width) // 2
        y = 2
        self.box(y, x, 4, width, "ЗАДАНИЕ", "accent2")
        self.put(y + 1, x + 2, fit_text(text, width - 4), "gold", panel=True, bold=True)
        self.scr.refresh()
        self.wait(850)


def run(animations: bool | None = None, music: bool | None = None) -> None:
    """Запускает curses-приложение."""
    import sys

    def main(stdscr) -> None:
        app = GameApp(stdscr)
        if animations is not None:
            app.animations = animations
        if music is not None:
            app.music.enabled = music
        app.music.start()
        try:
            app.run()
        finally:
            app.music.stop()

    try:
        curses.wrapper(main)
    except curses.error as error:
        print(f"Не удалось запустить терминальный интерфейс: {error}", file=sys.stderr)
    except KeyboardInterrupt:
        pass
