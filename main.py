import math
import os
import random
import threading
import time
import pickle

from pygame import Vector2
import pygame
from pygame._sdl2 import Window, Renderer, Texture
import noise
from tqdm import tqdm

import particles
import sdl2_utils
from constants import *
from quadtree import Quad
import tiles
from assetloader import Assets
import physics
from player import Player


class GameData:
    def __init__(self, renderer, delta_time, timescale, world, screensize, mouse_pos, assets):
        self.renderer: Renderer = renderer
        self.delta_time: float = delta_time
        self.timescale: float = timescale
        self.world: Quad = world
        self.quads: list[Quad] = []
        self.screensize: pygame.Rect = screensize
        self.mouse_pos: tuple[int, int] = mouse_pos
        self.projectiles: list = []
        self.assets: Assets = assets
        self.physics_objects: list = []
        self.debug_mode = False
        self.visualise_quads = False
        self.particle_system = particles.ParticleSystem()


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

    gamedata = GameData(
        renderer,
        0,
        1,
        Quad((0, 0), screensize.size, tiles.AIR, int(math.log(screensize.width, 2))),
        screensize,
        Vector2(),
        Assets(renderer)
    )

    player = Player(Vector2(100, 100), Vector2(5, 10))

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
        gamedata.delta_time = frame_time / 1000

        window.title = f"Filled quads: {len(gamedata.quads)} | FPS: " + str(
            round(clock.get_fps(), 2)) + (f" | frame ms: {frame_time}"
                                          f" | merge time: {round(merge_time, 2)}ms"
                                          f" | draw time: {round(draw_time, 2)}ms | debug: {gamedata.debug_mode}")
    pygame.quit()



def noise_hole_terrain_generation(world, screensize, seed):
    print("Generating terrain...")
    world.tile_type = tiles.AIR
    world.children = None
    print("Emptied world contents")
    print("Noise pass")
    noise_terrain_generation(world, screensize, seed)

    print("Hole pass 1:")
    min_hole_size = 10
    max_hole_size = 30
    holes = []

    for i in tqdm(range(10)):
        pos = [random.randint(0, screensize.width), random.randint(0, screensize.height)]
        size = random.randint(min_hole_size, max_hole_size)
        holes.append([pos, size])

    print("Hole pass 2:")
    for hole in tqdm(holes):
        replace_circle(world, hole[0], tiles.DIRT, tiles.STONE, hole[1])

    print("Hole pass 3:")
    for hole in tqdm(holes):
        fill_circle(world, hole[0], tiles.AIR, hole[1] - 4)

    print("Detail pass:")
    # perlin_replace(world, screensize, seed*2, tiles.DEATHSTONE, tiles.DIRT, 0.4, 0.02)
    perlin_replace(world, screensize, seed * 3, tiles.URANIUM, tiles.STONE, 0.4, 0.02)


def noise_terrain_generation(world, screensize, seed):
    print("Generating noise terrain...")
    for x in tqdm(range(screensize.width)):
        for y in tqdm(range(screensize.height), leave=False):
            noise_val = noise.snoise2(x * FREQUENCY[0] + seed, y * FREQUENCY[1] + seed)
            noise_val += (y / screensize.height) ** 2 - 0.2
            if noise_val > 0.2:
                world.insert((x, y), tiles.STONE)
            elif noise_val > -0.1:
                world.insert((x, y), tiles.DIRT)
    world.tryMergeChildren()


def holes_terrain_generation(world: Quad, screensize):
    world.children = None
    world.tile_type = tiles.STONE
    min_hole_size = 10
    max_hole_size = 40
    holes = []

    for i in range(30):
        pos = [random.randint(0, screensize.width), random.randint(0, screensize.height)]
        size = random.randint(min_hole_size, max_hole_size)
        holes.append([pos, size])

    for hole in holes:
        fill_circle(world, hole[0], tiles.DIRT, hole[1])

    for hole in holes:
        fill_circle(world, hole[0], tiles.AIR, hole[1] - 4)


def clear_small_quads(world: Quad, kill_depth):
    quads = world.getAllQuads()
    for quad in quads:
        if quad.depth >= kill_depth:
            quad.tile_type = None
            quad.children = None
    world.setDirty()
    world.mergeInBackground()


def explosion(world, center, radius):
    _fill_circle(world, center, tiles.AIR, radius)


def fill_circle(world, center, tile_type, radius):
    if DO_THREADED_INSERT:
        fill_thread = threading.Thread(target=_fill_circle, args=(world, center, tile_type, radius))
        fill_thread.start()
    else:
        _fill_circle(world, center, tile_type, radius)


def _fill_circle(world, center, tile_type, radius):
    for x in range(center[0] - radius, center[0] + radius + 1):
        for y in range(center[1] - radius, center[1] + radius + 1):
            if (x - center[0]) ** 2 + (y - center[1]) ** 2 <= radius ** 2:
                world.insert((x, y), tile_type)


def replace_circle(world, center, tile_type, replace_type, radius):
    if DO_THREADED_INSERT:
        replace_thread = threading.Thread(target=_replace_circle, args=(world, center, tile_type, replace_type, radius))
        replace_thread.start()
    else:
        _replace_circle(world, center, tile_type, replace_type, radius)


def _replace_circle(world, center, tile_type, replace_type, radius):
    for x in range(center[0] - radius, center[0] + radius + 1):
        for y in range(center[1] - radius, center[1] + radius + 1):
            if (x - center[0]) ** 2 + (y - center[1]) ** 2 <= radius ** 2:
                if world.queryType((x, y)) == replace_type:
                    world.insert((x, y), tile_type)


def perlin_replace(world, screensize, seed, tile_type, replaced_tile_type, threshold=0, frequency=0.01):
    for x in tqdm(range(screensize.width)):
        for y in range(screensize.height):
            if world.queryType((x, y)) != replaced_tile_type:
                continue
            noise_val = noise.snoise2(x * frequency + seed, y * frequency + seed)
            if noise_val > threshold:
                world.insert((x, y), tile_type)
    world.tryMergeChildren()


if __name__ == '__main__':
    main()
