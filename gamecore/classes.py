"""Модель игры: предметы, эффекты, герой, враги и квесты.

Модуль не знает ничего о терминале: его можно тестировать и
использовать из любого интерфейса.
"""

from __future__ import annotations

from dataclasses import dataclass
from random import Random

from gamecore.constants import (
    ALL_SCHOOLS,
    ARCHETYPE_DATA,
    ARCHETYPES,
    ARMOR_NAMES,
    CLASS_ARCHETYPES,
    CLASS_DATA,
    CLASS_SCHOOLS,
    CONSUMABLES,
    CRIT_MULTIPLIER,
    DAMAGE_VARIANCE,
    ENEMY_ABILITIES,
    ENEMY_TYPES,
    FACTIONS,
    MAGIC_CLASSES,
    ORIGIN_DATA,
    QUEST_DATA,
    RACE_DATA,
    SKILL_DATA,
    SPELL_DATA,
    SPELL_SCHOOL_BY_ELEMENT,
    SPELL_SCHOOLS,
    STARTER_WEAPONS,
    STATUS_DATA,
    STORY_PROGRESS,
    WEAPON_NAMES,
)

# ---------------------------------------------------------------------------
# Эффекты
# ---------------------------------------------------------------------------


@dataclass
class Effect:
    """Временный статус на герое или враге."""

    key: str
    turns: int
    potency: float = 0.0
    source: str = ""

    @property
    def data(self) -> dict:
        return STATUS_DATA.get(self.key, {})

    @property
    def name(self) -> str:
        return self.data.get("name", self.key)

    @property
    def color(self) -> str:
        return self.data.get("color", "white")

    @property
    def kind(self) -> str:
        return self.data.get("kind", "debuff")

    @property
    def short(self) -> str:
        return self.data.get("short", self.key[:3].upper())

    def to_dict(self) -> dict:
        return {"key": self.key, "turns": self.turns, "potency": self.potency}

    @classmethod
    def from_dict(cls, data: dict) -> Effect:
        return cls(
            data["key"], int(data.get("turns", 1)), float(data.get("potency", 0))
        )


# ---------------------------------------------------------------------------
# Предметы
# ---------------------------------------------------------------------------


class Item:
    """Базовый предмет инвентаря."""

    type = "misc"

    def __init__(
        self,
        name: str,
        item_type: str,
        value: float = 0,
        desc: str = "",
        element: str | None = None,
        rarity: str = "common",
    ) -> None:
        self.name = name
        self.type = item_type
        self.value = value
        self.desc = desc
        self.element = element
        self.rarity = rarity

    @property
    def display(self) -> str:
        return self.name

    @property
    def sell_price(self) -> int:
        return max(1, int(self.value * 0.6))

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "type": self.type,
            "value": self.value,
            "desc": self.desc,
            "element": self.element,
            "rarity": self.rarity,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Item:
        item_type = data.get("type", "misc")
        if item_type == "weapon":
            item = Weapon(
                data.get("name", "Оружие"),
                float(data.get("damage", data.get("value", 1))),
                data.get("element"),
                data.get("rarity", "common"),
                float(data.get("durability", 100)),
                float(data.get("crit_bonus", 0)),
            )
            item.value = float(data.get("value", item.value))
            return item
        if item_type == "armor":
            return Armor(
                data.get("name", "Броня"),
                float(data.get("defense", data.get("value", 1))),
                data.get("element_resist") or {},
                data.get("rarity", "common"),
            )
        return cls(
            data.get("name", "Предмет"),
            item_type,
            float(data.get("value", 0)),
            data.get("desc", ""),
            data.get("element"),
            data.get("rarity", "common"),
        )


class Weapon(Item):
    type = "weapon"

    def __init__(
        self,
        name: str,
        damage: float,
        element: str | None = None,
        rarity: str = "common",
        durability: float = 100.0,
        crit_bonus: float = 0.0,
    ) -> None:
        super().__init__(name, "weapon", 0, "Оружие ближнего боя.", element, rarity)
        self.base_damage = max(1.0, float(damage))
        self.durability = max(0.0, min(100.0, float(durability)))
        self.max_durability = 100.0
        self.crit_bonus = crit_bonus
        self.value = round(self.base_damage, 1)

    @property
    def damage(self) -> float:
        """Урон с учётом износа: при 0% остаётся половина силы."""
        return self.base_damage * (0.5 + 0.5 * self.durability / 100.0)

    @property
    def display(self) -> str:
        return f"{self.name} ({self.damage:.0f})"

    def wear(self, amount: float = 1.4) -> None:
        self.durability = max(0.0, self.durability - amount)

    def repair(self, amount: float = 100.0) -> int:
        before = self.durability
        self.durability = min(100.0, self.durability + amount)
        return int(round(self.durability - before))

    def to_dict(self) -> dict:
        data = super().to_dict()
        data.update(
            {
                "damage": self.base_damage,
                "durability": self.durability,
                "crit_bonus": self.crit_bonus,
            }
        )
        return data


class Armor(Item):
    type = "armor"

    def __init__(
        self,
        name: str,
        defense: float,
        element_resist: dict[str, float] | None = None,
        rarity: str = "common",
        durability: float = 100.0,
    ) -> None:
        super().__init__(name, "armor", 0, "Защищает от ударов.", None, rarity)
        self.defense = max(0.0, float(defense))
        self.element_resist = dict(element_resist or {})
        self.durability = max(0.0, min(100.0, float(durability)))
        self.max_durability = 100.0
        self.value = round(self.defense, 1)

    @property
    def display(self) -> str:
        return f"{self.name} ({self.defense:.0f})"

    def repair(self, amount: float = 100.0) -> int:
        before = self.durability
        self.durability = min(100.0, self.durability + amount)
        return int(round(self.durability - before))

    def to_dict(self) -> dict:
        data = super().to_dict()
        data.update(
            {
                "defense": self.defense,
                "durability": self.durability,
                "element_resist": self.element_resist,
            }
        )
        return data


def make_consumable(name: str) -> Item:
    data = CONSUMABLES[name]
    return Item(
        name,
        "consumable",
        data["value"],
        data["desc"],
        rarity="common",
    )


def make_weapon(
    name: str,
    level: int,
    rarity: str = "common",
    element: str | None = None,
    rng: Random | None = None,
) -> Weapon:
    rng = rng or Random()
    base = {
        "common": 7,
        "rare": 12,
        "epic": 19,
        "legendary": 28,
    }[rarity]
    damage = round((base + level * 2.2) * rng.uniform(0.9, 1.1), 1)
    crit = {"common": 0.02, "rare": 0.04, "epic": 0.07, "legendary": 0.1}[rarity]
    return Weapon(name, damage, element, rarity, 100.0, crit)


def make_armor(
    name: str,
    level: int,
    rarity: str = "common",
    element_resist: dict[str, float] | None = None,
) -> Armor:
    base = {
        "common": 2.5,
        "rare": 4.5,
        "epic": 7.0,
        "legendary": 10.0,
    }[rarity]
    return Armor(name, round(base + level * 0.9, 1), element_resist, rarity)


# ---------------------------------------------------------------------------
# Квесты
# ---------------------------------------------------------------------------


class Quest:
    def __init__(
        self,
        quest_id: str,
        name: str,
        description: str,
        kind: str,
        target: str,
        count: int,
        reward: dict,
        reputation: dict | None = None,
        location: str | None = None,
        hint: str = "",
        next_quest: str | None = None,
    ) -> None:
        self.id = quest_id
        self.name = name
        self.description = description
        self.kind = kind
        self.target = target
        self.count = max(1, int(count))
        self.progress = 0
        self.completed = False
        self.reward = dict(reward)
        self.reputation = dict(reputation or {})
        self.location = location
        self.hint = hint
        self.next_quest = next_quest

    @property
    def ratio(self) -> float:
        return min(1.0, self.progress / self.count)

    def advance(self) -> bool:
        if self.completed:
            return False
        self.progress = min(self.count, self.progress + 1)
        if self.progress >= self.count:
            self.completed = True
            return True
        return False

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "kind": self.kind,
            "target": self.target,
            "count": self.count,
            "progress": self.progress,
            "completed": self.completed,
            "reward": self.reward,
            "reputation": self.reputation,
            "location": self.location,
            "hint": self.hint,
            "next_quest": self.next_quest,
        }

    @classmethod
    def from_data(cls, quest_id: str) -> Quest:
        data = QUEST_DATA[quest_id]
        return cls(
            quest_id,
            data["name"],
            data["desc"],
            data["kind"],
            data["target"],
            data["count"],
            data["reward"],
            data.get("reputation"),
            data.get("location"),
            data.get("hint", ""),
            data.get("next"),
        )

    @classmethod
    def from_dict(cls, quest_id: str, data: dict) -> Quest:
        base = QUEST_DATA.get(quest_id, {})
        quest = cls(
            quest_id,
            data.get("name", base.get("name", quest_id)),
            data.get("description", base.get("desc", "")),
            data.get("kind", base.get("kind", "kill")),
            data.get("target", base.get("target", "")),
            data.get("count", base.get("count", 1)),
            data.get("reward", base.get("reward", {})),
            data.get("reputation", base.get("reputation", {})),
            data.get("location", base.get("location")),
            data.get("hint", base.get("hint", "")),
            data.get("next_quest", base.get("next")),
        )
        quest.progress = int(data.get("progress", 0))
        quest.completed = bool(data.get("completed", False))
        return quest


# ---------------------------------------------------------------------------
# Заклинания и умения
# ---------------------------------------------------------------------------


@dataclass
class Spell:
    key: str
    name: str
    desc: str
    cost: float
    kind: str
    base: float = 0.0
    element: str | None = None
    effect: str | None = None
    chance: float = 0.0
    heal: float = 0.0
    unlock_level: int = 1

    @classmethod
    def from_data(cls, key: str, unlock_level: int = 1) -> Spell:
        data = SPELL_DATA[key]
        return cls(
            key,
            data["name"],
            data["desc"],
            data["cost"],
            data["kind"],
            data.get("base", 0.0),
            data.get("element"),
            data.get("effect"),
            data.get("chance", 0.0),
            data.get("heal", 0.0),
            unlock_level,
        )

    @property
    def school(self) -> str:
        return SPELL_SCHOOL_BY_ELEMENT.get(self.element or "", "тайна")

    @property
    def school_name(self) -> str:
        return SPELL_SCHOOLS.get(self.school, {}).get("name", "Тайные знания")


@dataclass
class Skill:
    key: str
    name: str
    desc: str
    cooldown: int
    unlock_level: int = 1
    remaining: int = 0

    @classmethod
    def from_data(cls, key: str, unlock_level: int = 1) -> Skill:
        data = SKILL_DATA[key]
        return cls(
            key,
            data["name"],
            data["desc"],
            data["cooldown"],
            unlock_level,
        )

    @property
    def ready(self) -> bool:
        return self.remaining <= 0

    def to_dict(self) -> dict:
        return {"key": self.key, "remaining": self.remaining}


# ---------------------------------------------------------------------------
# Герой
# ---------------------------------------------------------------------------


class Player:
    def __init__(
        self,
        name: str,
        race: str,
        player_class: str,
        power: int = 5,
        agility: int = 5,
        wisdom: int = 5,
        school: str | None = None,
        archetype: str | None = None,
        bonus_spell: str | None = None,
        endurance: int = 5,
        origin: str = "",
    ) -> None:
        self.name = (name or "Безымянный").strip()[:16] or "Безымянный"
        self.race = race.lower()
        self.player_class = player_class.lower()
        self.origin = origin if origin in ORIGIN_DATA else ""
        self.origin_data = ORIGIN_DATA.get(self.origin, {})
        self.race_data = RACE_DATA.get(self.race, RACE_DATA["человек"])
        self.class_data = CLASS_DATA.get(self.player_class, CLASS_DATA["воин"])
        allowed_schools = CLASS_SCHOOLS.get(self.player_class, [])
        if school not in allowed_schools:
            school = allowed_schools[0] if allowed_schools else ""
        allowed_archetypes = CLASS_ARCHETYPES.get(self.player_class, [])
        if archetype not in allowed_archetypes:
            archetype = allowed_archetypes[0] if allowed_archetypes else ""
        self.school = school or ""
        self.archetype = archetype or ""
        self.learned_spells: set[str] = set()
        self.bonus_spell = (
            bonus_spell
            if bonus_spell in SPELL_DATA and self.spell_allowed(bonus_spell)
            else ""
        )
        self.school_data = ALL_SCHOOLS.get(self.school, {})
        self.archetype_data = ARCHETYPE_DATA.get(self.archetype, {})

        self.level = 1
        self.xp = 0
        self.xp_to_next = self._xp_needed(1)

        self.power = max(
            1,
            int(power)
            + self.race_data["power"]
            + self.class_data["power"]
            + self.archetype_data.get("power", 0),
        )
        self.agility = max(
            1,
            int(agility)
            + self.race_data["agility"]
            + self.class_data["agility"]
            + self.archetype_data.get("agility", 0),
        )
        self.wisdom = max(
            1,
            int(wisdom)
            + self.race_data["wisdom"]
            + self.class_data["wisdom"]
            + self.archetype_data.get("wisdom", 0),
        )
        self.endurance = max(
            1,
            int(endurance)
            + self.race_data.get("endurance", 0)
            + self.class_data.get("endurance", 0)
            + self.archetype_data.get("endurance", 0),
        )

        base_hp = 42 + self.power * 2 + self.endurance * 3
        self.max_hp = round(
            base_hp
            * self.class_data["hp"]
            * self.race_data["hp"]
            * self.archetype_data.get("hp", 1.0)
            * self.school_data.get("hp", 1.0)
        )
        self.max_hp = max(30, self.max_hp)
        self.hp = self.max_hp
        base_mana = 14 + self.wisdom * 4
        self.max_mana = round(
            base_mana
            * self.class_data["mana"]
            * self.race_data["mana"]
            * self.archetype_data.get("mana", 1.0)
        )
        self.max_mana = max(12, self.max_mana)
        self.mana = self.max_mana

        self.gold = 55
        self.inventory: dict[str, Item] = {}
        self.equipment: dict[str, Item | None] = {
            "weapon": None,
            "armor": None,
            "amulet": None,
            "ring": None,
        }
        self.effects: dict[str, Effect] = {}
        self.shield = 0.0
        self.defending = False
        self.fury_available = self.race == "орк" or bool(self.race_data.get("fury"))

        self.quests: dict[str, Quest] = {}
        self.factions = {
            name: {"relation": data["relation"], "desc": data["desc"]}
            for name, data in FACTIONS.items()
        }
        self.materials: dict[str, int] = {}
        self.story_progress = 0
        self.flags: dict[str, bool] = {}
        self.gold += int(self.origin_data.get("gold", 0))
        for item_name in self.origin_data.get("items", ()):
            self.pickup(make_consumable(item_name))
        origin_faction = self.origin_data.get("faction")
        if origin_faction in self.factions:
            self.factions[origin_faction]["relation"] = min(
                100,
                self.factions[origin_faction]["relation"]
                + int(self.origin_data.get("reputation", 0)),
            )

        self.stats = {
            "enemies_killed": 0,
            "quests_completed": 0,
            "gold_earned": 0,
            "damage_dealt": 0,
            "damage_taken": 0,
            "deaths": 0,
            "spells_cast": 0,
            "crits": 0,
        }

        self.weapon_name = self.class_data["weapon"]
        weapon_damage, weapon_crit = STARTER_WEAPONS.get(self.weapon_name, (8, 6))
        self.equipment["weapon"] = Weapon(
            self.weapon_name,
            weapon_damage,
            None,
            "common",
            100.0,
            weapon_crit / 100.0,
        )
        self.equipment["armor"] = Armor("Дорожный плащ", 2, {}, "common")

        self.spells: dict[str, Spell] = {}
        self.skills: dict[str, Skill] = {}
        self.refresh_abilities()

        self.terrain: str | None = None

    # --- прогресс -----------------------------------------------------

    @staticmethod
    def _xp_needed(level: int) -> int:
        return int(80 * (level**1.25))

    def spell_allowed(self, key: str) -> bool:
        if key in self.learned_spells:
            return True
        if not self.uses_magic:
            return True
        element = SPELL_DATA.get(key, {}).get("element")
        school = SPELL_SCHOOL_BY_ELEMENT.get(element or "", "тайна")
        return school in {self.school, "тайна"}

    def refresh_abilities(self) -> None:
        """Пересобирает книгу заклинаний и умений по уровню."""
        spell_ids = [
            key
            for key in self.class_data["spells"]
            if key in SPELL_DATA and self.spell_allowed(key)
        ]
        if "channel" not in spell_ids:
            spell_ids.append("channel")
        chosen = set()
        if self.bonus_spell in SPELL_DATA:
            chosen.add(self.bonus_spell)
        archetype_spell = self.archetype_data.get("spell")
        if archetype_spell in SPELL_DATA and self.spell_allowed(archetype_spell):
            chosen.add(archetype_spell)
        for key in chosen:
            if key not in spell_ids:
                spell_ids.append(key)
        for key in self.learned_spells:
            if key in SPELL_DATA and key not in spell_ids:
                spell_ids.append(key)

        self.spells = {}
        for index, key in enumerate(spell_ids):
            if key in chosen or key in self.learned_spells or index <= 1:
                unlock = 1
            elif index == 2:
                unlock = 3
            else:
                unlock = 5
            if self.level >= unlock:
                self.spells[key] = Spell.from_data(key, unlock)

        self.skills = {}
        for index, key in enumerate(self.class_data["skills"]):
            unlock = 1 if index == 0 else 4
            if self.level >= unlock:
                self.skills[key] = Skill.from_data(key, unlock)

    def learn_spell(self, key: str) -> bool:
        if key not in SPELL_DATA or key in self.spells:
            return False
        self.learned_spells.add(key)
        self.refresh_abilities()
        return key in self.spells

    def level_up(self) -> dict:
        """Повышает уровень и возвращает сводку изменений."""
        old_spells = set(self.spells)
        old_skills = set(self.skills)
        self.level += 1
        self.xp_to_next = self._xp_needed(self.level)
        self.power += 1
        self.agility += 1
        self.wisdom += 1
        self.endurance += 1
        hp_gain = 6 + self.level * 2 + self.endurance // 2
        mana_gain = 4 + self.level
        self.max_hp += hp_gain
        self.max_mana += mana_gain
        self.hp = min(self.max_hp, self.hp + hp_gain + int(self.max_hp * 0.25))
        self.mana = min(self.max_mana, self.mana + mana_gain + int(self.max_mana * 0.3))
        self.refresh_abilities()
        new_spells = [
            spell.name for key, spell in self.spells.items() if key not in old_spells
        ]
        new_skills = [
            skill.name for key, skill in self.skills.items() if key not in old_skills
        ]
        return {
            "level": self.level,
            "hp": hp_gain,
            "mana": mana_gain,
            "spells": new_spells,
            "skills": new_skills,
        }

    # --- производные характеристики ----------------------------------

    @property
    def uses_magic(self) -> bool:
        return self.player_class in MAGIC_CLASSES

    @property
    def weapon(self) -> Weapon | None:
        item = self.equipment.get("weapon")
        return item if isinstance(item, Weapon) else None

    @property
    def armor_item(self) -> Armor | None:
        item = self.equipment.get("armor")
        return item if isinstance(item, Armor) else None

    @property
    def armor(self) -> float:
        value = self.armor_item.defense if self.armor_item else 0.0
        value += self.endurance * 0.25
        value += self.school_data.get("armor", 0.0)
        if self.race == "гном":
            value += 3
        if self.has_effect("защита"):
            value *= 1.0 + STATUS_DATA["защита"]["power"]
        return value

    @property
    def crit_chance(self) -> float:
        chance = 0.05 + self.agility * 0.012 + self.race_data.get("crit", 0)
        chance += self.archetype_data.get("crit", 0.0)
        chance += self.school_data.get("crit", 0.0)
        if self.weapon:
            chance += self.weapon.crit_bonus
        if self.race == "хоббит":
            chance += 0.02
        return min(0.55, chance)

    @property
    def crit_multiplier(self) -> float:
        return CRIT_MULTIPLIER

    @property
    def dodge_chance(self) -> float:
        chance = self.agility * 0.008
        chance += self.school_data.get("dodge", 0.0)
        if self.has_effect("уклонение"):
            chance += STATUS_DATA["уклонение"]["power"]
        return min(0.45, chance)

    @property
    def damage_reduction(self) -> float:
        value = 0.10 if self.race == "дварф" else 0.0
        value += self.race_data.get("damage_taken", 0.0)
        if self.has_effect("защита"):
            value += STATUS_DATA["защита"]["power"]
        return min(0.6, value)

    def physical_power(self) -> float:
        weapon_damage = self.weapon.damage if self.weapon else 3.0
        base = weapon_damage + self.power * 1.5
        return base * (1.0 + self.school_data.get("physical", 0.0))

    def spell_multiplier(self) -> float:
        value = 1.0 + self.wisdom * 0.03 + self.level * 0.02
        value += self.race_data.get("spell_bonus", 0.15 if self.race == "эльф" else 0.0)
        if self.uses_magic:
            value += self.school_data.get("damage", 0.0)
        if self.has_effect("благословение"):
            value += STATUS_DATA["благословение"]["power"]
        return value

    def spell_damage(self, spell: Spell) -> float:
        base = spell.base + self.level * 2.5 + self.wisdom * 1.1
        if self.uses_magic and spell.school == self.school:
            base *= 1.05
        return base * self.spell_multiplier()

    def spell_heal(self, spell: Spell) -> float:
        base = (spell.base or 0) + self.level * 4 + self.wisdom * 1.6
        base *= 1 + self.wisdom * 0.01 + self.school_data.get("heal", 0.0)
        if self.uses_magic and spell.school == self.school:
            base *= 1.05
        return base

    def spell_shield(self, spell: Spell) -> float:
        amount = spell.base + self.level * 3 + self.wisdom
        amount *= 1 + self.school_data.get("shield", 0.0)
        if self.uses_magic and spell.school == self.school:
            amount *= 1.05
        return amount

    def skill_power(self, skill_key: str) -> float:
        data = SKILL_DATA[skill_key]
        if data.get("kind") in ("heal", "mana", "shield", "heal_over_time"):
            return self.max_hp * data.get("power", 0.0) + self.wisdom * 2
        multiplier = data.get("mult", 1.0)
        scaling = data.get("scaling", "power")
        if scaling == "wisdom":
            base = self.physical_power() * 0.55 + self.wisdom * 3.0
        elif scaling == "agility":
            base = self.physical_power() * 0.9 + self.agility * 1.4
        else:
            base = self.physical_power() + self.power
        return base * multiplier * (1 + self.level * 0.01)

    def attack_roll(self, rng: Random) -> tuple[float, bool, str | None]:
        base = self.physical_power()
        damage = base * rng.uniform(1 - DAMAGE_VARIANCE, 1 + DAMAGE_VARIANCE)
        if self.has_effect("ярость"):
            damage *= 1.0 + STATUS_DATA["ярость"]["power"]
        if self.has_effect("слабость"):
            damage *= 1.0 - STATUS_DATA["слабость"]["power"]
        crit = rng.random() < self.crit_chance
        if crit:
            damage *= self.crit_multiplier
            self.stats["crits"] += 1
        element = self.weapon.element if self.weapon else None
        if element:
            damage *= 1.0 + self.race_data.get("element_bonus", {}).get(element, 0.0)
        return damage, crit, element

    # --- ресурсы ------------------------------------------------------

    def take_damage(
        self,
        amount: float,
        element: str | None = None,
        ignore_armor: bool = False,
        ignore_shield: bool = False,
    ) -> dict:
        amount = max(0.0, float(amount))
        if element and self.armor_item:
            resist = self.armor_item.element_resist.get(element, 0) / 100.0
            amount *= max(0.0, 1.0 - resist)
        if not ignore_armor:
            armor = self.armor
            amount *= 1.0 - min(0.70, armor / (armor + 45))
        amount *= 1.0 - self.damage_reduction
        if self.has_effect("проклятие"):
            amount *= 1.0 + STATUS_DATA["проклятие"]["power"]
        absorbed = 0.0
        if not ignore_shield and self.shield > 0:
            absorbed = min(amount, self.shield)
            self.shield -= absorbed
            amount -= absorbed
        actual = min(self.hp, amount)
        self.hp = max(0.0, self.hp - amount)
        self.stats["damage_taken"] += actual
        return {
            "damage": actual,
            "absorbed": absorbed,
            "died": self.hp <= 0,
        }

    def apply_raw_damage(self, amount: float) -> float:
        actual = min(self.hp, max(0.0, amount))
        self.hp = max(0.0, self.hp - amount)
        return actual

    def take_health(self, amount: float) -> float:
        before = self.hp
        self.hp = min(self.max_hp, self.hp + max(0.0, amount))
        return self.hp - before

    def restore_mana(self, amount: float) -> float:
        before = self.mana
        self.mana = min(self.max_mana, self.mana + max(0.0, amount))
        return self.mana - before

    def add_shield(self, amount: float) -> float:
        self.shield = max(0.0, self.shield + amount)
        return self.shield

    def is_dead(self) -> bool:
        return self.hp <= 0

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def regen(self) -> None:
        self.take_health(self.max_hp * 0.03)
        self.restore_mana(self.max_mana * 0.05)

    # --- эффекты ------------------------------------------------------

    def add_effect(
        self, key: str, potency: float | None = None, turns: int | None = None
    ) -> Effect | None:
        data = STATUS_DATA.get(key)
        if not data:
            return None
        effect = self.effects.get(key)
        if effect:
            effect.turns = max(effect.turns, turns or data["duration"])
            if potency is not None:
                effect.potency = max(effect.potency, potency)
        else:
            effect = Effect(
                key,
                int(turns or data["duration"]),
                float(potency if potency is not None else data["power"]),
            )
            self.effects[key] = effect
        return effect

    def remove_effect(self, key: str) -> bool:
        return self.effects.pop(key, None) is not None

    def has_effect(self, key: str) -> bool:
        return key in self.effects

    def consume_control(self) -> str | None:
        for key in ("оглушение", "заморозка"):
            if key in self.effects:
                effect = self.effects.pop(key)
                return effect.name
        return None

    def clear_debuffs(self) -> list[str]:
        removed = []
        for key in ("яд", "горение", "кровотечение", "слабость", "проклятие"):
            if key in self.effects:
                self.effects.pop(key)
                removed.append(STATUS_DATA[key]["name"])
        return removed

    def tick_effects(self) -> list[dict]:
        events: list[dict] = []
        for key in list(self.effects):
            effect = self.effects[key]
            data = STATUS_DATA.get(key, {})
            kind = data.get("kind")
            if kind == "dot":
                damage = self.max_hp * effect.potency
                actual = self.apply_raw_damage(damage)
                self.stats["damage_taken"] += actual
                events.append(
                    {
                        "kind": "dot",
                        "text": f"{effect.name} наносит {actual:.0f} урона.",
                        "value": actual,
                        "target": "player",
                        "element": key,
                    }
                )
            elif kind == "regen":
                healed = self.take_health(self.max_hp * effect.potency)
                events.append(
                    {
                        "kind": "regen",
                        "text": f"Регенерация восстанавливает {healed:.0f} HP.",
                        "value": healed,
                        "target": "player",
                        "element": "природа",
                    }
                )
            effect.turns -= 1
            if effect.turns <= 0:
                events.append(
                    {
                        "kind": "expire",
                        "text": f"Эффект «{effect.name}» закончился.",
                        "target": "player",
                    }
                )
                del self.effects[key]
        return events

    def tick_cooldowns(self) -> None:
        for skill in self.skills.values():
            if skill.remaining > 0:
                skill.remaining -= 1

    # --- инвентарь ----------------------------------------------------

    def pickup(self, item: Item) -> str:
        key = item.name
        number = 2
        while key in self.inventory:
            key = f"{item.name} ({number})"
            number += 1
        self.inventory[key] = item
        return key

    def inventory_item(self, key: str) -> Item | None:
        return self.inventory.get(key)

    def drop(self, key: str) -> bool:
        return self.inventory.pop(key, None) is not None

    def equip(self, key: str) -> Item | None:
        item = self.inventory.get(key)
        if not item or item.type not in ("weapon", "armor", "amulet", "ring"):
            return None
        del self.inventory[key]
        old = self.equipment.get(item.type)
        self.equipment[item.type] = item
        if old:
            self.pickup(old)
        return old

    def use_consumable(self, key: str) -> dict | None:
        item = self.inventory.get(key)
        if not item or item.type != "consumable":
            return None
        name = item.name
        if name == "Зелье здоровья":
            healed = self.take_health(item.value)
            result = {
                "kind": "heal",
                "value": healed,
                "text": f"Восстановлено {healed:.0f} HP.",
            }
        elif name == "Зелье маны":
            restored = self.restore_mana(item.value)
            result = {
                "kind": "mana",
                "value": restored,
                "text": f"Восстановлено {restored:.0f} маны.",
            }
        elif name == "Эликсир":
            healed = self.take_health(70)
            restored = self.restore_mana(50)
            result = {
                "kind": "heal",
                "value": healed,
                "text": f"Эликсир: +{healed:.0f} HP, +{restored:.0f} маны.",
            }
        elif name == "Противоядие":
            removed = self.clear_debuffs()
            result = {
                "kind": "cure",
                "value": 0,
                "text": "Сняты эффекты: "
                + (", ".join(removed) if removed else "нечего снимать."),
            }
        elif name == "Бомба":
            result = {
                "kind": "bomb",
                "value": item.value,
                "element": "огонь",
                "text": f"Бомба взрывается: {item.value:.0f} урона огнём.",
            }
            del self.inventory[key]
            return result
        else:
            return None
        del self.inventory[key]
        return result

    # --- квесты -------------------------------------------------------

    def quest_requirements_met(self, quest_id: str) -> bool:
        data = QUEST_DATA.get(quest_id, {})
        requires = data.get("requires", ())
        if isinstance(requires, str):
            requires = (requires,)
        return all(
            required in self.quests and self.quests[required].completed
            for required in requires
        )

    def add_quest(self, quest_id: str, check_requirements: bool = True) -> Quest | None:
        if quest_id not in QUEST_DATA or quest_id in self.quests:
            return None
        if check_requirements and not self.quest_requirements_met(quest_id):
            return None
        quest = Quest.from_data(quest_id)
        self.quests[quest_id] = quest
        return quest

    def complete_quest(self, quest_id: str) -> Quest | None:
        quest = self.quests.get(quest_id)
        if (
            not quest
            or quest.completed
            and quest.progress >= quest.count
            and self.flags.get(f"reward:{quest_id}")
        ):
            return None
        if self.flags.get(f"reward:{quest_id}"):
            return None
        quest.completed = True
        quest.progress = quest.count
        self.flags[f"reward:{quest_id}"] = True
        self.stats["quests_completed"] += 1

        reward = quest.reward
        self.xp += int(reward.get("xp", 0))
        self.gold += int(reward.get("gold", 0))
        self.stats["gold_earned"] += int(reward.get("gold", 0))
        if reward.get("item"):
            item_name = reward["item"]
            if item_name in CONSUMABLES:
                self.pickup(make_consumable(item_name))
            elif item_name in {
                name for names in ARMOR_NAMES.values() for name in names
            }:
                self.pickup(make_armor(item_name, max(2, self.level), "rare"))
            elif (
                item_name in {name for names in WEAPON_NAMES.values() for name in names}
                or item_name in STARTER_WEAPONS
            ):
                self.pickup(make_weapon(item_name, max(2, self.level), "rare"))
            else:
                self.pickup(Item(item_name, "misc", 10, "Награда за задание."))
        for faction, points in quest.reputation.items():
            if faction in self.factions:
                self.factions[faction]["relation"] = min(
                    100, self.factions[faction]["relation"] + points
                )
        chapter = {
            "start": 1,
            "necromancers": 2,
            "artifact": 3,
            "dragon": 4,
            "citadel_heart": 5,
            "epilogue": 6,
        }.get(quest_id)
        if chapter:
            self.story_progress = max(self.story_progress, chapter)
        return quest

    def advance_quests(
        self, kind: str, target: str, location: str | None = None
    ) -> list[Quest]:
        completed: list[Quest] = []
        for quest in list(self.quests.values()):
            if quest.completed or quest.kind != kind:
                continue
            if quest.target != target:
                continue
            if quest.location and quest.location != location:
                continue
            if quest.advance():
                completed.append(quest)
        return completed

    def story(self) -> str:
        return STORY_PROGRESS[min(self.story_progress, len(STORY_PROGRESS) - 1)]

    # --- крафт --------------------------------------------------------

    def can_craft(self, recipe: dict[str, int]) -> bool:
        return all(
            self.materials.get(name, 0) >= amount for name, amount in recipe.items()
        )

    def craft(self, name: str) -> Item | None:
        from gamecore.constants import CRAFT_RECIPES

        recipe = CRAFT_RECIPES.get(name)
        if not recipe or not self.can_craft(recipe):
            return None
        for material, amount in recipe.items():
            self.materials[material] -= amount
            if self.materials[material] <= 0:
                del self.materials[material]
        if name in CONSUMABLES:
            item = make_consumable(name)
        elif name == "Стальной меч":
            item = make_weapon("Стальной меч", max(2, self.level), "rare")
        elif name == "Кольчуга":
            item = make_armor("Кольчуга", max(2, self.level), "rare")
        elif name == "Мифриловая броня":
            item = make_armor("Мифриловая броня", max(4, self.level), "epic")
        else:
            item = Item(name, "misc", 5, "Созданный предмет.")
        self.pickup(item)
        return item

    # --- сохранение ---------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "race": self.race,
            "class": self.player_class,
            "school": self.school,
            "archetype": self.archetype,
            "bonus_spell": self.bonus_spell,
            "learned_spells": sorted(self.learned_spells),
            "level": self.level,
            "xp": self.xp,
            "xp_to_next": self.xp_to_next,
            "power": self.power,
            "agility": self.agility,
            "wisdom": self.wisdom,
            "endurance": self.endurance,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "mana": self.mana,
            "max_mana": self.max_mana,
            "gold": self.gold,
            "shield": self.shield,
            "fury_available": self.fury_available,
            "equipment": {
                slot: (item.to_dict() if item else None)
                for slot, item in self.equipment.items()
            },
            "inventory": [item.to_dict() for item in self.inventory.values()],
            "materials": self.materials,
            "quests": {qid: quest.to_dict() for qid, quest in self.quests.items()},
            "factions": self.factions,
            "flags": self.flags,
            "story_progress": self.story_progress,
            "origin": self.origin,
            "stats": self.stats,
            "skills": [skill.to_dict() for skill in self.skills.values()],
        }

    @classmethod
    def from_dict(cls, data: dict) -> Player:
        player = cls(
            data.get("name", "Безымянный"),
            data.get("race", "человек"),
            data.get("class", "воин"),
            int(data.get("power_base", 0)) or 5,
            int(data.get("agility_base", 0)) or 5,
            int(data.get("wisdom_base", 0)) or 5,
            data.get("school") or None,
            data.get("archetype") or None,
            data.get("bonus_spell") or None,
            int(data.get("endurance_base", 0)) or 5,
            data.get("origin", ""),
        )
        for attribute in (
            "level",
            "xp",
            "xp_to_next",
            "power",
            "agility",
            "wisdom",
            "endurance",
            "hp",
            "max_hp",
            "mana",
            "max_mana",
            "gold",
            "shield",
            "fury_available",
            "materials",
            "flags",
            "story_progress",
            "stats",
        ):
            if attribute in data:
                setattr(player, attribute, data[attribute])
        player.equipment = {"weapon": None, "armor": None, "amulet": None, "ring": None}
        for slot, item_data in (data.get("equipment") or {}).items():
            if item_data:
                player.equipment[slot] = Item.from_dict(item_data)
        player.inventory = {}
        for item_data in data.get("inventory", []):
            item = Item.from_dict(item_data)
            player.pickup(item)
        player.learned_spells = set(data.get("learned_spells", []))
        player.refresh_abilities()
        for skill_data in data.get("skills", []):
            key = skill_data.get("key")
            if key in player.skills:
                player.skills[key].remaining = int(skill_data.get("remaining", 0))
        player.quests = {}
        for quest_id, quest_data in (data.get("quests") or {}).items():
            player.quests[quest_id] = Quest.from_dict(quest_id, quest_data)
        for name, info in (data.get("factions") or {}).items():
            if name in player.factions and isinstance(info, dict):
                player.factions[name]["relation"] = int(
                    info.get("relation", player.factions[name]["relation"])
                )
        return player


# ---------------------------------------------------------------------------
# Враги
# ---------------------------------------------------------------------------


@dataclass
class Intent:
    kind: str
    key: str
    name: str
    desc: str
    element: str | None = None
    power: float = 1.0
    ability: dict | None = None

    @property
    def charge(self) -> bool:
        return self.kind == "charge"

    def text(self) -> str:
        if self.kind == "attack":
            return f"Намерение: атака ({self.name})"
        if self.kind == "charge":
            return f"Намерение: готовит «{self.name}»"
        if self.kind == "release":
            return f"Намерение: обрушивает «{self.name}»"
        return f"Намерение: {self.name}"


class Enemy:
    """Противник, собранный из архетипа и шаблона."""

    def __init__(
        self,
        player: Player,
        name: str,
        terrain: str | None = None,
        rng: Random | None = None,
    ) -> None:
        rng = rng or Random()
        template = ENEMY_TYPES.get(name, ENEMY_TYPES["Разбойник"])
        archetype = ARCHETYPES[template["arch"]]
        self.name = name
        self.terrain = terrain
        self.template = template
        self.arch_key = template["arch"]
        self.arch_data = archetype
        self.element = template.get("element")
        self.tags = set(template.get("tags", []))
        self.boss = bool(template.get("boss", False))
        self.tier = int(template.get("tier", 1))
        self.lore = template.get("lore", "")

        if self.boss and name == "Дракон":
            self.level = max(6, player.level + 2)
        else:
            self.level = max(1, player.level + self.tier - 1 + rng.randint(-1, 1))
        self.danger = max(1, min(5, self.tier + rng.randint(0, 1)))

        base_hp = 38 + self.level * 15 + self.danger * 5
        self.max_hp = round(base_hp * archetype["hp"] * (1.7 if self.boss else 1.0))
        self.max_hp = max(24, self.max_hp)
        self.hp = float(self.max_hp)

        base_damage = 8 + self.level * 2.6 + self.danger * 1.6
        self.damage = round(
            base_damage * archetype["damage"] * (1.25 if self.boss else 1.0), 1
        )
        self.armor = round((2 + self.level * 1.5 + self.danger) * archetype["armor"], 1)
        self.crit_chance = 0.05 + self.danger * 0.01
        self.dodge_chance = min(0.2, 0.02 * self.danger)
        self.resistances = dict(archetype.get("resist", {}))

        self.effects: dict[str, Effect] = {}
        self.abilities: list[str] = [
            key for key in archetype["abilities"] if key in ENEMY_ABILITIES
        ]
        if self.boss and "summon" not in self.abilities:
            self.abilities.append("summon")
        self.cooldowns: dict[str, int] = {key: 0 for key in self.abilities}
        self.charging: str | None = None
        self.intent: Intent | None = None
        self.stats: dict = {}
        self.xp = int(
            (18 + self.level * 7 + self.danger * 5 + self.tier * 6)
            * archetype["xp"]
            * (2.0 if self.boss else 1.0)
        )
        self.gold = int(
            (6 + self.level * 3 + self.danger * 3 + self.tier * 4)
            * (3.0 if self.boss else 1.0)
        )

    @property
    def hp_ratio(self) -> float:
        return max(0.0, min(1.0, self.hp / self.max_hp))

    @property
    def alive(self) -> bool:
        return self.hp > 0

    # --- бой ----------------------------------------------------------

    def choose_intent(self, rng: Random, player: Player | None = None) -> Intent:
        if self.charging:
            key = self.charging
            data = ENEMY_ABILITIES[key]
            self.intent = Intent(
                "release",
                key,
                data["name"],
                "Обрушивает накопленную силу.",
                data.get("element"),
                data.get("power", 1.0),
                data,
            )
            return self.intent

        if (
            self.hp_ratio < 0.35
            and "summon" in self.abilities
            and self.cooldowns.get("summon", 0) <= 0
        ):
            data = ENEMY_ABILITIES["summon"]
            self.intent = Intent(
                "heal", "summon", data["name"], data["desc"], None, data["power"], data
            )
            return self.intent

        usable = [
            key
            for key in self.abilities
            if self.cooldowns.get(key, 0) <= 0
            and not (key == "roar" and self.has_effect("ярость"))
            and not (key == "curse" and player and player.has_effect("проклятие"))
            and not (key == "poison_cloud" and player and player.has_effect("яд"))
        ]
        ability_chance = 0.62 if self.boss else 0.45
        if usable and rng.random() < ability_chance:
            key = rng.choice(usable)
            data = ENEMY_ABILITIES[key]
            kind = "charge" if data.get("charge") else "ability"
            self.intent = Intent(
                kind,
                key,
                data["name"],
                data["desc"],
                data.get("element"),
                data.get("power", 1.0),
                data,
            )
        else:
            self.intent = Intent(
                "attack",
                "attack",
                "обычная атака",
                "Простой удар.",
                self.element,
                1.0,
                None,
            )
        return self.intent

    def begin_ability(self, key: str) -> dict:
        data = ENEMY_ABILITIES[key]
        self.cooldowns[key] = int(data.get("cooldown", 0))
        if data.get("charge"):
            self.charging = key
        return data

    def clear_charge(self) -> None:
        self.charging = None

    def tick_cooldowns(self) -> None:
        for key in self.cooldowns:
            if self.cooldowns[key] > 0:
                self.cooldowns[key] -= 1

    def attack_roll(self, rng: Random) -> tuple[float, bool]:
        damage = self.damage * rng.uniform(0.85, 1.15)
        if self.has_effect("ярость"):
            damage *= 1.0 + STATUS_DATA["ярость"]["power"]
        if self.has_effect("слабость"):
            damage *= 1.0 - STATUS_DATA["слабость"]["power"]
        crit = rng.random() < self.crit_chance
        if crit:
            damage *= 1.5
        return damage, crit

    def take_damage(self, amount: float) -> float:
        amount = max(0.0, float(amount))
        actual = min(self.hp, amount)
        self.hp = max(0.0, self.hp - amount)
        return actual

    def take_health(self, amount: float) -> float:
        before = self.hp
        self.hp = min(self.max_hp, self.hp + max(0.0, amount))
        return self.hp - before

    def add_effect(
        self, key: str, potency: float | None = None, turns: int | None = None
    ) -> Effect | None:
        data = STATUS_DATA.get(key)
        if not data:
            return None
        effect = self.effects.get(key)
        if effect:
            effect.turns = max(effect.turns, turns or data["duration"])
            if potency is not None:
                effect.potency = max(effect.potency, potency)
        else:
            effect = Effect(
                key,
                int(turns or data["duration"]),
                float(potency if potency is not None else data["power"]),
            )
            self.effects[key] = effect
        return effect

    def has_effect(self, key: str) -> bool:
        return key in self.effects

    def consume_control(self) -> str | None:
        for key in ("оглушение", "заморозка"):
            if key in self.effects:
                effect = self.effects.pop(key)
                return effect.name
        return None

    def tick_effects(self) -> list[dict]:
        events: list[dict] = []
        for key in list(self.effects):
            effect = self.effects[key]
            data = STATUS_DATA.get(key, {})
            if data.get("kind") == "dot":
                damage = self.max_hp * effect.potency
                actual = self.take_damage(damage)
                events.append(
                    {
                        "kind": "dot",
                        "text": f"{effect.name} наносит {actual:.0f} урона {self.name}.",
                        "value": actual,
                        "target": "enemy",
                        "element": key,
                    }
                )
            elif data.get("kind") == "regen":
                healed = self.take_health(self.max_hp * effect.potency)
                events.append(
                    {
                        "kind": "regen",
                        "text": f"{self.name} восстанавливает {healed:.0f} HP.",
                        "value": healed,
                        "target": "enemy",
                        "element": "природа",
                    }
                )
            effect.turns -= 1
            if effect.turns <= 0:
                events.append(
                    {
                        "kind": "expire",
                        "text": f"Эффект «{effect.name}» на {self.name} закончился.",
                        "target": "enemy",
                    }
                )
                del self.effects[key]
        return events

    # --- сохранение (в бою не сохраняемся, но пригодится) -------------

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "level": self.level,
        }
