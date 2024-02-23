import math
import os
import random
import threading
from pygame import Vector2
import pygame
from pygame._sdl2 import Window, Renderer, Texture
from pygame._sdl2 import sdl2
# from tqdm import tqdm

# import noise

import sdl2_utils
import softbody
from constants import *
from quadtree import Quad
import tiles
from assetloader import Assets


class GameData:
    def __init__(self, delta_time, timescale, world, quads, screensize, mouse_pos, projectiles, assets):
        self.delta_time: float = delta_time
        self.timescale: float = timescale
        self.world: Quad = world
        self.quads: list[Quad] = quads
        self.screensize: pygame.Rect = screensize
        self.mouse_pos: tuple[int, int] = mouse_pos
        self.projectiles: list = projectiles
        self.assets: Assets = assets


class Player:
    def __init__(self, pos):
        self.softbody = ...

    def update(self, gamedata):
        self.softbody.updatePhysics([quad.rect for quad in gamedata.quads])

    def draw(self, gamedata):
        point_list = self.softbody.pointList()
        avg_pos = Vector2()
        for point in point_list:
            avg_pos += point
        avg_pos /= len(point_list)

        texture: Texture = gamedata.assets.get("player")
        for i, point in enumerate(point_list):
            texture.draw_triangle(avg_pos, point, point_list[i - 1])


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

    clock = pygame.time.Clock()
    delta_time = 0

    MERGE_QUADS = pygame.event.custom_type()
    pygame.time.set_timer(MERGE_QUADS, 100)

    points = []

    gamedata = GameData(
        0,
        1,
        Quad((0, 0), screensize.size, tiles.AIR, int(math.log(screensize.width, 2))),
        [],
        screensize,
        Vector2(),
        [],
        Assets(renderer)
    )

    holes_terrain_generation(gamedata.world, screensize)

    # player = Player(Vector2(150, 150))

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
                else:
                    gamedata.world.tryMergeChildren()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F5:
                    gamedata.assets = Assets(renderer)
                if event.key == pygame.K_RETURN:
                    # points = gamedata.world.getPolygon([tiles.DIRT])
                    points = gamedata.world.findEdgeVertices(tiles.STONE)
                if event.key == pygame.K_RSHIFT:
                    holes_terrain_generation(gamedata.world, gamedata.screensize)
                if event.key == pygame.K_BACKSPACE:
                    gamedata.world.children = None
                    gamedata.world.tile_type = tiles.AIR
                if event.key == pygame.K_SPACE:
                    highest_depth = 0
                    for quad in gamedata.quads:
                        if quad.depth > highest_depth:
                            highest_depth = quad.depth
                    clear_small_quads(gamedata.world, highest_depth)

        gamedata.mouse_pos = Vector2(pygame.mouse.get_pos()).elementwise() * (
                Vector2(RENDER_RESOLUTION).elementwise() / Vector2(WINDOW_RESOLUTION).elementwise())
        gamedata.mouse_pos = [int(gamedata.mouse_pos.x), int(gamedata.mouse_pos.y)]

        if pygame.mouse.get_pressed()[0]:
            fill_circle(gamedata.world, gamedata.mouse_pos, tiles.DIRT, 20)
        if pygame.mouse.get_pressed()[1]:
            fill_circle(gamedata.world, gamedata.mouse_pos, tiles.STONE, 20)
        if pygame.mouse.get_pressed()[2]:
            fill_circle(gamedata.world, gamedata.mouse_pos, tiles.AIR, 20)

        renderer.draw_color = CLEAR_COLOUR
        renderer.clear()

        renderer.draw_color = (255, 255, 255, 255)

        gamedata.assets.get("stone_background").draw()

        gamedata.quads = gamedata.world.getAllQuads([tiles.DIRT, tiles.STONE])
        for quad in gamedata.quads:
            if quad.tile_type == tiles.DIRT:
                quad.draw(gamedata.assets.get(tiles.DIRT.path))
            elif quad.tile_type == tiles.STONE:
                quad.draw(gamedata.assets.get(tiles.STONE.path))

        # player.update(gamedata)
        # player.draw(gamedata)

        sdl2_utils.draw_polygon_outline(gamedata.assets.get("player"), points)

        renderer.target = None
        buffer.draw()
        renderer.present()

        frame_time = clock.tick(FPS)
        gamedata.delta_time = frame_time / 1000
        window.title = f"Filled quads: {len(gamedata.quads)} | mouse position: {gamedata.mouse_pos} | FPS: " + str(
            round(clock.get_fps(), 2)) + f" | frame ms: {frame_time} | num points: {len(points)}"


def noise_terrain_generation(world, screensize):
    for x in tqdm(range(screensize.width)):
        for y in range(screensize.height):
            noise_val = noise.snoise2(x * FREQUENCY[0], y * FREQUENCY[1])
            noise_val += (y / screensize.height) ** 2 - 0.5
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


if __name__ == '__main__':
    main()
