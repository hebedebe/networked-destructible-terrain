import noise
import math
import pygame
import os
from pygame import Vector2
from pygame._sdl2 import Window, Renderer, Texture, Image
from tqdm import tqdm
import threading

from constants import *
from quadtree import Quad
import tiles
from assetloader import Assets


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

    for x in tqdm(range(screensize.width)):
        for y in range(screensize.height):
            noise_val = noise.snoise2(x * FREQUENCY[0], y * FREQUENCY[1])
            noise_val += (y/screensize.height)**2 - 0.5
            if noise_val > 0.2:
                world.insert((x, y), tiles.STONE)
            elif noise_val > -0.1:
                world.insert((x, y), tiles.DIRT)
    world.tryMergeChildren()

    MERGE_QUADS = pygame.event.custom_type()
    pygame.time.set_timer(MERGE_QUADS, 100)

    running = True
    while running:
        renderer.target = buffer
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False
            if event.type == MERGE_QUADS:
                world.mergeInBackground()

        mouse_pos = Vector2(pygame.mouse.get_pos()).elementwise() * (
                    Vector2(RENDER_RESOLUTION).elementwise() / Vector2(WINDOW_RESOLUTION).elementwise())
        mouse_pos = [int(mouse_pos.x), int(mouse_pos.y)]

        if pygame.mouse.get_pressed()[0]:
            fill_circle(world, mouse_pos, tiles.DIRT, 10)  # Adjust radius as needed
        if pygame.mouse.get_pressed()[1]:
            fill_circle(world, mouse_pos, tiles.STONE, 10)  # Adjust radius as needed
        elif pygame.mouse.get_pressed()[2]:
            fill_circle(world, mouse_pos, tiles.AIR, 10)  # Adjust radius as needed

        renderer.draw_color = CLEAR_COLOUR
        renderer.clear()

        quads = world.getAllQuads([tiles.DIRT, tiles.STONE])
        for quad in quads:
            if quad.tile_type == tiles.DIRT:
                quad.draw(assets.get(tiles.DIRT.path))
            elif quad.tile_type == tiles.STONE:
                quad.draw(assets.get(tiles.STONE.path))

        renderer.target = None
        buffer.draw()
        renderer.present()

        delta_time = clock.tick(FPS) / 1000
        window.title = f"Filled quads: {len(quads)} | FPS: " + str(round(clock.get_fps(), 5))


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
