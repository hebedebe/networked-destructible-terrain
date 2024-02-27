import pygame
from pygame import Vector2
import pygame._sdl2 as sdl2
from dataclasses import dataclass

import tiles
from world_utils import explosion


@dataclass
class ProjectileProperties:
    speed: int
    radius: int
    explosion_radius: int
    damage: float
    texture_name: str
    gravity: Vector2


class Projectile:
    def __init__(self, properties: ProjectileProperties, pos: Vector2, direction: Vector2):
        self.properties: ProjectileProperties = properties
        self.pos = pos
        self.vel = direction * self.properties.speed
        self.kill = False

    @property
    def rect(self) -> pygame.Rect:
        rect = pygame.Rect(0, 0, self.properties.radius*2, self.properties.radius*2)
        rect.center = self.pos
        return rect

    def update(self, gamedata):
        self.vel += self.properties.gravity * gamedata.delta_time
        self.pos += self.vel * gamedata.delta_time

        rect = self.rect

        if gamedata.world.findQuadsForCollision(rect, tiles.SOLID):
            explosion(gamedata, self.pos, self.properties.explosion_radius)
            self.kill = True

    def draw(self, gamedata):
        gamedata.assets.get(self.properties.texture_name).draw(dstrect=self.rect)


FIREBALL = ProjectileProperties(200, 3, 10, 1, "particle", Vector2(0, 300))
