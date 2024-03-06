import pygame
import pygame._sdl2 as sdl2
from pygame import Vector2
from constants import *


class ParticleSystem:
    def __init__(self):
        self.particles: set[Particle, TrailingParticle] = set()
        self.particle_buffer: set[Particle, TrailingParticle] = set()
        self.emitters: set[Emitter] = set()

    def update(self, gamedata):
        dead_particles: set[Particle] = set()
        dead_emitters: set[Emitter] = set()

        ...  # emitter updates here

        for particle in self.particles:
            particle.update(gamedata)
            if particle.kill:
                dead_particles.add(particle)

        for particle in self.particle_buffer:
            self.particles.add(particle)
        self.particle_buffer = set()

        for particle in dead_particles:
            self.particles.remove(particle)

    def draw(self, gamedata):
        for particle in self.particles:
            particle.draw()

    def updateAndDraw(self, gamedata):
        dead_particles: set[Particle] = set()
        dead_emitters: set[Emitter] = set()

        ...  # emitter updates here

        for particle in self.particles:
            particle.update(gamedata)
            particle.draw()
            if particle.kill:
                dead_particles.add(particle)

        for particle in self.particle_buffer:
            self.particles.add(particle)
        self.particle_buffer = set()

        for particle in dead_particles:
            self.particles.remove(particle)


class Particle:
    def __init__(self, texture: sdl2.Texture, position: Vector2 | tuple[int, int], velocity: Vector2 | tuple[int, int] = (0, 0),
                 acceleration: Vector2 = (0, 0), rotation: float = 0, rotation_per_second: float = 0,
                 scale: Vector2 = (1, 1), timescale: float = 1, scale_per_second: Vector2 = (0, 0),
                 texture_rect: pygame.Rect = None, lifetime: float | None = None, drag: float = 0):

        self.position = Vector2(position)
        self.velocity = Vector2(velocity)
        self.acceleration = Vector2(acceleration)
        self.rotation = rotation
        self.rotation_per_second = rotation_per_second
        self.scale = Vector2(scale)
        self.scale_per_second = Vector2(scale_per_second)
        self.texture = texture
        self.texture_rect = texture_rect
        self.lifetime = lifetime
        self.timescale = timescale
        self.drag = drag
        self.active = True
        self.kill = False

    def preMoveUpdate(self, gamedata):
        ...

    def update(self, gamedata):
        if not self.active:
            return

        self.preMoveUpdate(gamedata)

        delta_time = gamedata.delta_time * self.timescale

        self.velocity += (self.acceleration - (self.velocity * self.drag)) * delta_time
        self.position += self.velocity * delta_time

        self.rotation += self.rotation_per_second * delta_time

        self.scale += self.scale_per_second * delta_time

        if self.lifetime is not None:
            self.lifetime -= delta_time
            if self.lifetime <= 0:
                self.kill = True
                return

        if self.scale.x <= 0 or self.scale.y <= 0:
            self.kill = True

    @property
    def getRect(self):
        if self.texture_rect:
            return self.texture_rect
        else:
            return self.texture.get_rect()

    def draw(self):
        rect = self.getRect
        target_rect = self.getRect.scale_by(*self.scale)
        target_rect.center = self.position
        self.texture.draw(srcrect=rect, dstrect=target_rect, angle=self.rotation)


class TrailingParticle(Particle):
    def preMoveUpdate(self, gamedata):
        if TRAILING_PARTICLES:
            gamedata.particle_system.particle_buffer.add(
                Particle(
                    texture=self.texture,
                    scale_per_second=self.scale_per_second*3,
                    scale=self.scale,
                    velocity=self.velocity/2,
                    position=self.position
                )
            )


class Emitter:
    def __init__(self, particle_delay):
        self.particle_delay = particle_delay
        self.particle_timer = 0
