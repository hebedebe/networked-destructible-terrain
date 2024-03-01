from importlib import import_module
from pygame import Vector2

import world_utils
import tiles


def process_network_command(gamedata, command):
    command = command.split()
    module = import_module(command[0])
    func_name = command[1]
    function = getattr(module, func_name)
    args = command[2:]
    print(args)
    function(gamedata, *args)


def explosion(gamedata, x, y, radius):
    args = (gamedata, Vector2(int(x), int(y)), int(radius))
    world_utils.explosion(*args)


def _fill_circle(gamedata, x, y, tile_type, radius):
    true_tile_type = tiles.SOLID[int(tile_type)]
    world_utils._fill_circle(gamedata.world, Vector2(int(x), int(y)), true_tile_type, int(radius))

def generate_terrain(gamedata, seed):
    world = gamedata.world
    screensize = world.rect
    world_utils.noise_hole_terrain_generation(world, screensize, int(seed))