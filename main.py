import math
import os
import random
import time
import pickle
from importlib import import_module

from pygame import Vector2
import pygame
from pygame._sdl2 import Window, Renderer, Texture

import networking.client
import particles
import sdl2_utils
from constants import *
from quadtree import Quad
import tiles
from assetloader import Assets
import physics
from player import Player
from world_utils import fill_circle, _fill_circle, replace_circle, _replace_circle, perlin_replace, holes_terrain_generation, noise_terrain_generation, noise_hole_terrain_generation, clear_small_quads


class GameData:
    def __init__(self, renderer, delta_time, timescale, world, screensize, mouse_pos, assets, players):
        self.renderer: Renderer = renderer
        self.delta_time: float = delta_time
        self.timescale: float = timescale
        self.world: Quad = world
        self.quads: list[Quad] = []
        self.screensize: pygame.Rect = screensize
        self.mouse_pos: tuple[int, int] = mouse_pos
        self.projectiles: list = []
        self.assets: Assets = assets
        self.players = []
        self.physics_objects: list = []
        self.debug_mode = False
        self.visualise_quads = False
        self.particle_system: particles.ParticleSystem = particles.ParticleSystem()
        if NETWORKED:
            self.client = networking.client.Client("127.0.0.1", 5678)
            self.client.connect()
            self.client.init_recv()


def main():
    print()
    print("Pygame init: ", pygame.init())
    print()
    pygame.print_debug_info()

    os.environ['SDL_RENDER_SCALE_QUALITY'] = RENDER_FILTER

    window = Window("Slime", size=WINDOW_RESOLUTION)
    renderer = Renderer(window, vsync=False)

    buffer = Texture(renderer, RENDER_RESOLUTION, target=True)
    buffer.blend_mode = 0
    screensize = buffer.get_rect()

    clock = pygame.time.Clock()

    MERGE_QUADS = pygame.event.custom_type()
    pygame.time.set_timer(MERGE_QUADS, MERGE_FREQUENCY)

    player = Player(Vector2(100, 100), Vector2(5, 10))

    gamedata = GameData(
        renderer,
        0,
        1,
        Quad((0, 0), screensize.size, tiles.AIR, int(math.log(screensize.width, 2))),
        screensize,
        Vector2(),
        Assets(renderer),
        [player]
    )

    # holes_terrain_generation(gamedata.world, screensize)
    # noise_terrain_generation(gamedata.world, screensize, random.randint(-1000, 1000))
    # noise_hole_terrain_generation(gamedata.world, screensize, random.randint(-1000, 1000))

    running = True
    while running:
        renderer.target = buffer

        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False
            if event.type == MERGE_QUADS:
                if DO_BACKGROUND_MERGE:
                    gamedata.world.mergeInBackground()
            if event.type == pygame.KEYDOWN:
                if gamedata.debug_mode:
                    if event.key == pygame.K_F1:
                        player = Player(gamedata.mouse_pos, Vector2(5, 10))
                        print(f"Respawned player at {gamedata.mouse_pos}")
                    if event.key == pygame.K_F2:
                        size = [10, 10]
                        pos = gamedata.mouse_pos
                        gamedata.physics_objects.append(
                            physics.RigidBody(
                                pos,
                                size
                            )
                        )
                        print(f"Spawned physics object of size {size} at {pos}")
                    if event.key == pygame.K_F3:
                        noise_hole_terrain_generation(gamedata.world, screensize, random.randint(-1000, 1000))
                    if event.key == pygame.K_F4:
                        gamedata.world.children = None
                        gamedata.world.tile_type = tiles.AIR
                        gamedata.world.setDirty()
                        print("Cleared world")
                    if event.key == pygame.K_F5:
                        print("Reloading assets")
                        gamedata.assets = Assets(renderer)
                    if event.key == pygame.K_F6:
                        print("Finding highest quad depth")
                        highest_depth = 0
                        for quad in gamedata.quads:
                            if quad.depth > highest_depth:
                                highest_depth = quad.depth
                        clear_small_quads(gamedata.world, highest_depth)
                        print(f"Cleared quads of depth {highest_depth}")
                    if event.key == pygame.K_F7:
                        gamedata.visualise_quads = not gamedata.visualise_quads
                        print(f"Toggled visualise quads to {gamedata.visualise_quads}")
                    if event.key == pygame.K_F8:
                        gamedata.particle_system.particles.add(
                            particles.Particle(
                                gamedata.assets.get("particle"),
                                gamedata.mouse_pos,
                                scale_per_second=Vector2(-0.5, -0.5),
                                rotation_per_second=90
                            )
                        )
                        print(f"Spawned particle at {gamedata.mouse_pos}")
                    if event.key == pygame.K_F9:
                        print("Pickling world...")
                        with open("world.pickle", "wb") as file:
                            pickle.dump(gamedata.world, file)
                        print("Pickled world to 'world.pickle'")
                if event.key == pygame.K_BACKQUOTE:
                    gamedata.debug_mode = not gamedata.debug_mode
                    print(f"Debug mode: {gamedata.debug_mode}")

        # Normalise mouse position to the buffer
        gamedata.mouse_pos = Vector2(pygame.mouse.get_pos()).elementwise() * (
                Vector2(RENDER_RESOLUTION).elementwise() / Vector2(WINDOW_RESOLUTION).elementwise())
        gamedata.mouse_pos = [int(gamedata.mouse_pos.x), int(gamedata.mouse_pos.y)]

        # Draw using the mouse if debug mode is enabled
        if gamedata.debug_mode:
            if pygame.mouse.get_pressed()[0]:
                fill_circle(gamedata.world, gamedata.mouse_pos, tiles.DIRT, 20)
            if pygame.mouse.get_pressed()[1]:
                fill_circle(gamedata.world, gamedata.mouse_pos, tiles.STONE, 20)
            if pygame.mouse.get_pressed()[2]:
                fill_circle(gamedata.world, gamedata.mouse_pos, tiles.AIR, 20)

        # Process network events
        for data in gamedata.client.buffer:
            process_network_command(gamedata, data)

        merge_time = "N/A "
        if not DO_BACKGROUND_MERGE:
            start_merge_time = time.time_ns()
            gamedata.world.fastMergeChildren()
            end_merge_time = time.time_ns()
            merge_time = (end_merge_time - start_merge_time) / 1000000

        # Clear the screen/buffer
        renderer.draw_color = CLEAR_COLOUR
        renderer.clear()
        renderer.draw_color = (255, 255, 255, 255)

        # Draw the background
        gamedata.assets.get("stone_background").draw()

        # Get all solid quads and draw them
        gamedata.quads = gamedata.world.getAllQuads(tiles.SOLID)
        draw_time_start = time.time_ns()
        for quad in gamedata.quads:
            quad.draw(gamedata)
            if gamedata.visualise_quads:
                sdl2_utils.draw_rect(renderer, quad.rect, (255, 255, 255, 255))

        draw_time_end = time.time_ns()
        draw_time = (draw_time_end - draw_time_start) / 1000000

        # Update and draw physics objects
        physics_start_time = time.time_ns()
        killed_objects = []
        for obj in gamedata.physics_objects:
            obj.update(gamedata)
            if obj.kill:
                killed_objects.append(obj)
                continue
            gamedata.assets.get("player").draw(dstrect=obj.rect)
        for obj in killed_objects:
            gamedata.physics_objects.remove(obj)
            print("Killed physics object (Out of bounds)")
        physics_end_time = time.time_ns()
        physics_time = (physics_end_time - physics_start_time) / 1000000

        killed_projectiles = []
        for projectile in gamedata.projectiles:
            projectile.update(gamedata)
            if projectile.kill:
                killed_projectiles.append(projectile)
                continue
            projectile.draw(gamedata)
        for projectile in killed_projectiles:
            gamedata.projectiles.remove(projectile)

        # Update and draw player
        player.update(gamedata)
        player.draw(gamedata)

        # Update and draw particles
        gamedata.particle_system.updateAndDraw(gamedata)

        # Refresh the window
        renderer.target = None
        buffer.draw()
        renderer.present()

        frame_time = clock.tick(FPS)
        gamedata.delta_time = frame_time / 1000 * gamedata.timescale

        window.title = f"Filled quads: {len(gamedata.quads)} | FPS: " + str(
            round(clock.get_fps(), 2)) + (f" | frame ms: {frame_time}"
                                          f" | delta: {gamedata.delta_time}"
                                          f" | merge time: {round(merge_time, 2)}ms"
                                          f" | draw time: {round(draw_time, 2)}ms | debug: {gamedata.debug_mode}")
    pygame.quit()


def process_network_command(gamedata, command):
    command = command.split()
    module = import_module(command[0])
    func_name = command[1]
    function = getattr(module, func_name)
    args = command[2:]
    function(gamedata, *args)


if __name__ == '__main__':
    main()
