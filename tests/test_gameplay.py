"""Регрессионные тесты правил, сохранений, ASCII-арта и отрисовки."""

from __future__ import annotations

import curses
import tempfile
import unittest
from random import Random

from gamecore.art import (
    ARCHETYPE_ART,
    ART,
    CLASS_ART,
    RACE_ART,
    SCHOOL_ART,
    TITLE,
    art_width,
)
from gamecore.classes import Enemy, Intent, Player, make_consumable
from gamecore.constants import (
    ALL_SCHOOLS,
    ARCHETYPE_DATA,
    CLASSES,
    ELEMENT_CHART,
    ENEMY_TYPES,
    LORE_ENTRIES,
    ORIGIN_DATA,
    RACE_DATA,
    WEATHER,
    WEATHER_BY_TERRAIN,
    WEATHER_DATA,
    element_multiplier,
)
from gamecore.gameplay import GameSession
from gamecore.save_system import load_game, save_game
from gamecore.ui.curses_ui import RACE_OMENS, SCHOOL_OMENS, GameApp, fit_text, wrap_text
from gamecore.world import LOCATIONS, WorldState


def session(role: str = "маг", race: str = "человек", seed: int = 12) -> GameSession:
    player = Player("Тестер", race, role, 7, 7, 7)
    return GameSession(player, WorldState(), Random(seed))


class RulesTests(unittest.TestCase):
    """Проверяют инварианты ходов без зависимости от случайного баланса."""

    def test_weather_changes_battle_conditions(self) -> None:
        game = session()
        game.world.weather = "снег"
        game.start_battle(Enemy(game.player, "Волк", "лес", Random(4)))
        events = game.drain_events()
        self.assertTrue(any(event.kind == "weather" for event in events))
        self.assertAlmostEqual(game.weather_effect("fire"), -0.16)
        self.assertAlmostEqual(game.weather_effect("enemy_dodge"), 0.04)
        self.assertEqual(
            WorldState.from_dict({"weather": "непогода"}).weather, "ясно"
        )

    def test_shop_keeps_duplicates_and_charges_once(self) -> None:
        game = session()
        game.player.gold = 100
        self.assertTrue(game.buy(0))
        self.assertTrue(game.buy(0))
        self.assertEqual(len(game.player.inventory), 2)
        self.assertEqual(game.player.gold, 50)
        self.assertTrue(game.sell(next(iter(game.player.inventory))))
        self.assertEqual(len(game.player.inventory), 1)

    def test_shop_rejects_unaffordable_and_combat_purchases(self) -> None:
        game = session()
        game.player.gold = 0
        self.assertFalse(game.buy(0))
        game.start_battle()
        game.player.gold = 100
        self.assertFalse(game.buy(0))
        self.assertEqual(game.player.gold, 100)

    def test_dead_enemy_never_retaliates(self) -> None:
        game = session()
        game.start_battle()
        game.enemy.hp = 1
        game.enemy.dodge_chance = 0
        before = game.player.hp
        game.attack()
        self.assertIsNone(game.enemy)
        self.assertEqual(game.player.hp, before)
        self.assertEqual(game.player.stats["enemies_killed"], 1)
        self.assertFalse(game.attack())
        self.assertEqual(game.player.stats["enemies_killed"], 1)

    def test_invalid_spell_does_not_consume_turn(self) -> None:
        game = session()
        game.start_battle()
        game.player.mana = 0
        self.assertFalse(game.cast("spark"))
        self.assertEqual(game.turn, 0)

    def test_teleport_ends_battle_and_spends_mana(self) -> None:
        game = session("маг")
        game.player.level = 5
        game.player.refresh_abilities()
        game.player.mana = game.player.max_mana
        game.start_battle()
        mana = game.player.mana
        cost = game.player.spells["teleport"].cost
        self.assertTrue(game.cast("teleport"))
        self.assertIsNone(game.enemy)
        self.assertEqual(game.player.mana, mana - cost)

    def test_item_consumes_one_combat_turn(self) -> None:
        game = session()
        game.player.pickup(make_consumable("Зелье здоровья"))
        game.start_battle()
        game.enemy.damage = 1
        self.assertTrue(game.use_item("Зелье здоровья"))
        self.assertNotIn("Зелье здоровья", game.player.inventory)
        self.assertEqual(game.turn, 1)

    def test_quest_reward_only_once(self) -> None:
        game = session()
        game.talk("captain")
        self.assertIn("start", game.player.quests)
        self.assertFalse(game.player.quests["start"].completed)
        game.talk("sergeant")
        self.assertTrue(game.player.quests["start"].completed)
        gold = game.player.gold
        game.talk("captain")
        self.assertEqual(game.player.gold, gold)
        self.assertIsNone(game.player.complete_quest("start"))
        self.assertEqual(game.player.gold, gold)

    def test_quests_need_giver_and_prerequisites(self) -> None:
        game = session()
        self.assertEqual(game.player.quests, {})
        self.assertIsNone(game.player.add_quest("necromancers"))
        self.assertIsNotNone(game.player.add_quest("start"))
        game._advance_quest("talk", "sergeant", "lugenburg")
        self.assertTrue(game.player.quests["start"].completed)
        self.assertIsNotNone(game.player.add_quest("necromancers"))
        game.player.complete_quest("necromancers")
        self.assertNotIn("artifact", game.player.quests)

    def test_collegium_study_and_learned_spells(self) -> None:
        game = session("маг")
        game.world.location_id = "collegium"
        game.player.gold = 1000
        game.player.mana = game.player.max_mana
        offers = {offer["key"] for offer in game.study_offers()}
        self.assertIn("frost_lance", offers)
        gold = game.player.gold
        mana = game.player.mana
        self.assertTrue(game.study_spell("frost_lance"))
        self.assertIn("frost_lance", game.player.spells)
        self.assertIn("frost_lance", game.player.learned_spells)
        self.assertLess(game.player.gold, gold)
        self.assertLess(game.player.mana, mana)
        with tempfile.TemporaryDirectory() as directory:
            path = save_game(game.player, game.world, directory)
            restored, _ = load_game(path)
        self.assertIn("frost_lance", restored.learned_spells)
        self.assertIn("frost_lance", restored.spells)

    def test_defeat_returns_to_city(self) -> None:
        game = session()
        game.world.location_id = "forest"
        game.start_battle()
        game.enemy.damage = 100000
        game.enemy.intent = Intent("attack", "attack", "атака", "", None, 1.0, None)
        game.player.agility = -100
        game.defend()
        self.assertIsNone(game.enemy)
        self.assertEqual(game.world.location_id, "lugenburg")
        self.assertEqual(game.player.hp, game.player.max_hp)
        self.assertEqual(game.player.stats["deaths"], 1)

    def test_exact_weapon_and_inventory_roundtrip(self) -> None:
        game = session()
        weapon = game.player.weapon
        weapon.base_damage = 12.345
        weapon.durability = 37
        game.player.pickup(make_consumable("Зелье маны"))
        game.talk("captain")
        game.talk("sergeant")
        game.world.location_id = "forest"
        with tempfile.TemporaryDirectory() as directory:
            path = save_game(game.player, game.world, directory)
            restored, world = load_game(path)
        self.assertEqual(restored.weapon.name, weapon.name)
        self.assertAlmostEqual(restored.weapon.base_damage, 12.345)
        self.assertEqual(restored.weapon.durability, 37)
        self.assertEqual(restored.endurance, game.player.endurance)
        self.assertIn("Зелье маны", restored.inventory)
        self.assertTrue(restored.quests["start"].completed)
        self.assertEqual(world.location_id, "forest")

    def test_all_quest_objectives_are_reachable(self) -> None:
        game = session()
        quest_ids = (
            "start",
            "necromancers",
            "artifact",
            "dragon",
            "nature",
            "thieves",
            "necromancy",
            "hermit",
            "ash_cult",
            "last_light",
        )
        for quest_id in quest_ids:
            game.player.add_quest(quest_id, check_requirements=False)
        game._advance_quest("talk", "sergeant", "lugenburg")
        game.world.location_id = "cemetery"
        for _ in range(5):
            game._advance_quest("kill", "undead", "cemetery")
        game.world.location_id = "ruins"
        for _ in range(2):
            game._advance_quest("explore", "ruins", "ruins")
        game.world.location_id = "forest"
        for _ in range(3):
            game._advance_quest("kill", "pest", "forest")
        game.world.location_id = "lugenburg"
        game._advance_quest("explore", "lugenburg", "lugenburg")
        game.world.location_id = "dungeon"
        for _ in range(5):
            game._advance_quest("kill", "dungeon", "dungeon")
        game._advance_quest("kill", "dragon", "dungeon")
        game._advance_quest("talk", "chronicler", "lugenburg")
        for quest_id in quest_ids:
            self.assertTrue(game.player.quests[quest_id].completed, quest_id)

    def test_element_ring_is_symmetric(self) -> None:
        self.assertEqual(element_multiplier("огонь", "лёд"), 1.5)
        self.assertEqual(element_multiplier("лёд", "огонь"), 0.67)
        self.assertEqual(element_multiplier("огонь", "огонь"), 1.0)
        for attack, row in ELEMENT_CHART.items():
            self.assertEqual(len(row), 10)
            self.assertEqual(row[attack], 1.0)

    def test_status_effects_tick(self) -> None:
        enemy = Enemy(
            Player("Тест", "человек", "воин", 7, 7, 7), "Скелет", "кладбище", Random(1)
        )
        before = enemy.hp
        enemy.add_effect("яд")
        events = enemy.tick_effects()
        self.assertLess(enemy.hp, before)
        self.assertTrue(any(event["kind"] == "dot" for event in events))

    def test_analyze_does_not_spend_turn(self) -> None:
        game = session()
        game.start_battle()
        self.assertTrue(game.analyze())
        self.assertEqual(game.turn, 0)
        self.assertTrue(game.analyzed)

    def test_skill_cooldown(self) -> None:
        game = session("воин")
        game.start_battle()
        self.assertTrue(game.skill("crush"))
        skill = game.player.skills["crush"]
        self.assertGreater(skill.remaining, 0)
        for _ in range(skill.cooldown):
            game.player.tick_cooldowns()
        self.assertTrue(skill.ready)

    def test_charged_enemy_ability(self) -> None:
        player = Player("Тест", "человек", "воин", 7, 7, 7)
        enemy = Enemy(player, "Дракон", "подземелье", Random(1))
        enemy.abilities = ["fire_breath"]
        enemy.cooldowns = {"fire_breath": 0}
        enemy.begin_ability("fire_breath")
        self.assertEqual(enemy.charging, "fire_breath")
        intent = enemy.choose_intent(Random(1), player)
        self.assertEqual(intent.kind, "release")

    def test_hobbit_discount(self) -> None:
        game = session("маг", "хоббит")
        offer = game.offers[0]
        self.assertLess(game.price_for(offer), offer.price)

    def test_combo_builds_on_attacks_and_resets_on_defence(self) -> None:
        game = session("воин")
        game.start_battle()
        game.enemy.hp = game.enemy.max_hp = 10000
        game.enemy.dodge_chance = 0
        self.assertEqual(game.combo, 0)
        game.attack()
        game.attack()
        self.assertGreaterEqual(game.combo, 2)
        game.defend()
        self.assertEqual(game.combo, 0)


class ContentTests(unittest.TestCase):
    def test_all_classes_have_abilities_and_weapon(self) -> None:
        for role in CLASSES:
            player = Player("Тест", "человек", role, 7, 7, 7)
            self.assertGreater(player.max_hp, 0)
            self.assertGreater(player.max_mana, 0)
            self.assertIsNotNone(player.weapon)
            self.assertTrue(player.spells)
            self.assertTrue(player.skills)

    def test_all_enemies_are_constructed(self) -> None:
        player = Player("Тест", "человек", "воин", 7, 7, 7)
        for name in ENEMY_TYPES:
            enemy = Enemy(player, name, "полигон", Random(3))
            self.assertGreater(enemy.max_hp, 0)
            self.assertGreater(enemy.damage, 0)
            self.assertTrue(enemy.intent is None or enemy.intent.kind)

    def test_origins_apply_bonuses_and_round_trip(self) -> None:
        for key, data in ORIGIN_DATA.items():
            player = Player("Тест", "человек", "воин", 7, 7, 7, origin=key)
            self.assertEqual(player.origin, key)
            self.assertEqual(player.gold, 55 + int(data.get("gold", 0)))
            for item_name in data.get("items", ()):
                self.assertTrue(
                    any(item.name == item_name for item in player.inventory.values()),
                    key,
                )
            restored = Player.from_dict(player.to_dict())
            self.assertEqual(restored.origin, key)
            self.assertEqual(restored.gold, player.gold)

    def test_lore_entries_are_complete(self) -> None:
        ids = [entry["id"] for entry in LORE_ENTRIES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(LORE_ENTRIES), 8)
        for entry in LORE_ENTRIES:
            self.assertTrue(entry["title"])
            self.assertTrue(entry["short"])
            self.assertTrue(entry["text"])


class ArtTests(unittest.TestCase):
    def test_arts_are_single_width_and_fit(self) -> None:
        for key, lines in ART.items():
            self.assertTrue(lines, key)
            self.assertLessEqual(art_width(lines), 92, key)
            for line in lines:
                self.assertNotIn("\t", line)
        self.assertLessEqual(art_width(TITLE), 92)

    def test_required_arts_exist(self) -> None:
        for role in CLASSES:
            self.assertIn(f"class:{role}", ART)
        for location in LOCATIONS.values():
            self.assertIn(f"location:{location.art}", ART)

    def test_creation_arts_cover_every_choice(self) -> None:
        for race in RACE_DATA:
            self.assertIn(f"race:{race}", ART)
        for school in ALL_SCHOOLS:
            self.assertIn(f"school:{school}", ART)
        for archetype in ARCHETYPE_DATA:
            self.assertIn(f"archetype:{archetype}", ART)

    def test_creation_arts_are_detailed_and_fit(self) -> None:
        for role, lines in CLASS_ART.items():
            self.assertGreaterEqual(len(lines), 16, role)
            self.assertLessEqual(art_width(lines), 34, role)
        for race, lines in RACE_ART.items():
            self.assertGreaterEqual(len(lines), 6, race)
            self.assertLessEqual(art_width(lines), 16, race)
        for school, lines in SCHOOL_ART.items():
            self.assertGreaterEqual(len(lines), 6, school)
            self.assertLessEqual(art_width(lines), 16, school)
        for archetype, lines in ARCHETYPE_ART.items():
            self.assertGreaterEqual(len(lines), 3, archetype)
            self.assertLessEqual(art_width(lines), 12, archetype)

    def test_intro_art_and_lore_are_complete(self) -> None:
        for key in ("castle", "ruins", "seal", "skull", "throne", "road", "map"):
            self.assertTrue(ART.get(key), key)
        self.assertEqual(set(RACE_OMENS), set(RACE_DATA))
        self.assertEqual(set(SCHOOL_OMENS), set(ALL_SCHOOLS))


class FakeScreen:
    def __init__(self, height: int = 30, width: int = 100) -> None:
        self.h = height
        self.w = width
        self.buffer: dict[tuple[int, int], str] = {}

    def getmaxyx(self) -> tuple[int, int]:
        return self.h, self.w

    def erase(self) -> None:
        self.buffer.clear()

    def addstr(self, y: int, x: int, text: str, attr: int = 0) -> None:
        self.buffer[(y, x)] = text

    def refresh(self) -> None:
        pass

    def timeout(self, milliseconds: int) -> None:
        pass

    def keypad(self, flag: bool) -> None:
        pass

    def bkgd(self, *args) -> None:
        pass

    def getch(self) -> int:
        return -1

    def get_wch(self) -> int:
        return -1


class UiSmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._original_pair = curses.color_pair
        curses.color_pair = lambda pair: 0

    def tearDown(self) -> None:
        curses.color_pair = self._original_pair

    def make_app(self, height: int = 30, width: int = 100) -> GameApp:
        app = GameApp(FakeScreen(height, width))
        app.pair_ids = {"default": 0, "panel": 0}
        return app

    def attach_game(self, app: GameApp) -> GameSession:
        player = Player("Герой", "человек", "воин", 7, 7, 7)
        world = WorldState()
        game = GameSession(player, world, Random(2))
        app.player = player
        app.world = world
        app.session = game
        return game

    def test_main_menu_draws(self) -> None:
        app = self.make_app()
        app.draw_main_menu([("new", "Новая игра"), ("quit", "Выход")], 0, 3, [])
        self.assertTrue(app.scr.buffer)

    def test_world_and_battle_layout(self) -> None:
        for size in ((24, 80), (30, 100), (40, 140)):
            app = self.make_app(*size)
            game = self.attach_game(app)
            app.draw_game()
            self.assertIn("player", app.layout)
            game.start_battle(Enemy(app.player, "Скелет", "кладбище", Random(4)))
            app.draw_game()
            self.assertIn("enemy", app.layout)
            self.assertIn("player", app.layout)
            app.draw_creation(
                "Герой",
                5,
                0,
                "эльф",
                "маг",
                {"power": 7, "agility": 7, "wisdom": 7},
                0,
            )

    def test_all_weather_types_draw(self) -> None:
        app = self.make_app(30, 100)
        self.attach_game(app)
        for weather in WEATHER:
            app.world.weather = weather
            app.draw_game()
            self.assertTrue(app.scr.buffer, weather)

    def test_commands_and_text_helpers(self) -> None:
        app = self.make_app()
        game = self.attach_game(app)
        world_actions = [command["action"] for command in app.world_commands()]
        self.assertIn("travel", world_actions)
        self.assertIn("explore", world_actions)
        game.start_battle(
            Enemy(app.player, "Сокол" if False else "Скелет", "кладбище", Random(1))
        )
        self.assertEqual(len(app.battle_commands()), 7)
        self.assertEqual(fit_text("abcdef", 4), "abc…")
        self.assertEqual(GameApp.text_bar(0.5, 4), "██░░")
        self.assertTrue(wrap_text("раз два три", 7))


class ContentTests(unittest.TestCase):
    """Контент: расы, классы, заклинания, умения и арты согласованы."""

    def test_classes_reference_existing_content(self) -> None:
        from gamecore.constants import (
            CLASS_DATA,
            SKILL_DATA,
            SPELL_DATA,
            STARTER_WEAPONS,
        )

        for class_id, data in CLASS_DATA.items():
            self.assertIn(f"class:{class_id}", ART)
            self.assertIn(data["weapon"], STARTER_WEAPONS)
            for spell in data["spells"]:
                self.assertIn(spell, SPELL_DATA, f"{class_id}: {spell}")
            for skill in data["skills"]:
                self.assertIn(skill, SKILL_DATA, f"{class_id}: {skill}")

    def test_content_is_expanded(self) -> None:
        from gamecore.constants import (
            ARCHETYPE_DATA,
            CLASS_DATA,
            RACE_DATA,
            SKILL_DATA,
            SPELL_DATA,
            STAT_CAP,
        )

        self.assertEqual(STAT_CAP, 9)
        self.assertGreaterEqual(len(RACE_DATA), 16)
        self.assertGreaterEqual(len(CLASS_DATA), 14)
        self.assertGreaterEqual(len(SPELL_DATA), 37)
        self.assertGreaterEqual(len(SKILL_DATA), 28)
        self.assertGreaterEqual(len(ARCHETYPE_DATA), 40)

    def test_weather_covers_every_terrain(self) -> None:
        self.assertEqual(set(WEATHER), set(WEATHER_DATA))
        for location in LOCATIONS.values():
            self.assertIn(location.terrain, WEATHER_BY_TERRAIN)
            pool = WEATHER_BY_TERRAIN[location.terrain]
            self.assertTrue(pool)
            self.assertTrue(set(pool).issubset(WEATHER))
            weather = WorldState(location_id=location.id)
            self.assertIn(weather.roll_weather(), weather.weather_pool())
            self.assertIn("effect", WEATHER_DATA[weather.weather_pool()[0]])

    def test_new_races_produce_playable_players(self) -> None:
        for race in (
            "полуэльф",
            "полуорк",
            "гоблин",
            "тифлинг",
            "кобольд",
            "минотавр",
            "сатир",
            "драконорождённый",
            "нежить",
        ):
            player = Player("Тест", race, "воин", 3, 3, 3)
            self.assertGreater(player.max_hp, 0)
            self.assertGreaterEqual(player.crit_chance, 0)
            self.assertGreaterEqual(player.endurance, 1)

    def test_new_classes_have_abilities(self) -> None:
        for role in ("варвар", "бард", "монах", "шаман", "алхимик", "ведьмак"):
            player = Player("Тест", "человек", role, 5, 5, 5)
            self.assertTrue(player.skills)
            self.assertTrue(player.spells)

    def test_class_schools_and_archetypes(self) -> None:
        from gamecore.constants import (
            ALL_SCHOOLS,
            ARCHETYPE_DATA,
            CLASS_ARCHETYPES,
            CLASS_DATA,
            CLASS_SCHOOLS,
            MAGIC_CLASSES,
            MARTIAL_SCHOOLS,
            SPELL_DATA,
            SPELL_SCHOOLS,
        )

        self.assertGreaterEqual(len(SPELL_SCHOOLS), 7)
        self.assertEqual(set(CLASS_SCHOOLS), set(CLASS_DATA))
        self.assertEqual(set(CLASS_ARCHETYPES), set(CLASS_DATA))
        self.assertFalse(set(MARTIAL_SCHOOLS) & set(SPELL_SCHOOLS))
        for role in CLASS_DATA:
            self.assertGreaterEqual(len(CLASS_SCHOOLS[role]), 2, role)
            self.assertGreaterEqual(len(CLASS_ARCHETYPES[role]), 2, role)
            for school in CLASS_SCHOOLS[role]:
                self.assertIn(school, ALL_SCHOOLS, (role, school))
                for spell in ALL_SCHOOLS[school]["spells"]:
                    self.assertIn(spell, SPELL_DATA, (school, spell))
            for archetype in CLASS_ARCHETYPES[role]:
                self.assertIn(archetype, ARCHETYPE_DATA, (role, archetype))
                self.assertIn(ARCHETYPE_DATA[archetype]["spell"], SPELL_DATA, archetype)
            if role in MAGIC_CLASSES:
                self.assertTrue(set(CLASS_SCHOOLS[role]) <= set(SPELL_SCHOOLS), role)
            else:
                self.assertTrue(set(CLASS_SCHOOLS[role]) <= set(MARTIAL_SCHOOLS), role)

    def test_player_uses_class_schools_and_archetypes(self) -> None:
        mage = Player(
            "Тест",
            "человек",
            "маг",
            5,
            5,
            5,
            school="лёд",
            archetype="маг_хранитель",
            bonus_spell="blizzard",
        )
        self.assertEqual(mage.school, "лёд")
        self.assertEqual(mage.archetype, "маг_хранитель")
        self.assertTrue(mage.uses_magic)
        self.assertIn("blizzard", mage.spells)
        self.assertIn("teleport", mage.spells)

        warrior = Player(
            "Тест",
            "человек",
            "воин",
            5,
            5,
            5,
            school="огонь",
            archetype="мудрость",
        )
        self.assertEqual(warrior.school, "сталь")
        self.assertEqual(warrior.archetype, "воин_щит")
        self.assertFalse(warrior.uses_magic)
        self.assertIn("stance", warrior.spells)

    def test_magic_school_restricts_spells(self) -> None:
        fire = Player("Огонь", "человек", "маг", 5, 5, 5, school="огонь")
        ice = Player("Лёд", "человек", "маг", 5, 5, 5, school="лёд")
        self.assertNotIn("ice", fire.spells)
        self.assertNotIn("lightning", fire.spells)
        self.assertIn("ice", ice.spells)
        self.assertNotIn("spark", ice.spells)
        self.assertTrue(fire.learn_spell("ice"))
        self.assertIn("ice", fire.spells)

    def test_endurance_increases_survivability(self) -> None:
        low = Player("Низкий", "человек", "воин", 3, 3, 3, endurance=1)
        high = Player("Высокий", "человек", "воин", 3, 3, 3, endurance=10)
        self.assertGreater(high.max_hp, low.max_hp)
        self.assertGreater(high.armor, low.armor)
        self.assertGreater(high.endurance, low.endurance)

    def test_art_fits_panels(self) -> None:
        from gamecore.art import ENEMY_ART, LOCATION_ART, art_width

        for art in LOCATION_ART.values():
            self.assertLessEqual(art_width(art), 52)
        for art in ENEMY_ART.values():
            self.assertLessEqual(art_width(art), 40)
        self.assertIn("merchant", ART)

    def test_guild_and_story_content(self) -> None:
        from gamecore.constants import FACTIONS, QUEST_DATA
        from gamecore.world import LOCATIONS, NPCS

        for npc_id in (
            "alchemist",
            "blacksmith",
            "guildmaster",
            "sergeant",
            "chronicler",
            "rector",
        ):
            self.assertIn(npc_id, NPCS)
        for quest_id in (
            "herbs",
            "forge",
            "guild_trial",
            "order_patrol",
            "abyss",
            "citadel_heart",
            "epilogue",
            "hermit",
            "ash_cult",
            "last_light",
        ):
            self.assertIn(quest_id, QUEST_DATA)
        self.assertGreaterEqual(len(FACTIONS), 7)
        self.assertIn("alchemist", LOCATIONS["lugenburg"].npcs)
        self.assertIn("chronicler", LOCATIONS["lugenburg"].npcs)
        self.assertIn("collegium", LOCATIONS)
        self.assertIn("storm_peak", LOCATIONS)
        self.assertIn("coast", LOCATIONS)
        self.assertIn("swamp", LOCATIONS)
        self.assertTrue(LOCATIONS["collegium"].study)

    def test_shop_categories_and_guild_discount(self) -> None:
        game = session()
        categories = {offer.category for offer in game.offers}
        self.assertTrue({"consumable", "weapon", "armor", "service"} <= categories)
        weapon = next(offer for offer in game.offers if offer.category == "weapon")
        game.player.factions["Гильдия Воров"]["relation"] = 0
        base = game.price_for(weapon)
        game.player.factions["Гильдия Воров"]["relation"] = 70
        self.assertLess(game.price_for(weapon), base)
        self.assertGreaterEqual(game.discount_for(weapon), 10)


class MusicTests(unittest.TestCase):
    """8-битная тема генерируется корректно и не требует внешних файлов."""

    def test_theme_is_valid_wav(self) -> None:
        import io
        import wave

        from gamecore.music import build_theme

        data = build_theme()
        self.assertTrue(data.startswith(b"RIFF"))
        with wave.open(io.BytesIO(data)) as handle:
            self.assertEqual(handle.getframerate(), 32000)
            self.assertEqual(handle.getnchannels(), 2)
            self.assertGreater(handle.getnframes() / handle.getframerate(), 8.0)

    def test_player_can_be_disabled(self) -> None:
        from gamecore.music import MusicPlayer

        player = MusicPlayer(enabled=False)
        player.start()
        self.assertFalse(player.enabled)
        player.stop()

    def test_settings_have_music_default(self) -> None:
        from gamecore.save_system import DEFAULT_SETTINGS

        self.assertIn("music", DEFAULT_SETTINGS)
        self.assertIn("music_volume", DEFAULT_SETTINGS)
        self.assertIn("sfx", DEFAULT_SETTINGS)

    def test_all_context_tracks_are_valid(self) -> None:
        import io
        import wave

        from gamecore.music import TRACKS, build_track

        required = {
            "menu",
            "world",
            "battle",
            "boss",
            "shop",
            "scene",
            "victory",
            "defeat",
        }
        self.assertTrue(required.issubset(TRACKS))
        self.assertGreaterEqual(len(TRACKS), 35)
        for name in (
            "mountain",
            "swamp",
            "storm",
            "lair",
            "celestial",
            "collegium",
            "intro",
        ):
            self.assertIn(name, TRACKS)
        for name in ("rain", "snow", "cold", "heat", "wind", "fog"):
            self.assertIn(name, TRACKS)
        for name in sorted(required | {"storm", "collegium", "snow"}):
            data = build_track(name)
            self.assertTrue(data.startswith(b"RIFF"), name)
            with wave.open(io.BytesIO(data)) as handle:
                duration = handle.getnframes() / handle.getframerate()
            self.assertGreater(duration, 5.0, name)

    def test_disabled_player_stays_silent(self) -> None:
        from gamecore.music import MusicPlayer

        player = MusicPlayer(enabled=False)
        player.play("shop")
        self.assertEqual(player.track, "shop")
        player.play("nope")
        self.assertEqual(player.track, "world")
        player.stop()

    def test_volume_and_sfx(self) -> None:
        from gamecore.music import MusicPlayer, SoundPlayer, ensure_sfx_file

        player = MusicPlayer(enabled=False, volume=150)
        self.assertEqual(player.volume, 100)
        player.set_volume(-5)
        self.assertEqual(player.volume, 0)
        sfx = SoundPlayer(enabled=False, volume=60)
        self.assertEqual(sfx.volume, 60)
        path = ensure_sfx_file("coin")
        self.assertTrue(path is not None and path.stat().st_size > 100)


if __name__ == "__main__":
    unittest.main()
