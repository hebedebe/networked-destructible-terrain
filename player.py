import random
import threading
import time

from pygame import Vector2
import pygame
import pygame._sdl2 as sdl2

import projectiles
import tiles
import timer
from constants import *


class Player:

    def __init__(self, position, size):
        self.position = Vector2(position)
        self.velocity = Vector2(0, 0)
        self.size = Vector2(size)
        self.health = PLAYER_DEFAULT_HEALTH
        self.on_ground = False
        self.primary_projectile = projectiles.FIREBALL
        self.secondary_projectile = projectiles.BOULDER
        self.primary_timer = timer.Timer(0.5)
        self.secondary_timer = timer.Timer(0.5)

    def spawn(self, gamedata):
        gamedata.client.encode_and_send(f"networking spawn_player {gamedata.client.id} {self.position.x} {self.position.y}")
        thread = threading.Thread(target=self.update_position_thread, args=(gamedata,))
        thread.daemon = True
        thread.start()

    def update_position_thread(self, gamedata):
        while True:
            player = gamedata.player
            gamedata.client.encode_and_send(f"networking update_player {gamedata.client.id} {player.position.x} {player.position.y}")
            time.sleep(NETWORK_UPDATE_FREQUENCY)

    def update(self, gamedata):
        keys = pygame.key.get_pressed()

        # Apply gravity
        if keys[pygame.K_s]:
            self.velocity.y += PLAYER_SLAM_GRAVITY * pygame.math.clamp(gamedata.delta_time, 0, 0.1)
        else:
            self.velocity.y += PLAYER_DEFAULT_GRAVITY * pygame.math.clamp(gamedata.delta_time, 0, 0.1)

        # Apply velocity
        self.position += self.velocity * gamedata.delta_time

        # self.velocity.x -= self.velocity.x * PLAYER_DRAG * gamedata.delta_time

        self.move(keys[pygame.K_d] - keys[pygame.K_a])

        if keys[pygame.K_w]:
            self.jump()

        if pygame.mouse.get_pressed()[0] and not gamedata.debug_mode and self.primary_timer.ready(gamedata):
            projectile_id = random.randint(-1000000, 1000000)
            projectile_type_index = projectiles.projectile_types.index(self.primary_projectile)
            projectile_x, projectile_y = self.center + self.mouse_direction(gamedata) * 4
            projectile_direction_x, projectile_direction_y = self.mouse_direction(gamedata)
            spawn_projectile_command = f"networking spawn_projectile {gamedata.client.id} {projectile_id} {projectile_type_index} {projectile_x} {projectile_y} {projectile_direction_x} {projectile_direction_y}"
            gamedata.client.encode_and_send(spawn_projectile_command)

        if pygame.mouse.get_pressed()[2] and not gamedata.debug_mode and self.secondary_timer.ready(gamedata):
            projectile_id = random.randint(-1000000, 1000000)
            projectile_type_index = projectiles.projectile_types.index(self.secondary_projectile)
            projectile_x, projectile_y = self.center + self.mouse_direction(gamedata) * 4
            projectile_direction_x, projectile_direction_y = self.mouse_direction(gamedata)
            spawn_projectile_command = f"networking spawn_projectile {gamedata.client.id} {projectile_id} {projectile_type_index} {projectile_x} {projectile_y} {projectile_direction_x} {projectile_direction_y}"
            gamedata.client.encode_and_send(spawn_projectile_command)

        # Collision detection with quads
        self.handle_collision(gamedata.world)

        # gamedata.client.encode_and_send(f"networking update_player_pos {gamedata.client.id} {self.position.x} {self.position.y}")


    @property
    def rect(self):
        return pygame.Rect(self.position, self.size)

    @property
    def center(self):
        return Vector2(self.rect.center)

    def mouse_direction(self, gamedata) -> Vector2:
        mouse_direction_non_normalised = (Vector2(gamedata.mouse_pos) - self.center)
        mouse_direction = mouse_direction_non_normalised.normalize() if mouse_direction_non_normalised.magnitude() != 0 else Vector2()
        return mouse_direction

    def handle_collision(self, world):
        # Check collision with quads
        player_rect = self.rect
        floor_rect = pygame.Rect(player_rect.bottomleft, [player_rect.w, 3])
        if not floor_rect.collidelist(world.findQuadsForCollision(floor_rect, tiles.SOLID)):  # needs to be inverted for some reason
            self.on_ground = True
        for quad in world.findQuadsForCollision(player_rect, tiles.SOLID):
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
                elif abs(dy) > abs(dx):
                    if dy > 0:
                        self.position.y = quad.rect.bottom
                    elif dy < 0:
                        self.position.y = quad.rect.top - self.size.y
                    self.velocity.y = 0

    def jump(self):
        if self.on_ground:
            self.velocity.y = -PLAYER_JUMP_POWER
            self.on_ground = False

    def move(self, direction):
        self.velocity.x = direction * PLAYER_MOVEMENT_SPEED

    def draw(self, gamedata):
        gamedata.assets.get("player").draw(dstrect=self.rect)

        ui_tex: sdl2.Texture = gamedata.assets.get("blank")

        # Draw the mouse direction triangle
        tri_dist = 10
        tri_sizes = (5, 7, 5)

        mouse_direction = self.mouse_direction(gamedata)
        tri_center = self.center + mouse_direction * tri_dist

        point_1 = tri_center + mouse_direction * tri_sizes[1]
        point_2 = tri_center + mouse_direction.rotate(60) * tri_sizes[0]
        point_3 = tri_center + mouse_direction.rotate(-60) * tri_sizes[2]

        ui_tex.draw_triangle(point_1, point_2, point_3)

        # target_pos = gamedata.world.findCollisionPoint(self.center, mouse_direction, tiles.SOLID)
        # gamedata.renderer.draw_line(self.center, target_pos)
