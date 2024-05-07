import pygame
from pygame import Vector2
from dataclasses import dataclass
import random
from typing import Callable

import networking
import particles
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
    init_funcs: list[Callable]
    update_funcs: list[Callable]
    impact_funcs: list[Callable]


class Projectile:
    def __init__(self, properties: ProjectileProperties, id: str, client_id: int, pos: Vector2, direction: Vector2, gamedata):
        self.properties: ProjectileProperties = properties
        self.id = id
        self.client_id = client_id
        self.pos = Vector2(pos)
        self.vel = Vector2(direction) * self.properties.speed
        self.kill = False
        for func in properties.init_funcs:
            func(gamedata, self)

    @property
    def rect(self) -> pygame.Rect:
        rect = pygame.Rect(0, 0, self.properties.radius * 2, self.properties.radius * 2)
        rect.center = self.pos
        return rect

    def update(self, gamedata):
        self.vel += self.properties.gravity * gamedata.delta_time
        self.pos += self.vel * gamedata.delta_time

        rect = self.rect

        for func in self.properties.update_funcs:
            func(gamedata, self)

        if not gamedata.world.rect.colliderect(rect):
            self.kill = True
            return

        if gamedata.world.findQuadsForCollision(rect, tiles.SOLID):
            self.execute_impact_funcs(gamedata)

    def execute_impact_funcs(self, gamedata):
        for func in self.properties.impact_funcs:
            func(gamedata, self)

    def draw(self, gamedata):
        gamedata.assets.get(self.properties.texture_name).draw(dstrect=self.rect)


def kill_on_impact(gamedata, projectile):
    projectile_client_id = gamedata.projectile_ids[projectile]
    networking.kill_projectile(gamedata, projectile.id)
    if projectile_client_id != gamedata.client.id:
        return
    command = f"networking kill_projectile {projectile.id}"
    gamedata.client.encode_and_send(command)
    # for func in projectile.properties.impact_funcs:
    #     func(gamedata, projectile)
    # projectile.kill = True


def explode_on_impact(gamedata, projectile):
    if projectile.client_id != gamedata.client.id:
        return
    command = f"networking explosion {int(projectile.pos.x)} {int(projectile.pos.y)} {projectile.properties.explosion_radius}"
    gamedata.client.encode_and_send(command)
    # explosion(gamedata, projectile.pos, projectile.properties.explosion_radius)


def reset_velocity_on_impact(gamedata, projectile):
    projectile.vel = Vector2()

def damage_on_impact(gamedata, projectile):
    if projectile.client_id == gamedata.client.id:
        return
    collision_circle = pygame.geometry.Circle(projectile.pos, projectile.properties.radius)
    if collision_circle.colliderect(gamedata.player.rect):
        gamedata.client.encode_and_send(f"networking damage_player {gamedata.client.id} {projectile.properties.damage}")
        gamedata.client.encode_and_send(f"networking remote_kill_projectile {projectile.id}")
        projectile.execute_impact_funcs(gamedata)

def fire_trail(gamedata, projectile):
    gamedata.particle_system.particles.add(
        particles.Particle(
            gamedata.assets.get("flame_particle_" + str(random.randint(1, 3))),
            projectile.pos,
            Vector2(random.randint(-10, 10), random.randint(-10, 10)),
            scale_per_second=Vector2(-3, -3),
            drag=0.2
        )
    )


projectile_types = [
    FIREBALL := ProjectileProperties(200, 3, 10, 2, "flame_particle_1", Vector2(0, 300), [], [fire_trail, damage_on_impact],
                                     [explode_on_impact, kill_on_impact]),
    BOULDER := ProjectileProperties(20, 10, 0, 2, "player", Vector2(0, 600), [], [], [reset_velocity_on_impact])
]
