import pygame
from pygame import Vector2
import math

import tiles
from constants import *


class RigidBody:
    def __init__(self, pos, size):
        self.rect = pygame.Rect(pos, size)
        self.velocity = Vector2()
        self.kill = False

    def update(self, gamedata):
        self.velocity.y += 981 * gamedata.delta_time

        # Update position based on velocity
        new_rect = self.rect.copy()
        new_rect.x += self.velocity.x * gamedata.delta_time
        new_rect.y += self.velocity.y * gamedata.delta_time

        # Check for collisions with tiles
        if not new_rect.colliderect(gamedata.world.rect):
            self.kill = True
            return

        for quad in gamedata.world.findQuadsForCollision(new_rect, tiles.SOLID, gamedata.world.max_depth):
            if new_rect.colliderect(quad.rect):
                self.handle_collision(quad)

        # If no collisions, update position
        self.rect = new_rect

    def handle_collision(self, quad):
        # Separate out collision resolution
        new_rect = self.rect.copy()
        new_rect.x -= self.velocity.x
        new_rect.y -= self.velocity.y

        # Resolve collision by adjusting position
        if new_rect.colliderect(quad.rect):
            if self.velocity.x > 0:
                new_rect.right = quad.rect.left
            elif self.velocity.x < 0:
                new_rect.left = quad.rect.right

            if self.velocity.y > 0:
                new_rect.bottom = quad.rect.top
            elif self.velocity.y < 0:
                new_rect.top = quad.rect.bottom

        # Update object's position and velocity
        self.rect = new_rect
        self.velocity = Vector2()
