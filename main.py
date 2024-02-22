import noise
import math
import pygame
import os
from pygame import Vector2
import pygame._sdl2 as sdl2
from pygame._sdl2 import Window, Renderer, Texture, Image
from tqdm import tqdm
import threading
import random

from constants import *
from quadtree import Quad
import tiles
from assetloader import Assets
from player import Player


def noise_terrain_generation(world, screensize):
    for x in tqdm(range(screensize.width)):
        for y in range(screensize.height):
            noise_val = noise.snoise2(x * FREQUENCY[0], y * FREQUENCY[1])
            noise_val += (y/screensize.height)**2 - 0.5
            if noise_val > 0.2:
                world.insert((x, y), tiles.STONE)
            elif noise_val > -0.1:
                world.insert((x, y), tiles.DIRT)
    world.tryMergeChildren()


def holes_terrain_generation(world: Quad, screensize):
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
        fill_circle(world, hole[0], tiles.AIR, hole[1]-4)


def clear_small_quads(world: Quad, kill_depth):
    quads = world.getAllQuads()
    for quad in quads:
        if quad.depth >= kill_depth:
            quad.tile_type = None
            quad.children = None
    world.mergeInBackground()


def main():
    pygame.init()
    os.environ['SDL_RENDER_SCALE_QUALITY'] = RENDER_FILTER

    fullscreen = False

    window = Window("Slime", size=WINDOW_RESOLUTION)
    renderer = Renderer(window, vsync=False)

    buffer = Texture(renderer, RENDER_RESOLUTION, target=True)
    buffer.blend_mode = 0
    screensize = buffer.get_rect()

    if fullscreen:
        window.set_fullscreen(True)

    assets = Assets(renderer)

    clock = pygame.time.Clock()
    delta_time = 0
    time_scale = 0

    depth = int(math.log(screensize.width, 2))
    world = Quad((0, 0), screensize.size, tiles.AIR, depth)

    # noise_terrain_generation(world, screensize)
    holes_terrain_generation(world, screensize)
    # clear_small_quads(world, depth)

    MERGE_QUADS = pygame.event.custom_type()
    pygame.time.set_timer(MERGE_QUADS, 100)

    player = Player([50, 50], [5, 10])

    mouse_pos = Vector2()

    running = True
    while running:
        renderer.target = buffer
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False
            if event.type == MERGE_QUADS:
                world.mergeInBackground()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    player.velocity = Vector2()
                    player.position = mouse_pos

        mouse_pos = Vector2(pygame.mouse.get_pos()).elementwise() * (
                    Vector2(RENDER_RESOLUTION).elementwise() / Vector2(WINDOW_RESOLUTION).elementwise())
        mouse_pos = [int(mouse_pos.x), int(mouse_pos.y)]

        # if pygame.mouse.get_pressed()[0]:
        #     fill_circle(world, mouse_pos, tiles.DIRT, 10)  # Adjust radius as needed
        # if pygame.mouse.get_pressed()[1]:
        #     fill_circle(world, mouse_pos, tiles.STONE, 10)  # Adjust radius as needed
        if pygame.mouse.get_pressed()[2]:
            fill_circle(world, mouse_pos, tiles.AIR, 10)  # Adjust radius as needed

        renderer.draw_color = CLEAR_COLOUR
        renderer.clear()

        quads = world.getAllQuads([tiles.DIRT, tiles.STONE])
        for quad in quads:
            if quad.tile_type == tiles.DIRT:
                quad.draw(assets.get(tiles.DIRT.path))
            elif quad.tile_type == tiles.STONE:
                quad.draw(assets.get(tiles.STONE.path))

        player.update(delta_time, quads)
        dstrect = pygame.Rect(player.position, player.size)
        assets.get("player").draw_quad(dstrect.topleft, dstrect.topright, dstrect.bottomright, dstrect.bottomleft)

        renderer.target = None
        buffer.draw()
        renderer.present()

        delta_time = clock.tick(FPS) / 1000
        window.title = f"Filled quads: {len(quads)} | mouse position: {mouse_pos} | FPS: " + str(round(clock.get_fps(), 5))


def fill_circle(world, center, tile_type, radius):  # threading gives a marginal performance boost
    fill_thread = threading.Thread(target=_fill_circle, args=(world, center, tile_type, radius))
    fill_thread.start()


def _fill_circle(world, center, tile_type, radius):
    for x in range(center[0] - radius, center[0] + radius + 1):
        for y in range(center[1] - radius, center[1] + radius + 1):
            if (x - center[0]) ** 2 + (y - center[1]) ** 2 <= radius ** 2:
                world.insert((x, y), tile_type)


if __name__ == '__main__':
    main()
