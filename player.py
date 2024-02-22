from pygame import Vector2
import pygame
from constants import *

class Player:
    def __init__(self, position, size):
        self.position = Vector2(position)
        self.velocity = Vector2(0, 0)
        self.size = Vector2(size)
        self.on_ground = False

    def update(self, delta_time, quads):
        # Apply gravity
        self.velocity.y += GRAVITY * delta_time

        # Apply velocity
        self.position += self.velocity * delta_time

        keys = pygame.key.get_pressed()
        self.move(keys[pygame.K_d] - keys[pygame.K_a])

        if keys[pygame.K_w]:
            self.jump()

        # Collision detection with quads
        self.handle_collision(quads)

    def handle_collision(self, quads):
        # Check collision with quads
        player_rect = pygame.Rect(self.position, self.size)
        floor_rect = pygame.Rect(player_rect.bottomleft, [player_rect.w, 3])
        for quad in quads:
            if floor_rect.colliderect(quad.rect):
                self.on_ground = True
            if player_rect.colliderect(quad.rect):
                # Determine the direction of the collision
                dx = (player_rect.centerx - quad.rect.centerx) / max(player_rect.width, quad.rect.width)
                dy = (player_rect.centery - quad.rect.centery) / max(player_rect.height, quad.rect.height)
                # Resolve collision based on the direction
                if abs(dx) > abs(dy):
                    if dx > 0:
                        self.position.x = quad.rect.right
                    elif dx < 0:
                        self.position.x = quad.rect.left - self.size.x
                    self.velocity.x = 0
                else:
                    if dy > 0:
                        self.position.y = quad.rect.bottom
                    else:
                        self.position.y = quad.rect.top - self.size.y
                    self.velocity.y = 0

    def jump(self):
        if self.on_ground:
            self.velocity.y = -JUMP_VELOCITY
            self.on_ground = False

    def move(self, direction):
        self.velocity.x = direction * MOVEMENT_SPEED