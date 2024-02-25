import pygame
import pygame._sdl2 as sdl2
from pygame import Vector2


class ParticleSystem:
    def __init__(self):
        self.particles: set[Particle] = set()
        self.emitters: set[Emitter] = set()

    def update(self, gamedata):
        dead_particles: set[Particle] = set()
        dead_emitters: set[Emitter] = set()

        ...  # emitter updates here

        for particle in self.particles:
            particle.update(gamedata)
            if particle.kill:
                dead_particles.add(particle)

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

        for particle in dead_particles:
            self.particles.remove(particle)


class Particle:
    def __init__(self, texture: sdl2.Texture, position: Vector2, velocity: Vector2 = Vector2(),
                 acceleration: Vector2 = Vector2(), rotation: float = 0, rotation_per_second: float = 0,
                 scale: Vector2 = Vector2(), timescale: float = 1, scale_per_second: Vector2 = Vector2(),
                 texture_rect: pygame.Rect = None, lifetime: float = float('inf')):

        self.position = Vector2(position)
        self.velocity = Vector2(velocity)
        self.acceleration = Vector2(acceleration)
        self.rotation = rotation
        self.rotation_per_second = rotation_per_second
        self.scale = scale
        self.scale_per_second = scale_per_second
        self.texture = texture
        self.texture_rect = texture_rect
        self.lifetime = lifetime
        self.timescale = timescale
        self.active = True
        self.kill = True

    def update(self, gamedata):
        if not self.active:
            return

        delta_time = gamedata.delta_time * self.timescale

        self.velocity += self.acceleration * delta_time
        self.position += self.velocity * delta_time

        self.rotation += self.rotation_per_second * delta_time

        self.scale += self.scale_per_second * delta_time

        self.lifetime -= delta_time

        if self.lifetime <= 0 or self.scale <= 0:
            self.kill = True

    @property
    def getRect(self):
        if self.texture_rect:
            return self.texture_rect
        else:
            return self.texture.get_rect()

    def draw(self):
        rect = self.getRect
        self.texture.draw(srcrect=rect, dstrect=rect.move(*self.position).scale_by(*self.scale), angle=self.rotation)


class Emitter:
    def __init__(self, particle_delay):
        self.particle_delay = particle_delay
        self.particle_timer = 0
