import pygame.geometry
from pygame import Vector2
import random
import math

import threading
import noise
import pickle

import particles
import tiles
from constants import *
from quadtree import Quad


def save_world(world):
    print("Saving world...")
    with open("world.pickle", "wb") as file:
        world_data = pickle.dumps(world)
        file.write(world_data)
    print("Saved world to 'world.pickle'")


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

    random.seed(seed)
    for i in (range(10)):
        pos = [random.randint(0, screensize.width), random.randint(0, screensize.height)]
        size = random.randint(min_hole_size, max_hole_size)
        holes.append([pos, size])

    print("Hole pass 2:")
    for hole in (holes):
        replace_circle(world, hole[0], tiles.DIRT, tiles.STONE, hole[1])

    print("Hole pass 3:")
    for hole in (holes):
        fill_circle(world, hole[0], tiles.AIR, hole[1] - 4)

    print("Detail pass:")
    # perlin_replace(world, screensize, seed*2, tiles.DEATHSTONE, tiles.DIRT, 0.4, 0.02)
    perlin_replace(world, screensize, seed * 3, tiles.URANIUM, tiles.STONE, 0.4, 0.02)


def noise_terrain_generation(world, screensize, seed):
    print("Generating noise terrain...")
    for x in (range(screensize.width)):
        for y in (range(screensize.height)):
            noise_val = noise.snoise2(x * FREQUENCY[0] + seed, y * FREQUENCY[1] + seed)
            noise_val += (y / screensize.height) ** 2 - 0.2
            if noise_val > 0.2:
                world.insert((x, y), tiles.STONE)
            elif noise_val > -0.1:
                world.insert((x, y), tiles.DIRT)
    world.fastMergeChildren()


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
    world.fastMergeChildren()


def explosion(gamedata, center, radius):
    center = Vector2(center)
    _fill_circle(gamedata.world, center, tiles.AIR, radius)

    collision_circle = pygame.geometry.Circle(center, radius * EXPLOSION_KNOCKBACK_RADIUS_MULTIPLIER)

    if collision_circle.colliderect(gamedata.player.rect):
        player_pos = gamedata.player.position
        direction = Vector2(center.x - player_pos.x, center.y - player_pos.y).normalize()
        gamedata.player.velocity += -(direction * EXPLOSION_KNOCKBACK_POWER)


    for i in range(60):
        vel = Vector2(random.uniform(-1, 1), random.uniform(-1, 1))
        if vel != Vector2():
            vel = vel.normalize() * random.randint(0, 150)
        gamedata.particle_system.particles.add(
            particles.Particle(
                gamedata.assets.get("flame_particle_" + str(random.randint(1, 3))),
                center,
                vel,
                scale_per_second=Vector2(-2, -2),
                drag=0.2,
                acceleration=Vector2(0, 100)
            )
        )

    for i in range(60):
        vel = Vector2(random.uniform(-1, 1), random.uniform(-1, 1))
        if vel != Vector2():
            vel = vel.normalize() * random.randint(0, 70)
        gamedata.particle_system.particles.add(
            particles.TrailingParticle(
                gamedata.assets.get("smoke_particle_" + str(random.randint(1, 3))),
                center,
                vel,
                scale_per_second=Vector2(-1, -1),
                drag=0.3,
                acceleration=Vector2(0, 10)
            )
        )


def fill_circle(world, center, tile_type, radius):
    if DO_THREADED_INSERT:
        fill_thread = threading.Thread(target=_fill_circle, args=(world, center, tile_type, radius))
        fill_thread.start()
    else:
        _fill_circle(world, center, tile_type, radius)


def _fill_circle(world, center, tile_type, radius):
    center = [int(center[0]), int(center[1])]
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
    for x in (range(screensize.width)):
        for y in range(screensize.height):
            if world.queryType((x, y)) != replaced_tile_type:
                continue
            noise_val = noise.snoise2(x * frequency + seed, y * frequency + seed)
            if noise_val > threshold:
                world.insert((x, y), tile_type)
    world.fastMergeChildren()
