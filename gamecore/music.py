"""Фоновая 8-битная музыка ZITADELLE.

Треки генерируются процедурно (без внешних файлов и зависимостей):
несколько волновых форм ведут мелодию, бас и подложку, шум — ударные.
Стерео, задержки и мягкая компрессия делают звук объёмнее.
Воспроизведение идёт через первый доступный плеер (paplay/aplay/ffplay/play).

Набор треков:
    menu       — заглавный экран, героическая тема;
    world      — исследование мира, спокойный мотив;
    road       — дорога между локациями;
    forest     — Проклятый лес;
    cemetery   — Старое кладбище;
    ruins      — Руины Аэлиндала;
    dungeon    — Подземелье Цитадели;
    night      — ночная тихая тема;
    tavern     — таверна Люгенбурга;
    guild      — гильдейские залы;
    temple     — храм и свет;
    shop       — лавка, светлый и бодрый;
    scene      — диалоги и сюжетные сцены;
    battle     — бой, быстрый и жёсткий;
    fire       — огненный бой;
    ice        — ледяной бой;
    abyss      — бездна и тьма;
    boss       — бой с боссом;
    final_boss — финальная битва;
    victory    — фанфара победы;
    defeat     — мрачная тема поражения;
    epilogue   — эпилог, тихая надежда;
    mountain   — горные перевалы и древние руины;
    swamp      — топь, туман и дождь;
    storm      — гроза и разряды молний;
    lair       — логово чудовища;
    celestial  — светлый храм и небеса;
    collegium  — залы Коллегии магов;
    intro      — вступление и легенда Тандерхейма.
"""

from __future__ import annotations

import io
import math
import os
import random
import shutil
import subprocess
import threading
import time
import wave
from pathlib import Path

SAMPLE_RATE = 32000
MUSIC_VERSION = 9

_MENU_MELODY = [
    [659.25, 880.00, 1046.50, 987.77, 880.00, 659.25, 523.25, 659.25],
    [698.46, 880.00, 1046.50, 880.00, 698.46, 659.25, 587.33, 523.25],
    [659.25, 783.99, 1046.50, 987.77, 783.99, 659.25, 587.33, 659.25],
    [587.33, 783.99, 987.77, 880.00, 783.99, 587.33, 493.88, 587.33],
    [880.00, 1046.50, 1318.51, 1174.66, 1046.50, 880.00, 659.25, 880.00],
    [698.46, 1046.50, 880.00, 698.46, 880.00, 1046.50, 1174.66, 1046.50],
    [783.99, 1046.50, 1318.51, 1174.66, 1046.50, 783.99, 659.25, 783.99],
    [987.77, 1174.66, 1567.98, 1396.91, 1174.66, 987.77, 783.99, 987.77],
]

TRACKS = {
    "menu": {
        "tempo": 96,
        "chords": [
            [220.00, 261.63, 329.63],
            [174.61, 220.00, 261.63],
            [130.81, 164.81, 196.00],
            [196.00, 246.94, 293.66],
        ],
        "melody": _MENU_MELODY,
        "arp": 16,
        "arp_amp": 0.05,
        "bass": "half",
        "bass_amp": 0.16,
        "drums": "soft",
        "lead_amp": 0.13,
        "lead_duty": 0.5,
        "seed": 8,
    },
    "world": {
        "tempo": 84,
        "chords": [
            [220.00, 261.63, 329.63],
            [164.81, 196.00, 246.94],
            [174.61, 220.00, 261.63],
            [196.00, 246.94, 293.66],
        ],
        "motif": [0, 2, 1, 3, 2, 4, 1, 2],
        "arp": 8,
        "arp_amp": 0.04,
        "bass": "half",
        "bass_amp": 0.13,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.032,
        "lead_amp": 0.10,
        "lead_duty": 0.35,
        "seed": 14,
    },
    "battle": {
        "tempo": 140,
        "chords": [
            [164.81, 196.00, 246.94],
            [130.81, 164.81, 196.00],
            [146.83, 185.00, 220.00],
            [123.47, 155.56, 185.00],
        ],
        "motif": [0, 3, 2, 3, 1, 2, 3, 1],
        "arp": 16,
        "arp_amp": 0.045,
        "bass": "eighth",
        "bass_amp": 0.15,
        "drums": "hard",
        "lead_amp": 0.12,
        "lead_duty": 0.5,
        "seed": 21,
    },
    "boss": {
        "tempo": 152,
        "chords": [
            [138.59, 166.12, 207.65],
            [110.00, 138.59, 164.81],
            [123.47, 155.56, 185.00],
            [103.83, 123.47, 155.56],
        ],
        "motif": [0, 3, 1, 3, 2, 0, 3, 2],
        "arp": 16,
        "arp_amp": 0.04,
        "bass": "eighth",
        "bass_amp": 0.17,
        "drums": "heavy",
        "lead_amp": 0.13,
        "lead_duty": 0.25,
        "seed": 33,
    },
    "shop": {
        "tempo": 112,
        "chords": [
            [130.81, 164.81, 196.00],
            [98.00, 123.47, 146.83],
            [110.00, 130.81, 164.81],
            [87.31, 110.00, 130.81],
        ],
        "motif": [0, 1, 2, 3, 2, 1, 0, 2],
        "arp": 8,
        "arp_amp": 0.05,
        "bass": "quarter",
        "bass_amp": 0.12,
        "drums": "soft",
        "lead_amp": 0.10,
        "lead_duty": 0.5,
        "seed": 41,
    },
    "scene": {
        "tempo": 72,
        "chords": [
            [220.00, 261.63, 329.63],
            [174.61, 220.00, 261.63],
            [130.81, 164.81, 196.00],
            [164.81, 207.65, 246.94],
        ],
        "motif": [0, 2, 4, 2, 1, 3, 2, 0],
        "arp": 4,
        "arp_amp": 0.035,
        "bass": "half",
        "bass_amp": 0.10,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.045,
        "lead_amp": 0.08,
        "lead_duty": 0.25,
        "seed": 52,
    },
    "forest": {
        "tempo": 88,
        "chords": [
            [146.83, 174.61, 220.00],
            [116.54, 146.83, 174.61],
            [174.61, 220.00, 261.63],
            [130.81, 164.81, 196.00],
        ],
        "motif": [0, 2, 1, 3, 2, 4, 1, 2],
        "arp": 8,
        "arp_amp": 0.04,
        "bass": "half",
        "bass_amp": 0.12,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.03,
        "lead_amp": 0.09,
        "lead_duty": 0.35,
        "seed": 81,
    },
    "cemetery": {
        "tempo": 66,
        "chords": [
            [220.00, 261.63, 329.63],
            [174.61, 220.00, 261.63],
            [146.83, 174.61, 220.00],
            [164.81, 207.65, 246.94],
        ],
        "motif": [4, 3, 2, 1, 0, 1, 2, 0],
        "arp": 4,
        "arp_amp": 0.03,
        "bass": "half",
        "bass_amp": 0.09,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.05,
        "lead_amp": 0.075,
        "lead_duty": 0.25,
        "seed": 91,
    },
    "ruins": {
        "tempo": 92,
        "chords": [
            [164.81, 196.00, 246.94],
            [130.81, 164.81, 196.00],
            [196.00, 246.94, 293.66],
            [146.83, 185.00, 220.00],
        ],
        "motif": [0, 1, 3, 2, 4, 3, 1, 0],
        "arp": 16,
        "arp_amp": 0.035,
        "bass": "half",
        "bass_amp": 0.12,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.028,
        "lead_amp": 0.09,
        "lead_duty": 0.25,
        "seed": 101,
    },
    "dungeon": {
        "tempo": 100,
        "chords": [
            [130.81, 155.56, 196.00],
            [103.83, 130.81, 155.56],
            [155.56, 196.00, 233.08],
            [116.54, 146.83, 174.61],
        ],
        "motif": [0, 3, 2, 3, 1, 0, 3, 1],
        "arp": 8,
        "arp_amp": 0.04,
        "bass": "eighth",
        "bass_amp": 0.15,
        "drums": "soft",
        "pad": True,
        "pad_amp": 0.04,
        "lead_amp": 0.10,
        "lead_duty": 0.25,
        "seed": 111,
    },
    "victory": {
        "tempo": 126,
        "repeats": 1,
        "chords": [
            [130.81, 164.81, 196.00],
            [174.61, 220.00, 261.63],
            [196.00, 246.94, 293.66],
            [130.81, 164.81, 196.00],
        ],
        "motif": [0, 2, 3, 4, 3, 2, 0, 4],
        "arp": 8,
        "arp_amp": 0.05,
        "bass": "quarter",
        "bass_amp": 0.12,
        "drums": "soft",
        "lead_amp": 0.13,
        "lead_duty": 0.5,
        "seed": 61,
    },
    "defeat": {
        "tempo": 60,
        "repeats": 1,
        "chords": [
            [220.00, 261.63, 329.63],
            [174.61, 220.00, 261.63],
            [146.83, 174.61, 220.00],
            [164.81, 196.00, 246.94],
        ],
        "motif": [4, 3, 2, 1, 0, 1, 2, 0],
        "arp": 4,
        "arp_amp": 0.03,
        "bass": "half",
        "bass_amp": 0.10,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.05,
        "lead_amp": 0.08,
        "lead_duty": 0.25,
        "seed": 73,
    },
    "tavern": {
        "tempo": 108,
        "chords": [
            [130.81, 164.81, 196.00],
            [174.61, 220.00, 261.63],
            [196.00, 246.94, 293.66],
            [130.81, 164.81, 196.00],
        ],
        "motif": [0, 2, 4, 2, 1, 3, 2, 1],
        "arp": 8,
        "arp_amp": 0.04,
        "arp_wave": "sine",
        "bass": "quarter",
        "bass_amp": 0.11,
        "drums": "soft",
        "pad": True,
        "pad_amp": 0.024,
        "pad_wave": "organ",
        "lead_amp": 0.10,
        "lead_duty": 0.45,
        "lead_wave": "pulse",
        "lead_vibrato": 0.004,
        "seed": 121,
    },
    "guild": {
        "tempo": 76,
        "chords": [
            [146.83, 174.61, 220.00],
            [130.81, 164.81, 196.00],
            [110.00, 130.81, 164.81],
            [123.47, 146.83, 196.00],
        ],
        "motif": [0, 2, 4, 3, 1, 2, 0, 4],
        "arp": 4,
        "arp_amp": 0.035,
        "arp_wave": "triangle",
        "bass": "half",
        "bass_amp": 0.11,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.032,
        "pad_wave": "saw",
        "lead_amp": 0.085,
        "lead_duty": 0.3,
        "lead_wave": "saw",
        "lead_vibrato": 0.003,
        "seed": 131,
    },
    "temple": {
        "tempo": 60,
        "chords": [
            [174.61, 220.00, 261.63],
            [196.00, 246.94, 293.66],
            [130.81, 164.81, 196.00],
            [174.61, 220.00, 261.63],
        ],
        "motif": [0, 2, 4, 5, 4, 2, 1, 2],
        "arp": 4,
        "arp_amp": 0.03,
        "arp_wave": "sine",
        "bass": "half",
        "bass_amp": 0.09,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.04,
        "pad_wave": "organ",
        "lead_amp": 0.07,
        "lead_duty": 0.5,
        "lead_wave": "sine",
        "lead_vibrato": 0.005,
        "seed": 141,
    },
    "road": {
        "tempo": 92,
        "chords": [
            [196.00, 246.94, 293.66],
            [174.61, 220.00, 261.63],
            [130.81, 164.81, 196.00],
            [146.83, 185.00, 220.00],
        ],
        "motif": [0, 2, 1, 3, 2, 4, 3, 2],
        "arp": 8,
        "arp_amp": 0.04,
        "arp_wave": "pulse",
        "bass": "half",
        "bass_amp": 0.12,
        "drums": "soft",
        "pad": True,
        "pad_amp": 0.025,
        "pad_wave": "triangle",
        "lead_amp": 0.09,
        "lead_duty": 0.4,
        "lead_wave": "pulse",
        "lead_vibrato": 0.003,
        "seed": 151,
    },
    "night": {
        "tempo": 64,
        "chords": [
            [220.00, 261.63, 329.63],
            [174.61, 220.00, 261.63],
            [146.83, 174.61, 220.00],
            [164.81, 196.00, 246.94],
        ],
        "motif": [4, 3, 2, 1, 0, 1, 2, 4],
        "arp": 4,
        "arp_amp": 0.028,
        "arp_wave": "sine",
        "bass": "half",
        "bass_amp": 0.09,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.042,
        "pad_wave": "organ",
        "lead_amp": 0.07,
        "lead_duty": 0.25,
        "lead_wave": "sine",
        "lead_vibrato": 0.006,
        "seed": 161,
    },
    "fire": {
        "tempo": 150,
        "chords": [
            [146.83, 174.61, 220.00],
            [123.47, 146.83, 185.00],
            [155.56, 185.00, 233.08],
            [110.00, 130.81, 164.81],
        ],
        "motif": [0, 3, 2, 4, 1, 3, 2, 0],
        "arp": 16,
        "arp_amp": 0.045,
        "arp_wave": "saw",
        "bass": "eighth",
        "bass_amp": 0.16,
        "drums": "heavy",
        "lead_amp": 0.12,
        "lead_duty": 0.3,
        "lead_wave": "saw",
        "lead_vibrato": 0.004,
        "seed": 171,
    },
    "ice": {
        "tempo": 120,
        "chords": [
            [164.81, 196.00, 246.94],
            [130.81, 164.81, 196.00],
            [174.61, 220.00, 261.63],
            [146.83, 185.00, 220.00],
        ],
        "motif": [0, 2, 4, 5, 4, 2, 1, 0],
        "arp": 16,
        "arp_amp": 0.04,
        "arp_wave": "bell",
        "bass": "quarter",
        "bass_amp": 0.11,
        "drums": "soft",
        "pad": True,
        "pad_amp": 0.03,
        "pad_wave": "sine",
        "lead_amp": 0.09,
        "lead_duty": 0.25,
        "lead_wave": "bell",
        "lead_vibrato": 0.005,
        "seed": 181,
    },
    "abyss": {
        "tempo": 84,
        "chords": [
            [138.59, 166.12, 207.65],
            [110.00, 138.59, 164.81],
            [123.47, 155.56, 185.00],
            [103.83, 123.47, 155.56],
        ],
        "motif": [0, 3, 2, 1, 0, 2, 3, 1],
        "arp": 8,
        "arp_amp": 0.035,
        "arp_wave": "triangle",
        "bass": "half",
        "bass_amp": 0.14,
        "drums": "soft",
        "pad": True,
        "pad_amp": 0.045,
        "pad_wave": "saw",
        "lead_amp": 0.09,
        "lead_duty": 0.2,
        "lead_wave": "saw",
        "lead_vibrato": 0.006,
        "seed": 191,
    },
    "final_boss": {
        "tempo": 160,
        "chords": [
            [110.00, 130.81, 164.81],
            [87.31, 110.00, 130.81],
            [98.00, 123.47, 146.83],
            [82.41, 103.83, 130.81],
        ],
        "motif": [0, 3, 2, 4, 3, 1, 2, 0],
        "arp": 16,
        "arp_amp": 0.045,
        "arp_wave": "pulse",
        "bass": "eighth",
        "bass_amp": 0.18,
        "drums": "heavy",
        "lead_amp": 0.13,
        "lead_duty": 0.3,
        "lead_wave": "pulse",
        "lead_vibrato": 0.005,
        "seed": 201,
    },
    "epilogue": {
        "tempo": 70,
        "repeats": 2,
        "chords": [
            [130.81, 164.81, 196.00],
            [174.61, 220.00, 261.63],
            [196.00, 246.94, 293.66],
            [130.81, 164.81, 196.00],
        ],
        "motif": [0, 2, 4, 2, 1, 3, 2, 0],
        "arp": 8,
        "arp_amp": 0.035,
        "arp_wave": "sine",
        "bass": "half",
        "bass_amp": 0.10,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.04,
        "pad_wave": "organ",
        "lead_amp": 0.08,
        "lead_duty": 0.5,
        "lead_wave": "sine",
        "lead_vibrato": 0.004,
        "seed": 211,
    },
    "mountain": {
        "tempo": 104,
        "repeats": 2,
        "chords": [
            [146.83, 174.61, 220.00],
            [130.81, 164.81, 196.00],
            [110.00, 138.59, 164.81],
            [123.47, 155.56, 196.00],
        ],
        "motif": [0, 2, 4, 2, 3, 1, 2, 4],
        "arp": 16,
        "arp_amp": 0.045,
        "arp_wave": "pulse",
        "bass": "quarter",
        "bass_amp": 0.13,
        "drums": "soft",
        "pad": True,
        "pad_amp": 0.025,
        "pad_wave": "saw",
        "lead_amp": 0.11,
        "lead_duty": 0.45,
        "lead_wave": "pulse",
        "lead_vibrato": 0.003,
        "seed": 221,
    },
    "swamp": {
        "tempo": 66,
        "repeats": 2,
        "chords": [
            [110.00, 130.81, 164.81],
            [98.00, 123.47, 146.83],
            [87.31, 110.00, 130.81],
            [82.41, 103.83, 123.47],
        ],
        "motif": [0, 1, 3, 2, 4, 3, 1, 0],
        "arp": 4,
        "arp_amp": 0.03,
        "arp_wave": "sine",
        "bass": "half",
        "bass_amp": 0.10,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.045,
        "pad_wave": "organ",
        "lead_amp": 0.075,
        "lead_duty": 0.25,
        "lead_wave": "sine",
        "lead_vibrato": 0.006,
        "seed": 231,
    },
    "storm": {
        "tempo": 148,
        "repeats": 2,
        "chords": [
            [110.00, 138.59, 164.81],
            [98.00, 123.47, 146.83],
            [87.31, 110.00, 130.81],
            [103.83, 130.81, 155.56],
        ],
        "motif": [0, 4, 2, 3, 1, 4, 2, 0],
        "arp": 16,
        "arp_amp": 0.05,
        "arp_wave": "square",
        "bass": "eighth",
        "bass_amp": 0.16,
        "drums": "hard",
        "pad": True,
        "pad_amp": 0.025,
        "pad_wave": "saw",
        "lead_amp": 0.12,
        "lead_duty": 0.25,
        "lead_wave": "saw",
        "lead_vibrato": 0.004,
        "seed": 241,
    },
    "lair": {
        "tempo": 136,
        "repeats": 2,
        "chords": [
            [82.41, 103.83, 123.47],
            [73.42, 92.50, 110.00],
            [65.41, 82.41, 98.00],
            [61.74, 77.78, 92.50],
        ],
        "motif": [0, 3, 2, 4, 1, 3, 2, 0],
        "arp": 16,
        "arp_amp": 0.045,
        "arp_wave": "saw",
        "bass": "eighth",
        "bass_amp": 0.17,
        "drums": "heavy",
        "pad": True,
        "pad_amp": 0.03,
        "pad_wave": "saw",
        "lead_amp": 0.12,
        "lead_duty": 0.2,
        "lead_wave": "saw",
        "lead_vibrato": 0.005,
        "seed": 251,
    },
    "celestial": {
        "tempo": 60,
        "repeats": 2,
        "chords": [
            [261.63, 329.63, 392.00],
            [220.00, 261.63, 329.63],
            [174.61, 220.00, 261.63],
            [196.00, 246.94, 293.66],
        ],
        "motif": [0, 2, 4, 5, 4, 2, 1, 2],
        "arp": 8,
        "arp_amp": 0.035,
        "arp_wave": "sine",
        "bass": "half",
        "bass_amp": 0.09,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.05,
        "pad_wave": "organ",
        "lead_amp": 0.075,
        "lead_duty": 0.5,
        "lead_wave": "sine",
        "lead_vibrato": 0.004,
        "seed": 261,
    },
    "collegium": {
        "tempo": 76,
        "repeats": 2,
        "chords": [
            [220.00, 261.63, 329.63],
            [196.00, 246.94, 293.66],
            [174.61, 220.00, 261.63],
            [164.81, 207.65, 246.94],
        ],
        "motif": [0, 2, 4, 5, 3, 2, 1, 2],
        "arp": 8,
        "arp_amp": 0.04,
        "arp_wave": "sine",
        "bass": "half",
        "bass_amp": 0.10,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.045,
        "pad_wave": "organ",
        "lead_amp": 0.085,
        "lead_duty": 0.4,
        "lead_wave": "triangle",
        "lead_vibrato": 0.004,
        "seed": 271,
    },
    "intro": {
        "tempo": 58,
        "repeats": 2,
        "chords": [
            [130.81, 164.81, 196.00],
            [110.00, 138.59, 164.81],
            [98.00, 123.47, 146.83],
            [87.31, 110.00, 130.81],
        ],
        "motif": [0, 2, 4, 2, 3, 1, 2, 0],
        "arp": 8,
        "arp_amp": 0.04,
        "arp_wave": "sine",
        "bass": "half",
        "bass_amp": 0.11,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.05,
        "pad_wave": "organ",
        "lead_amp": 0.09,
        "lead_duty": 0.5,
        "lead_wave": "sine",
        "lead_vibrato": 0.005,
        "seed": 281,
    },
    "rain": {
        "tempo": 78,
        "repeats": 2,
        "chords": [
            [146.83, 174.61, 220.00],
            [130.81, 164.81, 196.00],
            [123.47, 155.56, 185.00],
            [110.00, 138.59, 164.81],
        ],
        "motif": [0, 2, 1, 4, 3, 2, 0, 1],
        "arp": 8,
        "arp_amp": 0.032,
        "arp_wave": "sine",
        "bass": "half",
        "bass_amp": 0.09,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.04,
        "pad_wave": "triangle",
        "lead_amp": 0.075,
        "lead_duty": 0.25,
        "lead_wave": "bell",
        "lead_vibrato": 0.006,
        "seed": 291,
    },
    "snow": {
        "tempo": 62,
        "repeats": 2,
        "chords": [
            [220.00, 261.63, 329.63],
            [196.00, 246.94, 293.66],
            [174.61, 220.00, 261.63],
            [164.81, 207.65, 246.94],
        ],
        "motif": [0, 4, 2, 1, 3, 4, 2, 0],
        "arp": 16,
        "arp_amp": 0.04,
        "arp_wave": "bell",
        "bass": "half",
        "bass_amp": 0.08,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.05,
        "pad_wave": "sine",
        "lead_amp": 0.085,
        "lead_duty": 0.25,
        "lead_wave": "bell",
        "lead_vibrato": 0.008,
        "seed": 301,
    },
    "cold": {
        "tempo": 54,
        "repeats": 2,
        "chords": [
            [110.00, 130.81, 164.81],
            [98.00, 123.47, 146.83],
            [87.31, 110.00, 130.81],
            [82.41, 103.83, 123.47],
        ],
        "motif": [0, 3, 1, 4, 2, 3, 0, 2],
        "arp": 4,
        "arp_amp": 0.025,
        "arp_wave": "sine",
        "bass": "half",
        "bass_amp": 0.11,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.055,
        "pad_wave": "organ",
        "lead_amp": 0.07,
        "lead_duty": 0.5,
        "lead_wave": "sine",
        "lead_vibrato": 0.01,
        "seed": 311,
    },
    "heat": {
        "tempo": 106,
        "repeats": 2,
        "chords": [
            [164.81, 207.65, 246.94],
            [146.83, 185.00, 220.00],
            [174.61, 220.00, 261.63],
            [130.81, 164.81, 196.00],
        ],
        "motif": [0, 2, 4, 1, 3, 4, 2, 1],
        "arp": 16,
        "arp_amp": 0.045,
        "arp_wave": "pulse",
        "bass": "quarter",
        "bass_amp": 0.14,
        "drums": "soft",
        "pad": True,
        "pad_amp": 0.025,
        "pad_wave": "saw",
        "lead_amp": 0.105,
        "lead_duty": 0.35,
        "lead_wave": "square",
        "lead_vibrato": 0.006,
        "seed": 321,
    },
    "wind": {
        "tempo": 88,
        "repeats": 2,
        "chords": [
            [174.61, 220.00, 261.63],
            [146.83, 185.00, 220.00],
            [196.00, 246.94, 293.66],
            [130.81, 164.81, 196.00],
        ],
        "motif": [0, 4, 1, 3, 2, 4, 0, 2],
        "arp": 8,
        "arp_amp": 0.035,
        "arp_wave": "triangle",
        "bass": "half",
        "bass_amp": 0.09,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.045,
        "pad_wave": "saw",
        "lead_amp": 0.08,
        "lead_duty": 0.25,
        "lead_wave": "triangle",
        "lead_vibrato": 0.012,
        "seed": 331,
    },
    "fog": {
        "tempo": 58,
        "repeats": 2,
        "chords": [
            [130.81, 155.56, 196.00],
            [116.54, 146.83, 174.61],
            [103.83, 130.81, 155.56],
            [98.00, 123.47, 146.83],
        ],
        "motif": [0, 1, 3, 2, 4, 1, 3, 0],
        "arp": 4,
        "arp_amp": 0.028,
        "arp_wave": "sine",
        "bass": "half",
        "bass_amp": 0.08,
        "drums": "none",
        "pad": True,
        "pad_amp": 0.05,
        "pad_wave": "organ",
        "lead_amp": 0.07,
        "lead_duty": 0.5,
        "lead_wave": "sine",
        "lead_vibrato": 0.009,
        "seed": 341,
    },
}

_BUILD_LOCK = threading.Lock()
_SFX_LOCK = threading.Lock()
_WARM_STARTED = False


def _envelope(position: float, duration: float, attack: float = 0.012) -> float:
    release = min(0.09, duration * 0.4)
    if position < attack:
        return position / attack
    if position > duration - release:
        return max(0.0, (duration - position) / release)
    return 1.0


def _square(phase: float, duty: float = 0.5) -> float:
    return 1.0 if (phase % 1.0) < duty else -1.0


def _triangle(phase: float) -> float:
    value = (phase % 1.0) * 4.0
    if value < 1.0:
        return value
    if value < 3.0:
        return 2.0 - value
    return value - 4.0


def _saw(phase: float) -> float:
    return 2.0 * (phase % 1.0) - 1.0


def _sine(phase: float) -> float:
    return math.sin(2.0 * math.pi * (phase % 1.0))


def _wave_sample(kind: str, phase: float, duty: float) -> float:
    if kind == "triangle":
        return _triangle(phase)
    if kind == "saw":
        return _saw(phase)
    if kind == "sine":
        return _sine(phase)
    if kind == "organ":
        return (
            _sine(phase) * 0.62 + _sine(phase * 2.0) * 0.26 + _sine(phase * 4.0) * 0.12
        )
    if kind == "bell":
        return (
            _sine(phase) * 0.72
            + _sine(phase * 2.01) * 0.22
            + _sine(phase * 3.99) * 0.10
        )
    return _square(phase, duty)


def _add_tone(
    buffer: list[float],
    start: float,
    duration: float,
    frequency: float,
    amplitude: float,
    wave_kind: str = "square",
    duty: float = 0.5,
    attack: float = 0.012,
    vibrato: float = 0.0,
    vibrato_rate: float = 5.0,
) -> None:
    begin = int(start * SAMPLE_RATE)
    length = int(duration * SAMPLE_RATE)
    if length <= 0 or begin >= len(buffer) or frequency <= 0:
        return
    step = frequency / SAMPLE_RATE
    phase = 0.0
    for index in range(length):
        position = index / SAMPLE_RATE
        if position >= duration:
            break
        sample = _wave_sample(wave_kind, phase, duty)
        envelope = _envelope(position, duration, attack)
        if wave_kind == "bell":
            envelope *= math.exp(-3.2 * position / max(0.02, duration))
        if vibrato:
            envelope *= 1.0 + vibrato * math.sin(
                2.0 * math.pi * vibrato_rate * position
            )
        buffer[begin + index] += sample * amplitude * envelope
        phase += step
        if begin + index >= len(buffer) - 1:
            break


def _add_noise(
    buffer: list[float],
    start: float,
    duration: float,
    amplitude: float,
    rng: random.Random,
) -> None:
    begin = int(start * SAMPLE_RATE)
    length = int(duration * SAMPLE_RATE)
    for index in range(length):
        if begin + index >= len(buffer):
            break
        decay = 1.0 - index / max(1, length)
        buffer[begin + index] += rng.uniform(-1.0, 1.0) * amplitude * decay * decay


def _add_kick(buffer: list[float], start: float, amplitude: float) -> None:
    begin = int(start * SAMPLE_RATE)
    length = int(0.14 * SAMPLE_RATE)
    phase = 0.0
    for index in range(length):
        if begin + index >= len(buffer):
            break
        t = index / max(1, length)
        frequency = 120.0 * (1.0 - t) + 45.0 * t
        phase += frequency / SAMPLE_RATE
        buffer[begin + index] += _square(phase, 0.5) * amplitude * (1.0 - t) ** 2


def _chord_tones(chord: list[float]) -> list[float]:
    root, third, fifth = chord
    return [root * 2.0, third * 2.0, fifth * 2.0, root * 4.0, fifth * 2.0, third * 2.0]


def _bar_melody(chord: list[float], motif: list[int]) -> list[float]:
    tones = _chord_tones(chord)
    return [tones[index % len(tones)] for index in motif]


def _add_drums(
    buffer: list[float], start: float, beat: float, style: str, rng: random.Random
) -> None:
    if style == "none":
        return
    if style == "soft":
        _add_kick(buffer, start, 0.20)
        _add_kick(buffer, start + 2 * beat, 0.18)
        for pulse in (1, 3):
            _add_noise(buffer, start + pulse * beat, 0.04, 0.03, rng)
        return
    if style == "hard":
        _add_kick(buffer, start, 0.25)
        _add_kick(buffer, start + 2 * beat, 0.2)
        for pulse in (1, 3):
            _add_noise(buffer, start + pulse * beat, 0.09, 0.10, rng)
        for half in range(8):
            _add_noise(buffer, start + half * beat / 2.0, 0.028, 0.025, rng)
        return
    # heavy
    for pulse in range(4):
        _add_kick(buffer, start + pulse * beat, 0.27)
    for pulse in (1, 3):
        _add_noise(buffer, start + pulse * beat, 0.12, 0.12, rng)
    for half in range(8):
        _add_noise(buffer, start + half * beat / 2.0, 0.03, 0.03, rng)


def _stereoize(buffer: list[float]) -> tuple[list[float], list[float], float]:
    """Лёгкая стерео-задержка и нормализация громкости."""
    size = len(buffer)
    left = [0.0] * size
    right = [0.0] * size
    delay_a = int(0.19 * SAMPLE_RATE)
    delay_b = int(0.31 * SAMPLE_RATE)
    peak = 0.0
    for index, sample in enumerate(buffer):
        left_sample = sample
        right_sample = sample
        if index >= delay_a:
            echo = buffer[index - delay_a]
            left_sample += echo * 0.16
            right_sample += echo * 0.06
        if index >= delay_b:
            echo = buffer[index - delay_b]
            right_sample += echo * 0.14
            left_sample += echo * 0.05
        left[index] = left_sample
        right[index] = right_sample
        peak = max(peak, abs(left_sample), abs(right_sample))
    gain = 0.92 / peak if peak > 0.0001 else 1.0
    return left, right, gain


def _wav_stereo(left: list[float], right: list[float], gain: float) -> bytes:
    frames = bytearray()
    for left_sample, right_sample in zip(left, right):
        for sample in (left_sample, right_sample):
            value = max(-1.0, min(1.0, sample * gain))
            frames += int(value * 32767).to_bytes(2, "little", signed=True)
    stream = io.BytesIO()
    with wave.open(stream, "wb") as handle:  # type: ignore[arg-type]
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(bytes(frames))
    return stream.getvalue()


def _render(name: str) -> bytes:
    config = TRACKS.get(name, TRACKS["world"])
    beat = 60.0 / config["tempo"]
    repeats = int(config.get("repeats", 2))
    chords = config["chords"] * repeats
    melody = config.get("melody")
    total = len(chords) * 4.0 * beat
    buffer = [0.0] * (int((total + 0.35) * SAMPLE_RATE))
    rng = random.Random(config.get("seed", 7))
    bass_wave = str(config.get("bass_wave", "triangle"))
    arp_wave = str(config.get("arp_wave", "square"))
    pad_wave = str(config.get("pad_wave", "triangle"))
    lead_wave = str(config.get("lead_wave", "square"))

    for bar_index, chord in enumerate(chords):
        start = bar_index * 4.0 * beat
        bass = config.get("bass", "half")
        if bass == "half":
            steps = [(0.0, 1.9), (2.0, 1.9)]
        elif bass == "quarter":
            steps = [(index, 0.9) for index in range(4)]
        elif bass == "eighth":
            steps = [(index * 0.5, 0.42) for index in range(8)]
        else:
            steps = []
        for offset, duration in steps:
            _add_tone(
                buffer,
                start + offset * beat,
                duration * beat,
                chord[0] / 2.0,
                config.get("bass_amp", 0.14),
                bass_wave,
                attack=0.02,
            )

        subdivisions = int(config.get("arp", 8))
        if subdivisions:
            step = beat / subdivisions
            tones = _chord_tones(chord)
            for index in range(subdivisions):
                _add_tone(
                    buffer,
                    start + index * step,
                    step * 0.7,
                    tones[index % len(tones)],
                    config.get("arp_amp", 0.04),
                    arp_wave,
                    duty=0.25,
                )

        if config.get("pad"):
            for note in chord:
                amplitude = config.get("pad_amp", 0.035)
                _add_tone(
                    buffer,
                    start,
                    4.0 * beat * 0.98,
                    note,
                    amplitude,
                    pad_wave,
                    attack=0.18,
                )
                if pad_wave in ("organ", "saw"):
                    _add_tone(
                        buffer,
                        start,
                        4.0 * beat * 0.98,
                        note * 1.004,
                        amplitude * 0.3,
                        pad_wave,
                        attack=0.24,
                    )

        if melody is not None:
            notes = melody[bar_index % len(melody)]
        else:
            notes = _bar_melody(chord, config.get("motif", [0, 2, 1, 3, 2, 1, 2, 0]))
        for index, note in enumerate(notes):
            _add_tone(
                buffer,
                start + index * (beat / 2.0),
                beat / 2.0 * 0.9,
                note,
                config.get("lead_amp", 0.12),
                lead_wave,
                duty=config.get("lead_duty", 0.5),
                vibrato=config.get("lead_vibrato", 0.0),
            )

        _add_drums(buffer, start, beat, config.get("drums", "soft"), rng)

    left, right, gain = _stereoize(buffer)
    return _wav_stereo(left, right, gain)


def build_track(name: str) -> bytes:
    """Собирает WAV с зацикленным треком name."""
    return _render(name if name in TRACKS else "world")


def build_theme() -> bytes:
    """Совместимость: заглавная тема."""
    return build_track("menu")


def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(Path.home(), ".cache")
    directory = Path(base) / "zitadelle"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def cache_path(name: str = "menu") -> Path:
    safe = name if name in TRACKS else "world"
    return cache_dir() / f"theme8bit-v{MUSIC_VERSION}-{safe}.wav"


def ensure_track_file(name: str) -> Path | None:
    """Возвращает путь к WAV, собирая и кэшируя трек при необходимости."""
    path = cache_path(name)
    if path.exists() and path.stat().st_size > 1000:
        return path
    with _BUILD_LOCK:
        if path.exists() and path.stat().st_size > 1000:
            return path
        try:
            data = build_track(name)
            temporary = path.with_suffix(".tmp")
            temporary.write_bytes(data)
            temporary.replace(path)
        except OSError:
            return None
    return path


def ensure_theme_file() -> Path | None:
    """Совместимость: файл заглавной темы."""
    return ensure_track_file("menu")


def warm_cache(exclude: str | None = None) -> None:
    """Фоново собирает остальные треки, чтобы переключение было мгновенным."""
    global _WARM_STARTED
    if _WARM_STARTED:
        return
    _WARM_STARTED = True

    def worker() -> None:
        for name in TRACKS:
            if name == exclude:
                continue
            try:
                ensure_track_file(name)
            except OSError:
                pass

    threading.Thread(target=worker, daemon=True).start()


def _wav_bytes(buffer: list[float]) -> bytes:
    frames = bytearray()
    for sample in buffer:
        value = max(-1.0, min(1.0, sample * 0.9))
        frames += int(value * 32767).to_bytes(2, "little", signed=True)
    stream = io.BytesIO()
    with wave.open(stream, "wb") as handle:  # type: ignore[arg-type]
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(bytes(frames))
    return stream.getvalue()


def _render_sfx(name: str) -> bytes:
    buffer = [0.0] * int(0.55 * SAMPLE_RATE)
    if name == "move":
        _add_tone(buffer, 0.0, 0.045, 660, 0.16, "square", 0.25)
        _add_tone(buffer, 0.02, 0.045, 880, 0.10, "square", 0.25)
    elif name == "select":
        _add_tone(buffer, 0.0, 0.05, 784, 0.18)
        _add_tone(buffer, 0.05, 0.08, 1175, 0.16)
    elif name == "cancel":
        _add_tone(buffer, 0.0, 0.06, 330, 0.18)
        _add_tone(buffer, 0.06, 0.09, 220, 0.16)
    elif name == "coin":
        _add_tone(buffer, 0.0, 0.05, 1319, 0.16)
        _add_tone(buffer, 0.06, 0.12, 1760, 0.14)
    elif name == "error":
        _add_tone(buffer, 0.0, 0.14, 150, 0.20, "triangle")
        _add_tone(buffer, 0.06, 0.14, 118, 0.16, "triangle")
    elif name == "levelup":
        for index, frequency in enumerate((523, 659, 784, 1047)):
            _add_tone(buffer, index * 0.09, 0.12, frequency, 0.16)
    elif name == "open":
        _add_tone(buffer, 0.0, 0.05, 440, 0.14)
        _add_tone(buffer, 0.04, 0.07, 660, 0.12)
    elif name == "hit":
        rng = random.Random(5)
        _add_noise(buffer, 0.0, 0.06, 0.16, rng)
        _add_tone(buffer, 0.0, 0.08, 90, 0.18, "triangle")
    elif name == "theme":
        for index, frequency in enumerate((392, 523, 659, 784)):
            _add_tone(buffer, index * 0.045, 0.10, frequency, 0.14, "sine")
    return _wav_bytes(buffer)


def sfx_cache_path(name: str) -> Path:
    return cache_dir() / f"sfx-v1-{name}.wav"


def ensure_sfx_file(name: str) -> Path | None:
    path = sfx_cache_path(name)
    if path.exists() and path.stat().st_size > 100:
        return path
    with _SFX_LOCK:
        if path.exists() and path.stat().st_size > 100:
            return path
        try:
            data = _render_sfx(name)
            temporary = path.with_suffix(".tmp")
            temporary.write_bytes(data)
            temporary.replace(path)
        except OSError:
            return None
    return path


def find_player_command() -> list[str] | None:
    candidates = [
        ("paplay", ["paplay"]),
        ("aplay", ["aplay", "-q"]),
        ("ffplay", ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"]),
        ("play", ["play", "-q"]),
    ]
    for name, command in candidates:
        if shutil.which(name):
            return command
    return None


def build_player_command(base: list[str], volume: int, path: Path) -> list[str]:
    player = Path(base[0]).name
    if player == "paplay":
        volume_args = [f"--volume={int(max(0, min(100, volume)) * 655.36)}"]
    elif player == "ffplay":
        volume_args = ["-volume", str(max(0, min(100, volume)))]
    elif player == "play":
        volume_args = ["-v", f"{max(0, min(100, volume)) / 100:.2f}"]
    else:
        volume_args = []
    return [base[0], *volume_args, *base[1:], str(path)]


class MusicPlayer:
    """Фоновое воспроизведение с переключением треков и бесшовным повтором."""

    def __init__(
        self, enabled: bool = True, track: str = "menu", volume: int = 80
    ) -> None:
        self.enabled = enabled
        self.track = track if track in TRACKS else "menu"
        self.volume = max(0, min(100, int(volume)))
        self._process: subprocess.Popen | None = None
        self._thread: threading.Thread | None = None
        self._stopping = False
        self._path: Path | None = None
        self._request = 0
        self._command = self._find_command()

    @staticmethod
    def _find_command() -> list[str] | None:
        candidates = [
            ("paplay", ["paplay"]),
            ("aplay", ["aplay", "-q"]),
            ("ffplay", ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"]),
            ("play", ["play", "-q"]),
        ]
        for name, command in candidates:
            if shutil.which(name):
                return command
        return None

    @property
    def available(self) -> bool:
        return self._command is not None

    @staticmethod
    def _terminate(process: subprocess.Popen | None) -> None:
        if not process or process.poll() is not None:
            return
        try:
            process.terminate()
            process.wait(timeout=1.0)
        except (OSError, subprocess.TimeoutExpired):
            try:
                process.kill()
                process.wait()
            except (OSError, subprocess.TimeoutExpired):
                pass

    def _build_command(self, path: Path) -> list[str]:
        assert self._command is not None
        player = Path(self._command[0]).name
        if player == "paplay":
            volume_args = [f"--volume={int(self.volume * 655.36)}"]
        elif player == "ffplay":
            volume_args = ["-volume", str(self.volume)]
        elif player == "play":
            volume_args = ["-v", f"{self.volume / 100:.2f}"]
        else:
            volume_args = []
        return [self._command[0], *volume_args, *self._command[1:], str(path)]

    def set_volume(self, value: int) -> None:
        value = max(0, min(100, int(value)))
        if value == self.volume:
            return
        self.volume = value
        if not self.enabled or not self.available:
            return
        process = self._process
        self._terminate(process)
        if not (self._thread and self._thread.is_alive()):
            self.start()

    @staticmethod
    def _cached(name: str) -> Path | None:
        path = cache_path(name)
        if path.exists() and path.stat().st_size > 1000:
            return path
        return None

    def _activate(self, name: str, path: Path, request: int) -> None:
        if request != self._request:
            return
        self._path = path
        self._terminate(self._process)
        if not (self._thread and self._thread.is_alive()):
            self.start()

    def _prepare(self, name: str, request: int) -> None:
        path = ensure_track_file(name)
        if not path or request != self._request:
            return
        self._activate(name, path, request)

    def play(self, name: str) -> None:
        """Переключает трек, не блокируя интерфейс генерацией WAV."""
        name = name if name in TRACKS else "world"
        changed = name != self.track
        self.track = name
        self._request += 1
        request = self._request
        if not self.enabled or not self.available:
            return
        if changed:
            cached = self._cached(name)
            if cached is not None:
                self._activate(name, cached, request)
            else:
                threading.Thread(
                    target=self._prepare, args=(name, request), daemon=True
                ).start()
                warm_cache(name)
                return
        if not (self._thread and self._thread.is_alive()):
            if self._path is None:
                cached = self._cached(name)
                if cached is not None:
                    self._activate(name, cached, request)
                else:
                    threading.Thread(
                        target=self._prepare, args=(name, request), daemon=True
                    ).start()
                    warm_cache(name)
                    return
            else:
                self.start()
        warm_cache(self.track)

    def start(self) -> None:
        if not self.enabled or not self.available:
            return
        self._path = ensure_track_file(self.track)
        if not self._path:
            return
        self._stopping = False
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        warm_cache(self.track)

    def _loop(self) -> None:
        assert self._command is not None
        while not self._stopping:
            path = self._path
            if not path:
                return
            command = self._build_command(path)
            try:
                process = subprocess.Popen(
                    command,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL,
                )
                self._process = process
                while (
                    not self._stopping and self._path == path and process.poll() is None
                ):
                    time.sleep(0.1)
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=1.0)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
            except (OSError, ValueError):
                return
            finally:
                self._process = None

    def stop(self) -> None:
        self._request += 1
        self._stopping = True
        self._terminate(self._process)
        thread = self._thread
        if thread and thread.is_alive():
            thread.join(timeout=1.5)
        if thread and not thread.is_alive():
            self._thread = None

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        if self.enabled:
            self.start()
        else:
            self.stop()
        return self.enabled


class SoundPlayer:
    """Короткие 8-битные звуки интерфейса (клики, монеты, ошибки)."""

    def __init__(self, enabled: bool = True, volume: int = 80) -> None:
        self.enabled = enabled
        self.volume = max(0, min(100, int(volume)))
        self._command = find_player_command()

    @property
    def available(self) -> bool:
        return self._command is not None

    def set_volume(self, value: int) -> None:
        self.volume = max(0, min(100, int(value)))

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        return self.enabled

    def play(self, name: str) -> None:
        if not self.enabled or not self.available or self.volume <= 0:
            return
        path = ensure_sfx_file(name)
        if not path:
            return
        command = build_player_command(self._command, self.volume, path)
        threading.Thread(target=self._run, args=(command,), daemon=True).start()

    @staticmethod
    def _run(command: list[str]) -> None:
        try:
            subprocess.run(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                timeout=2,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            pass
