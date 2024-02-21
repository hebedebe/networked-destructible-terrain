import time
import pygame
from pygame import Vector2
from pygame._sdl2 import Texture
import threading


class Quad:
    def __init__(self, position, size, tile_type, max_depth, depth=0):
        self.position = Vector2(position)
        self.size = Vector2(size)
        self.rect = pygame.Rect(self.position, self.size)
        self.tile_type = tile_type
        self.children = None
        self.depth = depth
        self.max_depth = max_depth

    def draw(self, source: Texture):
        source.draw(self.rect, self.rect)

    def getAllQuads(self):
        quads = [self]
        if self.children:
            for child in self.children:
                quads.extend(child.getAllQuads())
        return quads

    def queryType(self, position):
        if not self.children or self.depth >= self.max_depth:
            return self.tile_type
        for child in self.children:
            if child.rect.collidepoint(position):
                return child.queryType(position)

    def tryMergeChildren(self):
        # Check if children exist and all children have the same tile type
        if not self.children:
            return
        for child in self.children:
            child.tryMergeChildren()
        try:
            if all(child.tile_type == self.children[0].tile_type for child in self.children) and self.children[0].tile_type is not None:
                # Merge children into one node and remove them
                self.tile_type = self.children[0].tile_type
                self.children = None
        except TypeError as e:
            print("An error occurred in tryMergeChildren. This was likely due to a thread conflict")
            print(e)

    def queryQuad(self, position):
        if not self.children or self.depth >= self.max_depth:
            return self
        for child in self.children:
            if child.rect.collidepoint(position):
                quad = child.queryQuad(position)
                if quad:
                    return quad

    def setQuad(self, position, tile_type):
        self.queryQuad(position).tile_type = tile_type

    def insert(self, position, tile_type):
        if not self.rect.collidepoint(*position):
            return

        def recursive_insert(node):
            if node.depth >= node.max_depth:
                node.tile_type = tile_type
                return

            if not node.children:
                node.children = [
                    Quad(node.position, node.size // 2, node.tile_type, node.max_depth, node.depth + 1),
                    Quad(node.position + Vector2(node.size.x // 2, 0), node.size // 2, node.tile_type, node.max_depth,
                         node.depth + 1),
                    Quad(node.position + Vector2(0, node.size.y // 2), node.size // 2, node.tile_type, node.max_depth,
                         node.depth + 1),
                    Quad(node.position + node.size // 2, node.size // 2, node.tile_type, node.max_depth, node.depth + 1)
                ]
                node.tile_type = None

            for child in node.children:
                if child.rect.collidepoint(position):
                    recursive_insert(child)
                    break

        recursive_insert(self)
        # self.tryMergeChildren()  # Attempt merging after insertion

    def merge_in_background(self):
        thread = threading.Thread(target=self.tryMergeChildren)
        thread.start()
