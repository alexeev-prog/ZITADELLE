"""Мир игры: локации, переходы, погода и встречи."""

from __future__ import annotations

from dataclasses import dataclass, field
from random import Random, choice, randint

from gamecore.classes import Enemy, Player
from gamecore.constants import WEATHER, WEATHER_BY_TERRAIN


@dataclass(frozen=True)
class Location:
    id: str
    name: str
    terrain: str
    description: str
    neighbours: tuple[str, ...]
    enemies: tuple[str, ...] = ()
    npcs: tuple[str, ...] = ()
    shop: bool = False
    rest: bool = False
    craft: bool = False
    study: bool = False
    danger: int = 0
    color: str = "white"
    art: str = "ruins"
    tagline: str = ""


LOCATIONS: dict[str, Location] = {
    "lugenburg": Location(
        id="lugenburg",
        name="Люгенбург",
        terrain="долина",
        description=(
            "Столица людей. За высокими стенами горят фонари, пахнет хлебом "
            "и дымом кузниц. Говорят, под ратушей есть ход, которого "
            "нет на картах. Здесь можно отдохнуть и пополнить припасы."
        ),
        neighbours=("forest", "ruins", "collegium", "coast"),
        enemies=(),
        npcs=(
            "captain",
            "thief",
            "alchemist",
            "blacksmith",
            "guildmaster",
            "sergeant",
            "chronicler",
        ),
        shop=True,
        rest=True,
        craft=True,
        danger=0,
        color="yellow",
        art="lugenburg",
        tagline="Последний безопасный огонь",
    ),
    "collegium": Location(
        id="collegium",
        name="Коллегия магов",
        terrain="коллегия",
        description=(
            "Башня из светлого камня, где спорят о природе стихий и хранят "
            "запретные свитки. Здесь можно изучить чужие школы — за золото "
            "и ману, разумеется."
        ),
        neighbours=("lugenburg", "ruins"),
        npcs=("rector",),
        study=True,
        danger=0,
        color="cyan",
        art="collegium",
        tagline="Знание имеет цену",
    ),
    "forest": Location(
        id="forest",
        name="Проклятый лес",
        terrain="лес",
        description=(
            "Туман цепляется за ветви, а из глубины чащи доносится шёпот. "
            "Тропа петляет между стволами, и кто-то идёт следом. Друиды "
            "верят: лес помнит имя каждого, кто вошёл без дара."
        ),
        neighbours=("lugenburg", "cemetery", "ruins", "coast", "swamp"),
        enemies=("Лесной Вредитель", "Волк", "Паук", "Лесной Дух"),
        npcs=("druid",),
        danger=1,
        color="green",
        art="forest",
        tagline="Здесь деревья помнят имена",
    ),
    "cemetery": Location(
        id="cemetery",
        name="Старое кладбище",
        terrain="кладбище",
        description=(
            "Плиты сдвинуты изнутри. Над могилами висит сладкий запах "
            "тления, а по ночам здесь слишком много следов нежити. На самой "
            "старой плите стёрто имя, но не стёрта клятва."
        ),
        neighbours=("forest", "swamp"),
        enemies=("Скелет", "Мертвец", "Призрак", "Некромант"),
        danger=2,
        color="green",
        art="cemetery",
        tagline="Мёртвые не любят гостей",
    ),
    "ruins": Location(
        id="ruins",
        name="Руины Аэлиндала",
        terrain="руины",
        description=(
            "Осколки древней башни светятся под слоем пепла. Ветер носит "
            "обрывки заклинаний, а каменные стражи всё ещё помнят приказ. "
            "Под пеплом угадывается герб дома Аэлин, расколотый надвое."
        ),
        neighbours=("forest", "lugenburg", "dungeon", "collegium", "storm_peak"),
        enemies=("Горгулья", "Каменный тролль", "Архимаг", "Теневой страж"),
        npcs=("mage",),
        danger=2,
        color="cyan",
        art="ruins",
        tagline="Знание стерегут камни",
    ),
    "storm_peak": Location(
        id="storm_peak",
        name="Штормовой перевал",
        terrain="горы",
        description=(
            "Ветер сбивает с ног, а молнии бьют в древние менгиры. Здесь "
            "когда-то стояла обсерватория Аэлиндала; теперь её стерегут "
            "горгульи и грозовые тени."
        ),
        neighbours=("ruins",),
        enemies=("Горгулья", "Каменный тролль", "Теневой страж"),
        danger=3,
        color="blue",
        art="storm_peak",
        tagline="Небо помнит имена",
    ),
    "coast": Location(
        id="coast",
        name="Туманный берег",
        terrain="берег",
        description=(
            "Серые волны бьются о камни, а туман скрывает всё дальше "
            "десятка шагов. Здесь пропадают лодки и слишком часто "
            "находят следы чужих сапог."
        ),
        neighbours=("lugenburg", "forest"),
        enemies=("Разбойник", "Волк", "Лесной Дух"),
        danger=1,
        color="blue",
        art="coast",
        tagline="Море не отдаёт своих",
    ),
    "swamp": Location(
        id="swamp",
        name="Гнилая топь",
        terrain="болото",
        description=(
            "Кочки дрожат под ногами, а вода пахнет железом и тиной. "
            "Огоньки над трясиной манят путников и не обещают ничего "
            "хорошего."
        ),
        neighbours=("forest", "cemetery"),
        enemies=("Паук", "Мертвец", "Лесной Дух"),
        danger=2,
        color="green",
        art="swamp",
        tagline="Топь помнит каждый шаг",
    ),
    "dungeon": Location(
        id="dungeon",
        name="Подземелье Цитадели",
        terrain="подземелье",
        description=(
            "Впереди начинается путь к сердцу проклятия. Воздух тяжёлый, "
            "а каждый шаг отдаётся эхом в пустых залах. Стены помнят "
            "приказы, которые лучше не повторять."
        ),
        neighbours=("ruins",),
        enemies=("Лич", "Тёмный Рыцарь", "Теневой страж", "Дракон"),
        npcs=("keeper",),
        danger=3,
        color="magenta",
        art="dungeon",
        tagline="Сердце Цитадели ждёт",
    ),
}


@dataclass(frozen=True)
class Npc:
    id: str
    name: str
    title: str
    location: str
    dialogue: tuple[str, ...]
    offers: tuple[str, ...] = ()
    completes: tuple[str, ...] = ()
    color: str = "yellow"
    art: str = "npc"


NPCS: dict[str, Npc] = {
    "captain": Npc(
        "captain",
        "Капитан Элен",
        "капитан стражи",
        "lugenburg",
        (
            "Добро пожаловать в Люгенбург, странник.",
            "Сначала найди сержанта Ральфа: он ведёт патрули и знает, "
            "откуда лезет нежить.",
            "Когда разберёшься с кладбищем, возвращайся — у Ордена будет дело.",
        ),
        ("start", "necromancers", "epilogue"),
        (),
        "yellow",
        "captain",
    ),
    "thief": Npc(
        "thief",
        "Скользкий Дик",
        "тень из Гильдии Воров",
        "lugenburg",
        (
            "Тсс... Не привлекай внимания, у стен есть уши.",
            "В городской ратуше лежат бумаги, которые очень интересуют моих друзей.",
            "Достань их. Плата будет щедрой, а вопросы — лишними.",
        ),
        ("thieves",),
        (),
        "magenta",
        "rogue",
    ),
    "druid": Npc(
        "druid",
        "Друид Терен",
        "голос рощи",
        "forest",
        (
            "Приветствую, дитя природы.",
            "Лесные вредители выгрызают корни священной рощи. Каждый день "
            "чаща слабеет.",
            "Помоги нам — и природа щедро вознаградит тебя.",
        ),
        ("nature",),
        (),
        "green",
        "druid",
    ),
    "mage": Npc(
        "mage",
        "Маг Ирина",
        "хранительница знаний",
        "ruins",
        (
            "Осторожно, руины не любят громких шагов.",
            "Здесь сохранился древний артефакт — осколок печати Цитадели.",
            "Найди его, пока тьма не нашла нас.",
        ),
        ("artifact",),
        (),
        "cyan",
        "mage",
    ),
    "keeper": Npc(
        "keeper",
        "Хранитель Морвен",
        "последний страж подземелья",
        "dungeon",
        (
            "Ты дошёл дальше многих. Это уже немало.",
            "В глубине спит дракон, а тени Цитадели служат ему.",
            "Если решишься — знай: обратной дороги может не быть.",
        ),
        ("dragon", "citadel_heart", "necromancy", "abyss"),
        (),
        "magenta",
        "keeper",
    ),
    "alchemist": Npc(
        "alchemist",
        "Алхимик Бри",
        "зелейница и травница",
        "lugenburg",
        (
            "Травы нынче дороги, а лес щедр только к смелым.",
            "Мне нужны корни из Проклятого леса. Не пугайся шёпота — он безвреден.",
            "Принесёшь — сварю эликсир, который вытащит тебя с того света.",
        ),
        ("herbs",),
        (),
        "green",
        "alchemist",
    ),
    "blacksmith": Npc(
        "blacksmith",
        "Кузнец Орн",
        "мастер Гильдии Кузнецов",
        "lugenburg",
        (
            "Сталь любит огонь, а огонь — терпение.",
            "В руинах спят каменные големы. Их ядро — лучшая руда для клинка.",
            "Принеси два ядра, и я выкую тебе меч, который не подведёт.",
        ),
        ("forge",),
        (),
        "orange",
        "blacksmith",
    ),
    "guildmaster": Npc(
        "guildmaster",
        "Мастер Тень",
        "глава Гильдии Воров",
        "lugenburg",
        (
            "Тише. Стража слышит даже мысли.",
            "Разбойники обнаглели и грабят наших людей на лесной дороге.",
            "Убери троих — и Гильдия запомнит услугу. Золотом не обижу.",
        ),
        ("guild_trial",),
        (),
        "magenta",
        "guildmaster",
    ),
    "sergeant": Npc(
        "sergeant",
        "Сержант Ральф",
        "щит Ордена Света",
        "lugenburg",
        (
            "Орден держит стены, но кладбище мы не удержали.",
            "Скелеты снова поднимаются из старых могил.",
            "Пройди патрулём по кладбищу и выжги нежить. Свет тебе в помощь.",
        ),
        ("order_patrol",),
        ("start",),
        "yellow",
        "sergeant",
    ),
    "chronicler": Npc(
        "chronicler",
        "Летописец Аврелий",
        "хранитель городской хроники",
        "lugenburg",
        (
            "Город помнит не то, что пишут в хрониках.",
            "Дом Аэлиндала пал не от дракона. Его сломали изнутри: печать, "
            "совет и предательство.",
            "В руинах остались следы. Принеси их — и я расскажу правду.",
        ),
        ("hermit",),
        ("last_light",),
        "cyan",
        "chronicler",
    ),
    "rector": Npc(
        "rector",
        "Ректор Аделаида",
        "глава Коллегии магов",
        "collegium",
        (
            "Здесь не спрашивают, откуда ты пришёл. Здесь смотрят, что ты "
            "готов отдать за знание.",
            "Школы ревнивы, но чары не принадлежат никому. За золото и ману "
            "Коллегия откроет тебе чужие школы.",
            "Не пытайся выучить всё сразу: мана — тоже учитель.",
        ),
        (),
        (),
        "cyan",
        "rector",
    ),
}


@dataclass
class WorldState:
    location_id: str = "lugenburg"
    day: int = 1
    turn: int = 0
    weather: str = "ясно"
    discovered: set[str] = field(default_factory=lambda: {"lugenburg"})
    flags: dict[str, bool] = field(default_factory=dict)

    @property
    def location(self) -> Location:
        return LOCATIONS[self.location_id]

    def travel(self, target: str) -> tuple[bool, str]:
        if target not in self.location.neighbours:
            return False, "Отсюда нет дороги в это место."
        if target not in LOCATIONS:
            return False, "Этой локации пока нет на карте."
        self.location_id = target
        self.discovered.add(target)
        self.advance_time()
        if self.weather not in self.weather_pool() or randint(1, 4) == 1:
            self.weather = self.roll_weather()
        return True, f"Вы прибыли в «{LOCATIONS[target].name}»."

    def weather_pool(self) -> tuple[str, ...]:
        return WEATHER_BY_TERRAIN.get(self.location.terrain, tuple(WEATHER))

    def roll_weather(self) -> str:
        return choice(self.weather_pool())

    def advance_time(self) -> None:
        self.turn += 1
        if self.turn % 10 == 0:
            self.day += 1
        if randint(1, 3) == 1:
            self.weather = self.roll_weather()

    def create_enemy(
        self, player: Player, rng: Random | None = None, boss: bool = False
    ) -> Enemy:
        rng = rng or Random()
        location = self.location
        pool = list(location.enemies)
        if not pool:
            pool = ["Разбойник"]
        if boss and "Дракон" in pool:
            name = "Дракон"
        else:
            name = rng.choice(pool)
        return Enemy(player, name, location.terrain, rng)

    def to_dict(self) -> dict:
        return {
            "location_id": self.location_id,
            "day": self.day,
            "turn": self.turn,
            "weather": self.weather,
            "discovered": sorted(self.discovered),
            "flags": self.flags,
        }

    @classmethod
    def from_dict(cls, data: dict) -> WorldState:
        location_id = data.get("location_id", "lugenburg")
        if location_id not in LOCATIONS:
            location_id = "lugenburg"
        weather = data.get("weather", "ясно")
        if weather not in WEATHER:
            weather = "ясно"
        return cls(
            location_id=location_id,
            day=max(1, int(data.get("day", 1))),
            turn=max(0, int(data.get("turn", 0))),
            weather=weather,
            discovered=set(data.get("discovered", ["lugenburg"])) | {"lugenburg"},
            flags=dict(data.get("flags", {})),
        )
