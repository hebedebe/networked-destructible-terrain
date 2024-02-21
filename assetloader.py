import pygame
from pygame._sdl2 import Texture
from glob import glob


class Assets:
    def __init__(self, renderer, path=".\\assets"):
        self.path = path
        self.renderer = renderer
        self.assets = {}
        self.globLoad()

    def globLoad(self):
        for file in glob(self.path+"/*.png"):
            surf = pygame.image.load(file)
            texture = Texture.from_surface(self.renderer, surf)
            name = file[:-4].lower().split("\\")[-1]
            self.assets[name] = texture
            print(f"Loaded asset {name}")

    def get(self, name):
        return self.assets[name]
