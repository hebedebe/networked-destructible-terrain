import pygame._sdl2 as sdl2
from enum import Enum, auto


class Material(Enum):
    AIR = auto()
    DIRT = auto()
    STONE = auto()


class Tile:
    def __init__(self, material):
        self.material = material
        self.path = self.material.name.lower()


AIR = Tile(Material.AIR)
DIRT = Tile(Material.DIRT)
STONE = Tile(Material.STONE)
