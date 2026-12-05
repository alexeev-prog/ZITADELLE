"""Игровая логика: ходы, бой, магазин, квесты и события.

Модуль ничего не печатает. Он складывает структурированные события,
которые интерфейс проигрывает анимациями и строками журнала.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from random import Random

from gamecore.classes import (
    Enemy,
    Item,
    Player,
    make_armor,
    make_consumable,
    make_weapon,
)
from gamecore.constants import (
    ARMOR_NAMES,
    CONSUMABLES,
    CRIT_MULTIPLIER,
    ENEMY_ABILITIES,
    MATERIALS,
    QUEST_DATA,
    RARITY,
    SKILL_DATA,
    SPELL_DATA,
    SPELL_SCHOOL_BY_ELEMENT,
    SPELL_SCHOOLS,
    STATUS_DATA,
    WEAPON_NAMES,
    WEATHER_DATA,
    WEATHER_EFFECTS,
    element_multiplier,
)
from gamecore.world import NPCS, WorldState


@dataclass
class Event:
    kind: str
    text: str
    value: float = 0.0
    element: str | None = None
    target: str = ""
    critical: bool = False
    extra: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Offer:
    key: str
    name: str
    price: int
    desc: str
    item: Item | None = None
    service: str | None = None

    @property
    def category(self) -> str:
        """Категория для вкладок магазина."""
        if self.key.startswith("weapon"):
            return "weapon"
        if self.key.startswith("armor"):
            return "armor"
        if self.service in ("rest", "repair"):
            return "service"
        return "consumable"


class GameSession:
    """Один поход героя. Все проверки хода находятся здесь."""

    def __init__(
        self,
        player: Player,
        world: WorldState,
        rng: Random | None = None,
    ) -> None:
        self.player = player
        self.world = world
        self.rng = rng or Random()
        self.enemy: Enemy | None = None
        self.turn = 0
        self.analyzed = False
        self.combo = 0
        self.summons: list[dict] = []
        self.pending: list[Event] = []
        self.log: list[Event] = []
        self.offers = self._make_offers()
        self.last_boss = False

    # ------------------------------------------------------------------
    # События
    # ------------------------------------------------------------------

    def emit(self, kind: str, text: str, **kwargs) -> Event:
        event = Event(kind, text, **kwargs)
        self.pending.append(event)
        self.log.append(event)
        self.log = self.log[-160:]
        return event

    def drain_events(self) -> list[Event]:
        events = self.pending
        self.pending = []
        return events

    @property
    def merchant_available(self) -> bool:
        return self.world.location.shop and self.enemy is None

    def weather_effect(self, key: str) -> float:
        return WEATHER_EFFECTS.get(self.world.weather, {}).get(key, 0.0)

    # ------------------------------------------------------------------
    # Магазин
    # ------------------------------------------------------------------

    def _make_offers(self) -> list[Offer]:
        level = self.player.level
        rarity = "rare" if level >= 3 else "common"
        offers: list[Offer] = [
            Offer(
                "heal_potion",
                "Зелье здоровья",
                25,
                CONSUMABLES["Зелье здоровья"]["desc"],
                make_consumable("Зелье здоровья"),
            ),
            Offer(
                "mana_potion",
                "Зелье маны",
                30,
                CONSUMABLES["Зелье маны"]["desc"],
                make_consumable("Зелье маны"),
            ),
            Offer(
                "elixir",
                "Эликсир",
                70,
                CONSUMABLES["Эликсир"]["desc"],
                make_consumable("Эликсир"),
            ),
            Offer(
                "antidote",
                "Противоядие",
                20,
                CONSUMABLES["Противоядие"]["desc"],
                make_consumable("Противоядие"),
            ),
            Offer(
                "bomb",
                "Бомба",
                40,
                CONSUMABLES["Бомба"]["desc"],
                make_consumable("Бомба"),
            ),
        ]

        for index in range(2):
            weapon_name = self.rng.choice(WEAPON_NAMES[rarity])
            weapon_element = (
                self.rng.choice(("огонь", "лёд", "электричество", "яд", None))
                if rarity == "rare"
                else None
            )
            weapon = make_weapon(weapon_name, level, rarity, weapon_element, self.rng)
            offers.append(
                Offer(
                    f"weapon{index + 1}",
                    weapon.name,
                    int(18 + weapon.damage * 7 + level * 12),
                    f"Урон {weapon.damage:.0f}"
                    + (f" · {weapon.element}" if weapon.element else "")
                    + f" · {weapon.rarity}",
                    weapon,
                )
            )

        for index in range(2):
            armor_name = self.rng.choice(ARMOR_NAMES[rarity])
            armor = make_armor(armor_name, level, rarity)
            offers.append(
                Offer(
                    f"armor{index + 1}",
                    armor.name,
                    int(20 + armor.defense * 14 + level * 10),
                    f"Защита {armor.defense:.0f} · {armor.rarity}",
                    armor,
                )
            )

        offers += [
            Offer(
                "rest",
                "Комната в таверне",
                15,
                "Полностью восстановить силы.",
                service="rest",
            ),
            Offer(
                "repair",
                "Починка снаряжения",
                25,
                "Восстановить прочность оружия и брони.",
                service="repair",
            ),
        ]

        relations = {
            name: int(data.get("relation", 0))
            for name, data in self.player.factions.items()
        }
        if relations.get("Гильдия Воров", 0) >= 60:
            weapon = make_weapon("Клинок ночи", level + 1, "epic", "тьма", self.rng)
            offers.append(
                Offer(
                    "weapon_night",
                    weapon.name,
                    int(180 + level * 30),
                    f"Урон {weapon.damage:.0f} · тьма · epic",
                    weapon,
                )
            )
        if relations.get("Гильдия Магов", 0) >= 50:
            weapon = make_weapon(
                "Посох стихий", level + 1, "epic", "электричество", self.rng
            )
            offers.append(
                Offer(
                    "weapon_storm",
                    weapon.name,
                    int(170 + level * 30),
                    f"Урон {weapon.damage:.0f} · молния · epic",
                    weapon,
                )
            )
        if relations.get("Гильдия Кузнецов", 0) >= 50:
            armor = make_armor("Броня рун", level + 1, "epic")
            offers.append(
                Offer(
                    "armor_rune",
                    armor.name,
                    int(190 + level * 25),
                    f"Защита {armor.defense:.0f} · epic",
                    armor,
                )
            )
        if relations.get("Орден Света", 0) >= 60:
            armor = make_armor("Доспех паладина", level + 1, "legendary")
            offers.append(
                Offer(
                    "armor_light",
                    armor.name,
                    int(260 + level * 30),
                    f"Защита {armor.defense:.0f} · legendary",
                    armor,
                )
            )
        return offers

    def price_for(self, offer: Offer) -> int:
        price = offer.price
        discount = self.player.race_data.get(
            "discount", 0.15 if self.player.race == "хоббит" else 0.0
        )
        relations = {
            name: int(data.get("relation", 0))
            for name, data in self.player.factions.items()
        }
        thieves = relations.get("Гильдия Воров", 0)
        if thieves >= 40:
            discount += 0.05
        if thieves >= 70:
            discount += 0.05
        if offer.category == "consumable" and relations.get("Гильдия Магов", 0) >= 50:
            discount += 0.05
        if (
            offer.category in ("weapon", "armor")
            and relations.get("Гильдия Кузнецов", 0) >= 50
        ):
            discount += 0.10
        if offer.category == "armor" and relations.get("Орден Света", 0) >= 60:
            discount += 0.05
        if offer.category == "consumable" and relations.get("Культ Бездны", 0) >= 50:
            discount += 0.05
        price = int(price * (1 - min(0.40, discount)))
        return max(1, price)

    def discount_for(self, offer: Offer) -> int:
        """Скидка в процентах для подписи в магазине."""
        if offer.price <= 0:
            return 0
        return max(0, round((1 - self.price_for(offer) / offer.price) * 100))

    def buy(self, index: int) -> bool:
        if not self.merchant_available or not 0 <= index < len(self.offers):
            self.emit("warning", "Торговля доступна только в Люгенбурге вне боя.")
            return False
        offer = self.offers[index]
        price = self.price_for(offer)
        if self.player.gold < price:
            self.emit("warning", "Недостаточно золота.")
            return False
        if offer.service == "repair":
            items = [
                item
                for item in (self.player.weapon, self.player.armor_item)
                if item is not None
            ]
            if not items:
                self.emit("warning", "Нечего чинить.")
                return False
        self.player.gold -= price
        if offer.item:
            self.player.pickup(deepcopy(offer.item))
            self.emit("shop", f"Куплено: {offer.name} за {price} золота.")
        elif offer.service == "rest":
            self.player.hp = self.player.max_hp
            self.player.mana = self.player.max_mana
            self.player.effects.clear()
            self.player.shield = 0
            self.world.advance_time()
            self.emit("rest", "Вы отдохнули. Здоровье и мана восстановлены.")
        elif offer.service == "repair":
            repaired = 0
            if self.player.weapon:
                repaired += self.player.weapon.repair()
            if self.player.armor_item:
                repaired += self.player.armor_item.repair()
            self.emit("shop", f"Снаряжение починено (+{repaired} прочности).")
        return True

    def sell(self, key: str) -> bool:
        if not self.merchant_available or key not in self.player.inventory:
            return False
        item = self.player.inventory[key]
        if item.type in ("quest", "material"):
            self.emit("warning", "Этот предмет нельзя продать.")
            return False
        price = max(1, int(item.value * 0.65))
        del self.player.inventory[key]
        self.player.gold += price
        self.emit("shop", f"Продано: {item.name} за {price} золота.")
        return True

    def craft(self, name: str) -> bool:
        if not self.world.location.craft:
            self.emit("warning", "Кузница есть только в Люгенбурге.")
            return False
        item = self.player.craft(name)
        if not item:
            self.emit("warning", "Недостаточно материалов.")
            return False
        self.emit("loot", f"Создано: {item.name}.")
        return True

    # ------------------------------------------------------------------
    # Мир
    # ------------------------------------------------------------------

    def travel(self, target: str) -> bool:
        if self.enemy:
            self.emit("warning", "Сначала завершите бой или сбегите.")
            return False
        moved, message = self.world.travel(target)
        self.emit("travel" if moved else "warning", message)
        if not moved:
            return False
        self.player.terrain = self.world.location.terrain
        location = self.world.location
        if location.danger > 0:
            chance = 0.45 + location.danger * 0.10
            if self.rng.random() < chance:
                self.start_battle()
        return True

    def rest(self) -> bool:
        if self.enemy:
            self.emit("warning", "В бою не отдохнуть.")
            return False
        if not self.world.location.rest:
            self.emit("warning", "Отдохнуть можно только в Люгенбурге.")
            return False
        cost = 12
        if self.player.gold < cost:
            self.emit("warning", "Не хватает золота на комнату.")
            return False
        self.player.gold -= cost
        self.player.hp = self.player.max_hp
        self.player.mana = self.player.max_mana
        self.player.effects.clear()
        self.player.shield = 0
        self.world.advance_time()
        self.emit("rest", f"Ночь в таверне ({cost} золота). Силы восстановлены.")
        return True

    def study_cost(self, key: str) -> tuple[int, int] | None:
        data = SPELL_DATA.get(key)
        if not data:
            return None
        cost = int(data.get("cost", 0))
        base = int(data.get("base", 0) or 0)
        gold = 40 + cost * 2 + base // 2
        mana = max(4, cost // 2)
        return gold, mana

    def study_offers(self) -> list[dict]:
        if self.world.location_id != "collegium":
            return []
        offers = []
        for key, data in SPELL_DATA.items():
            if key in self.player.spells:
                continue
            costs = self.study_cost(key)
            if not costs:
                continue
            gold, mana = costs
            school_key = SPELL_SCHOOL_BY_ELEMENT.get(data.get("element") or "", "тайна")
            school = SPELL_SCHOOLS.get(school_key, {}).get("name", "Тайные знания")
            offers.append(
                {
                    "key": key,
                    "name": data["name"],
                    "desc": data.get("desc", ""),
                    "gold": gold,
                    "mana": mana,
                    "school": school,
                }
            )
        return offers

    def study_spell(self, key: str) -> bool:
        if self.enemy:
            self.emit("warning", "В бою учиться некогда.")
            return False
        if self.world.location_id != "collegium":
            self.emit("warning", "Изучать заклинания можно только в Коллегии магов.")
            return False
        if key not in SPELL_DATA or key in self.player.spells:
            self.emit("warning", "Это заклинание уже известно.")
            return False
        costs = self.study_cost(key)
        if not costs:
            return False
        gold, mana = costs
        if self.player.gold < gold:
            self.emit("warning", f"Нужно {gold} золота для изучения.")
            return False
        if self.player.mana < mana:
            self.emit("warning", f"Нужно {mana} маны для изучения.")
            return False
        self.player.gold -= gold
        self.player.mana -= mana
        if not self.player.learn_spell(key):
            self.player.gold += gold
            self.player.mana += mana
            self.emit("warning", "Не удалось изучить заклинание.")
            return False
        self.emit(
            "study",
            f"Изучено «{SPELL_DATA[key]['name']}»: -{gold} золота, -{mana} маны.",
        )
        self.emit("quest", f"Коллегия открыла вам «{SPELL_DATA[key]['name']}».")
        return True

    def explore(self) -> bool:
        if self.enemy:
            return False
        self.world.advance_time()
        location = self.world.location
        self.emit("info", f"Вы исследуете «{location.name}»...")
        if location.id in ("forest", "dungeon"):
            self._advance_quest("explore", location.id, location.id)

        if location.id == "lugenburg":
            if self._active_quest("thieves"):
                self._advance_quest("explore", "lugenburg", "lugenburg")
                self.emit(
                    "quest",
                    "В пыльном архиве ратуши вы находите папку с печатями.",
                )
            if self.rng.random() < 0.5:
                gold = self.rng.randint(8, 20) + self.player.level * 2
                self.player.gold += gold
                self.player.stats["gold_earned"] += gold
                self.emit("loot", f"В переулке вы находите {gold} золота.", value=gold)
            else:
                material = self.rng.choice(("травы", "кристалл", "кожа"))
                amount = self.rng.randint(1, 2)
                self._add_material(material, amount)
                self.emit("loot", f"Найдено: {material} ×{amount}.")
            return True

        if location.id == "ruins" and self._active_quest("artifact"):
            self._advance_quest("explore", "ruins", "ruins")
            self.emit(
                "quest",
                "Среди обломков алтаря мерцает осколок древней печати.",
            )
            return True

        if self.world.location.id == "dungeon" and self._can_spawn_dragon():
            if self.rng.random() < 0.45:
                self.emit("boss", "Из глубины доносится тяжёлое дыхание...")
                self.start_battle(boss=True)
                return True

        if self.rng.random() < 0.66:
            self.start_battle()
            return True

        if self.rng.random() < 0.5:
            gold = self.rng.randint(6, 18) + self.player.level * 3
            self.player.gold += gold
            self.player.stats["gold_earned"] += gold
            self.emit("loot", f"Вы находите тайник: {gold} золота.", value=gold)
        else:
            material = self.rng.choice(list(MATERIALS))
            amount = self.rng.randint(1, 2) + (1 if self.player.race == "гном" else 0)
            self._add_material(material, amount)
            self.emit("loot", f"Найдено: {material} ×{amount}.")
        return True

    def talk(self, npc_id: str | None = None) -> bool:
        if self.enemy:
            self.emit("warning", "Во время боя разговаривать некогда.")
            return False
        candidates = [
            NPCS[key]
            for key in self.world.location.npcs
            if key in NPCS and NPCS[key].location == self.world.location_id
        ]
        if not candidates:
            self.emit("info", "Здесь не с кем поговорить.")
            return False
        if npc_id is None:
            npc = candidates[0]
        else:
            npc = next((item for item in candidates if item.id == npc_id), None)
            if npc is None:
                self.emit("info", "Этот собеседник не здесь.")
                return False
        for line in npc.dialogue:
            self.emit("npc", f"{npc.name}: {line}", extra={"npc": npc.id})

        for quest_id in npc.completes:
            self._advance_quest("talk", npc.id, self.world.location_id)

        for quest_id in npc.offers:
            quest = self.player.quests.get(quest_id)
            if quest and quest.completed:
                self.emit("npc", f"{npc.name}: «Благодарю за помощь, странник.»")
            elif quest:
                self.emit("info", f"Задание «{quest.name}» уже записано в журнал.")
            elif not self.player.quest_requirements_met(quest_id):
                name = QUEST_DATA.get(quest_id, {}).get("name", quest_id)
                self.emit(
                    "info",
                    f"«{name}» пока недоступно: сначала завершите предыдущие задания.",
                )
            else:
                new_quest = self.player.add_quest(quest_id)
                if new_quest:
                    self.emit(
                        "quest",
                        f"{npc.name} поручает задание: «{new_quest.name}».",
                    )
                    self.emit("info", new_quest.hint)
        self.world.advance_time()
        return True

    def _add_material(self, material: str, amount: int) -> None:
        self.player.materials[material] = (
            self.player.materials.get(material, 0) + amount
        )

    def _active_quest(self, quest_id: str) -> bool:
        quest = self.player.quests.get(quest_id)
        return bool(quest and not quest.completed)

    def _can_spawn_dragon(self) -> bool:
        if self.world.flags.get("dragon_defeated"):
            return False
        quest = self.player.quests.get("dragon")
        return bool(quest and not quest.completed and self.player.level >= 5)

    # ------------------------------------------------------------------
    # Квесты
    # ------------------------------------------------------------------

    def _advance_quest(
        self, kind: str, target: str, location: str | None = None
    ) -> None:
        for quest in list(self.player.quests.values()):
            if quest.completed or quest.kind != kind:
                continue
            if quest.location and quest.location != location:
                continue
            if kind == "kill":
                if quest.target not in target and quest.target != location:
                    continue
            elif quest.target != target:
                continue
            if quest.advance():
                self._complete_quest(quest)

    def _complete_quest(self, quest) -> None:
        if self.player.flags.get(f"reward:{quest.id}"):
            return
        completed = self.player.complete_quest(quest.id)
        if not completed:
            return
        self.emit(
            "quest",
            f"Задание «{quest.name}» выполнено! "
            f"+{quest.reward.get('xp', 0)} XP, +{quest.reward.get('gold', 0)} золота.",
        )
        for faction, value in quest.reputation.items():
            self.emit("quest", f"Репутация с «{faction}» +{value}.")
        if quest.next_quest:
            next_name = QUEST_DATA.get(quest.next_quest, {}).get(
                "name", quest.next_quest
            )
            self.emit(
                "quest",
                f"Новая глава: «{next_name}». Вернитесь к квестодателю.",
            )

    # ------------------------------------------------------------------
    # Бой
    # ------------------------------------------------------------------

    def start_battle(self, enemy: Enemy | None = None, boss: bool = False) -> None:
        if self.enemy:
            return
        self.enemy = enemy or self.world.create_enemy(self.player, self.rng, boss)
        self.turn = 0
        self.analyzed = False
        self.combo = 0
        self.summons = []
        self.last_boss = self.enemy.boss
        self.player.effects.clear()
        self.player.shield = 0.0
        self.player.defending = False
        self.player.fury_available = self.player.race == "орк" or bool(
            self.player.race_data.get("fury")
        )
        self.enemy.choose_intent(self.rng, self.player)
        tag = "БОСС" if self.enemy.boss else "Бой"
        self.emit(
            "battle",
            f"{tag}: {self.enemy.name} ({self.enemy.level} ур.). {self.enemy.intent.text()}",
            target="enemy",
        )
        if self.enemy.boss:
            self.emit("boss", self.enemy.lore, target="enemy")
        elif self.enemy.lore:
            self.emit("info", self.enemy.lore)
        weather = WEATHER_DATA.get(self.world.weather)
        if weather:
            self.emit(
                "weather",
                f"Погода: {weather['short'].lower()} — {weather['effect']}.",
                target="player",
                extra={"weather": self.world.weather},
            )

    # --- действия героя ------------------------------------------------

    def attack(self) -> bool:
        if not self.enemy:
            return False
        damage, critical, element = self.player.attack_roll(self.rng)
        if element == "электричество":
            damage *= 1 + self.weather_effect("electric")
        if element == "огонь":
            damage *= 1 + self.weather_effect("fire")
        if not critical:
            bonus_crit = self.weather_effect("crit")
            if bonus_crit > 0 and self.rng.random() < bonus_crit:
                critical = True
                damage *= CRIT_MULTIPLIER
        combo_bonus = min(0.30, self.combo * 0.04)
        damage *= 1 + combo_bonus
        self.emit(
            "attack_enemy",
            f"Вы бьёте {self.enemy.name}."
            + (f" Серия {self.combo + 1}: +{combo_bonus * 100:.0f}% урона." if self.combo else ""),
            target="enemy",
            element=element,
        )
        actual = self._hit_enemy(damage, element, physical=True, critical=critical)
        if actual > 0:
            self.combo += 1
            if self.combo in (3, 5):
                self.emit(
                    "info",
                    f"Серия {self.combo}! Следующий удар получит +{min(0.30, self.combo * 0.04) * 100:.0f}% урона.",
                    target="player",
                )
        else:
            self.combo = 0
        if self.player.weapon:
            self.player.weapon.wear()
        self._after_player_action()
        return True

    def cast(self, key: str) -> bool:
        self.combo = 0
        spell = self.player.spells.get(key)
        if not spell:
            self.emit("warning", "Такое заклинание ещё не изучено.")
            return False
        if self.player.mana < spell.cost:
            self.emit("warning", "Недостаточно маны. Ход не потрачен.")
            return False
        needs_enemy = spell.kind in (
            "damage",
            "damage_heal",
            "drain",
            "debuff",
            "escape",
        )
        if needs_enemy and not self.enemy:
            self.emit("warning", "Для этого заклинания нужна цель.")
            return False
        if spell.kind == "escape" and self.enemy and self.enemy.boss:
            self.emit("warning", "Дракон не отпустит вас так просто.")
            return False

        self.player.mana -= spell.cost
        self.player.stats["spells_cast"] += 1
        self.emit(
            "spell_cast",
            f"Вы произносите «{spell.name}».",
            element=spell.element,
            target="player",
        )

        if spell.kind == "escape":
            self.emit(
                "flee",
                "Пространство сворачивается — вы покидаете бой.",
                target="player",
            )
            self._end_battle()
            return True

        if spell.kind in ("damage", "damage_heal"):
            power = self.player.spell_damage(spell)
            self._hit_enemy(power, spell.element, magic=True)
            if spell.heal and self.enemy:
                healed = self.player.take_health(spell.heal + self.player.wisdom)
                if healed:
                    self.emit(
                        "heal",
                        f"Свет залечивает {healed:.0f} HP.",
                        value=healed,
                        target="player",
                        element="свет",
                    )
            if spell.effect and self.enemy:
                self._try_status(self.enemy, spell.effect, spell.chance)
        elif spell.kind == "heal":
            healed = self.player.take_health(self.player.spell_heal(spell))
            self.emit(
                "heal",
                f"Восстановлено {healed:.0f} HP.",
                value=healed,
                target="player",
                element="свет",
            )
        elif spell.kind == "mana":
            restored = self.player.restore_mana(spell.base + self.player.wisdom)
            self.emit(
                "mana",
                f"Восстановлено {restored:.0f} маны.",
                value=restored,
                target="player",
            )
        elif spell.kind == "shield":
            amount = self.player.spell_shield(spell)
            self.player.add_shield(amount)
            self.emit(
                "shield",
                f"Барьер поглотит {amount:.0f} урона.",
                value=amount,
                target="player",
                element=spell.element,
            )
        elif spell.kind == "buff":
            self._apply_buff(spell.effect, spell.element)
        elif spell.kind == "debuff":
            if self.enemy:
                self._try_status(self.enemy, spell.effect, 1.0)
        elif spell.kind == "drain":
            if self.enemy:
                power = self.player.spell_damage(spell)
                dealt = self._hit_enemy(power, spell.element, magic=True)
                healed = self.player.take_health(dealt * 0.5)
                if healed:
                    self.emit(
                        "heal",
                        f"Вы поглощаете {healed:.0f} HP.",
                        value=healed,
                        target="player",
                        element="тьма",
                    )

        self._after_player_action()
        return True

    def skill(self, key: str) -> bool:
        self.combo = 0
        skill = self.player.skills.get(key)
        if not skill:
            self.emit("warning", "Умение пока недоступно.")
            return False
        if not skill.ready:
            self.emit(
                "warning", f"«{skill.name}» будет готово через {skill.remaining} х."
            )
            return False
        data = SKILL_DATA[key]
        if data.get("kind") in ("damage", "drain", "summon") and not self.enemy:
            self.emit("warning", "Умение требует цели.")
            return False
        skill.remaining = skill.cooldown
        self.emit(
            "skill",
            f"Умение «{skill.name}»!",
            target="player",
            element=data.get("element"),
        )

        kind = data.get("kind")
        power = self.player.skill_power(key)
        if kind == "damage":
            if data.get("guaranteed_crit"):
                power *= self.player.crit_multiplier
                self._hit_enemy(
                    power,
                    data.get("element"),
                    magic=data.get("scaling") == "wisdom",
                    critical=True,
                )
            else:
                self._hit_enemy(
                    power, data.get("element"), magic=data.get("scaling") == "wisdom"
                )
            if self.enemy and data.get("effect"):
                self._try_status(self.enemy, data["effect"], data.get("chance", 1.0))
        elif kind == "drain":
            if self.enemy:
                dealt = self._hit_enemy(power, data.get("element"), magic=True)
                healed = self.player.take_health(dealt * 0.5)
                if healed:
                    self.emit(
                        "heal",
                        f"Вы забираете {healed:.0f} HP.",
                        value=healed,
                        target="player",
                        element="свет",
                    )
        elif kind == "heal":
            healed = self.player.take_health(
                self.player.max_hp * data.get("power", 0.3)
            )
            self.emit(
                "heal",
                f"Восстановлено {healed:.0f} HP.",
                value=healed,
                target="player",
                element="свет",
            )
        elif kind == "mana":
            restored = self.player.restore_mana(
                self.player.max_mana * data.get("power", 0.4)
            )
            self.emit(
                "mana",
                f"Восстановлено {restored:.0f} маны.",
                value=restored,
                target="player",
            )
        elif kind == "shield":
            amount = self.player.max_hp * data.get("power", 0.2)
            self.player.add_shield(amount)
            self.emit(
                "shield",
                f"Барьер поглотит {amount:.0f} урона.",
                value=amount,
                target="player",
                element="свет",
            )
        elif kind == "buff":
            self._apply_buff(data.get("effect"), data.get("element"))
        elif kind == "heal_over_time":
            self.player.add_effect(data.get("effect", "регенерация"))
            self.emit(
                "status",
                "По телу разливается живительная сила.",
                target="player",
                element="природа",
            )
        elif kind == "summon":
            if self.enemy:
                damage = max(4.0, self.player.wisdom * 2.2 + self.player.level * 2)
                self.summons.append({"damage": damage, "turns": 3, "name": "Дух-слуга"})
                self.emit(
                    "summon",
                    f"Дух-слуга поднимается из тени ({damage:.0f} урона/ход).",
                    target="enemy",
                    element="тьма",
                )

        self._after_player_action()
        return True

    def use_item(self, key: str, in_battle: bool | None = None) -> bool:
        if self.enemy:
            self.combo = 0
        item = self.player.inventory.get(key)
        if not item:
            return False
        if item.type in ("weapon", "armor", "amulet", "ring"):
            old = self.player.equip(key)
            self.emit("equip", f"Экипировано: {item.name}.", target="player")
            if old:
                self.emit("info", f"В сумку убрано: {old.name}.")
            if self.enemy:
                self._after_player_action()
            return True
        result = self.player.use_consumable(key)
        if result is None:
            self.emit("warning", "Этот предмет нельзя использовать.")
            return False
        self.emit(
            result.get("kind", "info"),
            result["text"],
            value=result.get("value", 0),
            target="player",
            element=result.get("element"),
        )
        if self.enemy and result.get("kind") == "bomb":
            self._hit_enemy(result["value"], "огонь", magic=True)
        if self.enemy:
            self._after_player_action()
        return True

    def defend(self) -> bool:
        if not self.enemy:
            return False
        self.combo = 0
        self.player.defending = True
        restored = self.player.restore_mana(self.player.max_mana * 0.05)
        self.emit(
            "block",
            "Вы уходите в глухую защиту: урон следующей атаки снижен."
            + (f" +{restored:.0f} маны." if restored else ""),
            target="player",
        )
        self._after_player_action()
        return True

    def flee(self) -> bool:
        if not self.enemy:
            return False
        self.combo = 0
        if self.enemy.boss:
            self.emit("warning", "Босс не позволит вам уйти.")
            return False
        chance = min(
            0.85, 0.32 + self.player.agility * 0.025 + self.weather_effect("flee")
        )
        if self.rng.random() < chance:
            self.emit(
                "flee", "Вы растворяетесь в тени и покидаете бой.", target="player"
            )
            self._end_battle()
        else:
            self.emit("miss", "Побег не удался!", target="player")
            self._after_player_action()
        return True

    def analyze(self) -> bool:
        if not self.enemy:
            return False
        self.analyzed = True
        enemy = self.enemy
        self.emit(
            "info",
            f"Анализ: {enemy.name}, {enemy.arch_data['title']}, {enemy.level} ур.",
        )
        self.emit(
            "info",
            f"HP {enemy.hp:.0f}/{enemy.max_hp:.0f} · урон ~{enemy.damage:.0f} · броня {enemy.armor:.0f}",
        )
        resist = (
            ", ".join(
                f"{element} {value:+d}%" for element, value in enemy.resistances.items()
            )
            or "нет выраженных слабостей"
        )
        self.emit("info", f"Сопротивления: {resist}.")
        if enemy.abilities:
            names = ", ".join(ENEMY_ABILITIES[key]["name"] for key in enemy.abilities)
            self.emit("info", f"Способности: {names}.")
        self.emit("info", enemy.intent.text() + ".")
        return True

    # --- разрешение хода ----------------------------------------------

    def _after_player_action(self) -> None:
        if not self.enemy:
            return
        if not self.enemy.alive:
            self._victory()
            return
        self._enemy_turn()
        if not self.enemy or not self.player.alive:
            return
        self._end_round()

    def _hit_enemy(
        self,
        amount: float,
        element: str | None,
        physical: bool = False,
        magic: bool = False,
        critical: bool = False,
    ) -> float:
        enemy = self.enemy
        if not enemy:
            return 0.0
        if physical:
            dodge = enemy.dodge_chance + self.weather_effect("enemy_dodge")
            if self.rng.random() < dodge:
                self.emit(
                    "miss",
                    f"{enemy.name} уклоняется от удара.",
                    target="enemy",
                )
                return 0.0
        multiplier = 1.0
        if element:
            multiplier *= element_multiplier(element, enemy.element)
            multiplier *= 1.0 - enemy.resistances.get(element, 0) / 100.0
        if enemy.has_effect("проклятие"):
            multiplier *= 1.0 + STATUS_DATA["проклятие"]["power"]
        amount *= multiplier
        actual = enemy.take_damage(amount)
        self.player.stats["damage_dealt"] += actual
        if element and multiplier >= 1.45:
            self.emit(
                "info",
                f"Стихия «{element}» особенно эффективна против {enemy.name}!",
                target="enemy",
                element=element,
            )
        elif element and multiplier <= 0.75:
            self.emit(
                "info",
                f"{enemy.name} сопротивляется стихии «{element}».",
                target="enemy",
                element=element,
            )
        kind = "spell_enemy" if magic else "attack_enemy"
        suffix = " КРИТ!" if critical else ""
        self.emit(
            kind,
            f"{enemy.name} получает {actual:.0f} урона.{suffix}",
            value=actual,
            element=element,
            target="enemy",
            critical=critical,
        )
        return actual

    def _hit_player(
        self,
        amount: float,
        element: str | None,
        source: str,
        critical: bool = False,
    ) -> float:
        if not self.enemy:
            return 0.0
        if source == "attack":
            dodge = self.player.dodge_chance
            if self.rng.random() < dodge:
                self.emit("dodge", "Вы уклоняетесь от атаки!", target="player")
                return 0.0
        if self.player.defending:
            amount *= 0.45
        result = self.player.take_damage(amount, element)
        if result["absorbed"]:
            self.emit(
                "shield",
                f"Барьер поглощает {result['absorbed']:.0f} урона.",
                value=result["absorbed"],
                target="player",
                element="свет",
            )
        suffix = " КРИТ!" if critical else ""
        self.emit(
            "attack_player",
            f"{self.enemy.name} наносит {result['damage']:.0f} урона.{suffix}",
            value=result["damage"],
            element=element or self.enemy.element,
            target="player",
            critical=critical,
        )
        if result["died"]:
            if self.player.fury_available:
                self.player.fury_available = False
                self.player.hp = max(1, int(self.player.max_hp * 0.25))
                self.player.add_effect("ярость")
                self.emit(
                    "fury", "Ярость орка! Вы отказываетесь падать.", target="player"
                )
            else:
                self._defeat()
        return result["damage"]

    def _enemy_turn(self) -> None:
        enemy = self.enemy
        if not enemy:
            return
        control = enemy.consume_control()
        if control:
            self.emit(
                "status",
                f"{enemy.name} не может действовать: {control}.",
                target="enemy",
            )
            return
        intent = enemy.intent or enemy.choose_intent(self.rng, self.player)

        if intent.kind == "attack":
            damage, critical = enemy.attack_roll(self.rng)
            self._hit_player(damage, enemy.element, "attack", critical)
            enemy.choose_intent(self.rng, self.player)
        elif intent.kind == "charge":
            enemy.begin_ability(intent.key)
            self.emit(
                "charge",
                f"{enemy.name} готовит «{intent.name}»! Следующий удар будет сокрушительным.",
                target="enemy",
                element=intent.element,
            )
            enemy.choose_intent(self.rng, self.player)
        elif intent.kind == "release":
            data = intent.ability or ENEMY_ABILITIES.get(intent.key, {})
            enemy.clear_charge()
            raw = enemy.damage * data.get("power", 1.0) * self.rng.uniform(0.9, 1.1)
            self.emit(
                "ability",
                f"{enemy.name} обрушивает «{intent.name}»!",
                target="enemy",
                element=intent.element,
            )
            self._hit_player(raw, intent.element, "ability")
            if self.player.alive and data.get("effect"):
                self._try_status(self.player, data["effect"], data.get("chance", 1.0))
            if self.enemy:
                enemy.choose_intent(self.rng, self.player)
        elif intent.kind in ("ability", "heal"):
            data = enemy.begin_ability(intent.key)
            if intent.kind == "heal":
                healed = enemy.take_health(enemy.max_hp * data.get("power", 0.2))
                self.emit(
                    "heal_enemy",
                    f"{enemy.name} восстанавливает {healed:.0f} HP.",
                    value=healed,
                    target="enemy",
                    element="тьма",
                )
            elif data.get("kind") == "damage":
                raw = enemy.damage * data.get("power", 1.0) * self.rng.uniform(0.9, 1.1)
                self.emit(
                    "ability",
                    f"{enemy.name} применяет «{intent.name}»!",
                    target="enemy",
                    element=intent.element,
                )
                self._hit_player(raw, intent.element, "ability")
                if self.player.alive and data.get("effect"):
                    self._try_status(
                        self.player, data["effect"], data.get("chance", 1.0)
                    )
            elif data.get("kind") == "drain":
                raw = enemy.damage * data.get("power", 1.0)
                self._hit_player(raw, intent.element, "ability")
                if self.enemy:
                    healed = enemy.take_health(raw * 0.5)
                    self.emit(
                        "heal_enemy",
                        f"{enemy.name} забирает {healed:.0f} HP.",
                        value=healed,
                        target="enemy",
                        element="тьма",
                    )
            elif data.get("kind") == "status":
                self._try_status(
                    self.player, data.get("effect"), data.get("chance", 1.0)
                )
            elif data.get("kind") == "buff":
                enemy.add_effect(data.get("effect", "ярость"))
                self.emit(
                    "status",
                    f"{enemy.name} впадает в ярость.",
                    target="enemy",
                    element="огонь",
                )
            else:
                self.emit(
                    "ability",
                    f"{enemy.name} использует «{intent.name}».",
                    target="enemy",
                )
            if self.enemy:
                enemy.choose_intent(self.rng, self.player)
        self.player.defending = False

    def _end_round(self) -> None:
        if not self.enemy:
            return
        self.player.tick_cooldowns()
        self.enemy.tick_cooldowns()

        if self.summons:
            for summon in list(self.summons):
                if not self.enemy:
                    break
                actual = self._hit_enemy(summon["damage"], "тьма", magic=True)
                self.emit(
                    "summon",
                    f"{summon['name']} наносит {actual:.0f} урона.",
                    value=actual,
                    target="enemy",
                    element="тьма",
                )
                summon["turns"] -= 1
                if summon["turns"] <= 0:
                    self.emit("info", f"{summon['name']} растворяется.")
            self.summons = [summon for summon in self.summons if summon["turns"] > 0]

        for event in self.player.tick_effects():
            self.emit(
                event["kind"],
                event["text"],
                value=event.get("value", 0),
                target="player",
                element=event.get("element"),
            )
        if not self.player.alive:
            self._defeat()
            return

        if self.enemy:
            for event in self.enemy.tick_effects():
                self.emit(
                    event["kind"],
                    event["text"],
                    value=event.get("value", 0),
                    target="enemy",
                    element=event.get("element"),
                )
            if not self.enemy.alive:
                self._victory()
                return

        self.turn += 1
        if self.enemy and not self.enemy.intent:
            self.enemy.choose_intent(self.rng, self.player)

    def _try_status(self, target, key: str | None, chance: float) -> None:
        if not key or key not in STATUS_DATA:
            return
        if self.rng.random() > chance:
            return
        target.add_effect(key)
        name = STATUS_DATA[key]["name"]
        if target is self.player:
            self.emit(
                "status_player",
                f"На вас наложен эффект «{name}».",
                target="player",
                element=STATUS_DATA[key].get("color"),
            )
        else:
            self.emit(
                "status_enemy",
                f"{target.name}: эффект «{name}».",
                target="enemy",
                element=STATUS_DATA[key].get("color"),
            )

    def _apply_buff(self, key: str | None, element: str | None) -> None:
        if not key:
            return
        if key in STATUS_DATA:
            self.player.add_effect(key)
            self.emit(
                "status_player",
                f"Эффект «{STATUS_DATA[key]['name']}» активирован.",
                target="player",
                element=element,
            )

    def _end_battle(self) -> None:
        self.enemy = None
        self.analyzed = False
        self.summons = []
        self.player.shield = 0.0
        self.player.defending = False
        self.player.effects.clear()
        self.turn = 0

    # --- итоги боя ----------------------------------------------------

    def _victory(self) -> None:
        enemy = self.enemy
        if not enemy:
            return
        self.enemy = None
        self.analyzed = False
        self.summons = []
        self.player.shield = 0.0
        self.player.defending = False
        self.player.effects.clear()
        self.turn = 0
        self.player.stats["enemies_killed"] += 1

        gold = enemy.gold
        xp = enemy.xp
        gold_bonus = self.player.race_data.get(
            "gold_bonus", 0.15 if self.player.race == "хоббит" else 0.0
        )
        xp_bonus = self.player.race_data.get(
            "xp_bonus", 0.15 if self.player.race == "человек" else 0.0
        )
        if gold_bonus:
            gold = int(gold * (1 + gold_bonus))
        if xp_bonus:
            xp = int(xp * (1 + xp_bonus))
        self.player.gold += gold
        self.player.stats["gold_earned"] += gold
        self.player.xp += xp
        self.emit(
            "victory",
            f"Победа над {enemy.name}! +{gold} золота, +{xp} XP.",
            value=xp,
            target="enemy",
        )

        self._roll_loot(enemy)

        for tag in enemy.tags:
            self._advance_quest("kill", tag, self.world.location_id)
        if self.world.location_id == "dungeon":
            self._advance_quest("kill", "dungeon", "dungeon")

        if enemy.name == "Дракон":
            self.world.flags["dragon_defeated"] = True
            self.emit(
                "boss", "Дракон повержен. Печать Цитадели дрогнула.", target="enemy"
            )

        while self.player.xp >= self.player.xp_to_next:
            self.player.xp -= self.player.xp_to_next
            gains = self.player.level_up()
            self.emit(
                "levelup",
                f"Новый уровень: {gains['level']}! "
                f"+{gains['hp']} HP, +{gains['mana']} маны.",
                value=gains["level"],
                target="player",
            )
            for spell_name in gains["spells"]:
                self.emit(
                    "learn", f"Изучено заклинание: «{spell_name}».", target="player"
                )
            for skill_name in gains["skills"]:
                self.emit("learn", f"Открыто умение: «{skill_name}».", target="player")

        self.emit("info", "Вы переводите дыхание.")

    def _roll_loot(self, enemy: Enemy) -> None:
        if self.rng.random() < 0.55:
            self.player.pickup(make_consumable("Зелье здоровья"))
            self.emit("loot", "Трофей: Зелье здоровья.")
        if self.rng.random() < 0.65:
            pool = list(MATERIALS)
            if enemy.arch_key == "undead":
                pool += ["светящийся мох", "кристалл"]
            elif enemy.arch_key in ("construct", "dragon"):
                pool += ["мифрил", "железо"]
            elif enemy.arch_key in ("beast",):
                pool += ["кожа", "яд"]
            material = self.rng.choice(pool)
            amount = self.rng.randint(1, 2) + (1 if self.player.race == "гном" else 0)
            self._add_material(material, amount)
            self.emit("loot", f"Трофей: {material} ×{amount}.")
        if self.rng.random() < 0.16 or enemy.boss:
            rarity = (
                "epic" if enemy.boss else self.rng.choice(("common", "rare", "rare"))
            )
            if self.rng.random() < 0.5:
                item = make_weapon(
                    self.rng.choice(WEAPON_NAMES[rarity]),
                    enemy.level,
                    rarity,
                    self.rng.choice((None, "огонь", "лёд", "яд")),
                    self.rng,
                )
            else:
                item = make_armor(
                    self.rng.choice(ARMOR_NAMES[rarity]), enemy.level, rarity
                )
            self.player.pickup(item)
            self.emit(
                "loot", f"Редкая добыча: {item.name} ({RARITY[rarity]['title']})."
            )

    def _defeat(self) -> None:
        if not self.enemy:
            return
        enemy_name = self.enemy.name
        self.enemy = None
        self.analyzed = False
        self.summons = []
        self.player.stats["deaths"] += 1
        lost_gold = int(self.player.gold * 0.2)
        self.player.gold -= lost_gold
        self.player.xp = max(0, int(self.player.xp * 0.9))
        self.player.hp = self.player.max_hp
        self.player.mana = max(1, int(self.player.max_mana * 0.6))
        self.player.effects.clear()
        self.player.shield = 0.0
        self.player.defending = False
        self.player.fury_available = self.player.race == "орк" or bool(
            self.player.race_data.get("fury")
        )
        self.world.location_id = "lugenburg"
        self.world.discovered.add("lugenburg")
        self.world.advance_time()
        self.turn = 0
        self.emit(
            "defeat",
            f"{enemy_name} одолел вас. Стража доставила героя в Люгенбург. "
            f"Потеряно {lost_gold} золота и часть опыта.",
            target="player",
        )
