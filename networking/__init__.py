import pickle
from importlib import import_module

import pygame

import projectiles
import world_utils
import tiles
from constants import *


def process_network_command(gamedata, command):
    command = command.split()
    module = import_module(command[0])
    func_name = command[1]
    function = getattr(module, func_name)
    args = command[2:]
    # print(args)
    function(gamedata, *args)


def explosion(gamedata, x, y, radius):
    args = (gamedata, [int(x), int(y)], int(radius))
    world_utils.explosion(*args)


def _fill_circle(gamedata, x, y, tile_type, radius):
    true_tile_type = tiles.SOLID[int(tile_type)]
    world_utils._fill_circle(gamedata.world, [int(x), int(y)], true_tile_type, int(radius))


def generate_terrain(gamedata, seed):
    world = gamedata.world
    screensize = world.rect
    world_utils.noise_hole_terrain_generation(world, screensize, int(seed))


def load_world(gamedata, filename):
    with open(filename, "rb") as file:
        world = pickle.loads(file.read())
        world.setDirty()
        print(world.children)
        print(world)
        gamedata.world = world
        print(gamedata.world)


def kill_projectile(gamedata, projectile_id):
    projectile = None
    for p in gamedata.projectiles:
        if p.id == projectile_id:
            projectile = p
            break
    if projectile is None:
        return
    gamedata.projectiles.remove(projectile)
    gamedata.projectile_ids.pop(projectile)


def spawn_projectile(gamedata, client_id, projectile_id, property_index, x, y, direction_x, direction_y):
    property_index = projectiles.projectile_types[int(property_index)]
    projectile = projectiles.Projectile(property_index, projectile_id, [float(x), float(y)],
                                        [float(direction_x), float(direction_y)], gamedata)
    gamedata.projectiles.append(projectile)
    gamedata.projectile_ids[projectile] = int(client_id)


def spawn_player(gamedata, client_id, x, y):
    gamedata.players[client_id] = DummyPlayer(client_id, x, y)


class DummyPlayer:
    def __init__(self, client_id, x, y):
        self.id = client_id
        self.pos = pygame.Vector2(x, y)
        self.target_pos = self.pos

    def update(self, gamedata):
        if NETWORK_INTERPOLATION_ACTIVE:
            if NETWORK_INTERPOLATION_TIME_DEPENDENT:
                self.pos = self.pos.lerp(self.target_pos, NETWORK_INTERPOLATION_AMOUNT * gamedata.delta_time)
            else:
                self.pos = self.pos.lerp(self.target_pos, NETWORK_INTERPOLATION_AMOUNT)
