import pygame
from pygame import Vector2
import pygame._sdl2 as sdl2
from dataclasses import dataclass

import tiles
from world_utils import explosion


@dataclass
class ProjectileContainer:
    speed: int
    gravity: Vector2
    radius: int
    explosion_radius: int
    damage: float
    texture_name: str


class Projectile:
    def __init__(self, properties: ProjectileContainer, pos: Vector2, vel: Vector2):
        self.properties: ProjectileContainer = properties
        self.pos = pos
        self.vel = vel
        self.kill = False

    @property
    def rect(self) -> pygame.Rect:
        rect = pygame.Rect(0, 0, self.properties.radius*2, self.properties.radius*2)
        rect.center = self.pos
        return rect

    def update(self, gamedata):
        rect = self.rect

        if gamedata.world.getQuadsForCollision(rect, tiles.SOLID):
            explosion(gamedata.world, self.pos, self.properties.explosion_radius)
            self.kill = True

    def draw(self, gamedata):
        gamedata.assets.get(self.properties.texture_name).draw(dstrect=self.rect)


