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


def remote_kill_projectile(gamedata, projectile_id):
    print(f"Projectile {projectile_id} destroyed remotely")
    for projectile in gamedata.projectiles:
        if projectile.id == projectile_id:
            projectile.execute_impact_funcs(gamedata)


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
    projectile = projectiles.Projectile(property_index, projectile_id, int(client_id), [float(x), float(y)],
                                        [float(direction_x), float(direction_y)], gamedata)
    gamedata.projectiles.append(projectile)
    gamedata.projectile_ids[projectile] = int(client_id)


def spawn_player(gamedata, client_id, x, y):
    print(f"Recieved spawn data {client_id} [{x}, {y}]")
    if int(client_id) == gamedata.client.id:
        print("Id matches client; aborting player spawn")
        return
    gamedata.players[int(client_id)] = DummyPlayer(client_id, float(x), float(y))
    print(f"Spawned player with id {client_id}")


def update_player(gamedata, client_id, x, y):
    if int(client_id) == gamedata.client.id:
        return
    if int(client_id) not in gamedata.players:
        spawn_player(gamedata, client_id, x, y)
        return
    gamedata.players[int(client_id)].target_pos = pygame.Vector2(float(x), float(y))


def damage_player(gamedata, client_id, amount):
    client_id = int(client_id)
    if int(client_id) == gamedata.client.id:
        gamedata.player.health -= float(amount)
        print("Damaged client player")
        print(f"Player health: {gamedata.player.health}")
    else:
        gamedata.players[client_id].health -= float(amount)
        print(f"Damaged dummy player (ID: {client_id})")
        print(f"Player {client_id} health: {gamedata.players[client_id].health}")


class DummyPlayer:
    def __init__(self, client_id, x, y):
        self.id = client_id
        self.pos = pygame.Vector2(x, y)
        self.target_pos = self.pos
        self.health = PLAYER_DEFAULT_HEALTH

    @property
    def rect(self):
        return pygame.Rect(self.pos, PLAYER_SIZE)

    def update(self, gamedata):
        if NETWORK_INTERPOLATION_ACTIVE:
            if NETWORK_INTERPOLATION_TIME_DEPENDENT:
                self.pos = self.pos.lerp(self.target_pos, NETWORK_INTERPOLATION_AMOUNT * gamedata.delta_time)
            else:
                self.pos = self.pos.lerp(self.target_pos, NETWORK_INTERPOLATION_AMOUNT)

    def draw(self, gamedata):
        gamedata.assets.get("player").draw(dstrect=self.rect)
