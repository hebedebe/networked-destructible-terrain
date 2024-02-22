import time
import pygame
from pygame import Vector2
from pygame._sdl2 import Texture
import threading


class Quad:
    def __init__(self, position, size, tile_type, max_depth, depth=0, parent=None):
        self.position = Vector2(position)
        self.parent = parent
        self.size = Vector2(size)
        self.rect = pygame.Rect(self.position, self.size)
        self.tile_type = tile_type
        self.children = None
        self.depth = depth
        self.max_depth = max_depth

    def draw(self, source: Texture):
        source.draw(self.rect, self.rect)

    def getAllQuads(self, filter=None):
        quads = [self]
        if filter:
            if self.tile_type not in filter:
                quads = []

        if self.children:
            for child in self.children:
                quads.extend(child.getAllQuads(filter))
        return quads

    def queryType(self, position):
        if not self.children or self.depth >= self.max_depth:
            return self.tile_type
        for child in self.children:
            if child.rect.collidepoint(position):
                return child.queryType(position)

    def tryMergeChildren(self):
        if not self.children:
            return

        # Recursively try to merge children first
        for child in self.children:
            child.tryMergeChildren()

        try:
            # Check if all children have the same tile type
            if all(child.tile_type == self.children[0].tile_type for child in self.children) and self.children[0].tile_type is not None:
                # Merge children into one node and remove them
                self.tile_type = self.children[0].tile_type
                self.children = None
        except TypeError as e:
            print("An error occurred in tryMergeChildren. This was likely due to a thread conflict")
            print(e)

    def mergeInBackground(self):
        # Perform merging in the background to avoid blocking the main thread
        thread = threading.Thread(target=self.tryMergeChildren)
        thread.start()

    def subdivide(self):
        if self.depth >= self.max_depth:
            return

        # Subdivide only if necessary
        self.children = [
            Quad(self.position, self.size // 2, self.tile_type, self.max_depth, self.depth + 1, self),
            Quad(self.position + Vector2(self.size.x // 2, 0), self.size // 2, self.tile_type, self.max_depth,
                 self.depth + 1, self),
            Quad(self.position + Vector2(0, self.size.y // 2), self.size // 2, self.tile_type, self.max_depth,
                 self.depth + 1, self),
            Quad(self.position + self.size // 2, self.size // 2, self.tile_type, self.max_depth, self.depth + 1, self)
        ]
        self.tile_type = None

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

        node = self
        while True:
            if node.depth >= node.max_depth:
                node.tile_type = tile_type
                return

            if not node.children:
                node.subdivide()

            for child in node.children:
                if child.rect.collidepoint(position):
                    node = child
                    break

    def printData(self):
        print("Quad data:")
        print(f"position: {self.position}")
        print(f"children: {self.children}")
        print(f"tile type: {self.tile_type.material.name if self.tile_type else None}")
        print()

    def convert_to_polygons(self, tile_type):  # idk how this works its some kinda black magic i think
        all_quads = self.getAllQuads()

        # Find quads with the specified tile type
        relevant_quads = [quad for quad in all_quads if quad.tile_type == tile_type]
        if not relevant_quads:
            return []

        # Group quads based on their adjacency and type
        polygons = []
        while relevant_quads:
            # Start with the first quad in the list
            current_quad = relevant_quads.pop(0)
            adjacent_quads = [current_quad]

            # Look for adjacent quads with the same type
            i = 0
            while i < len(adjacent_quads):
                quad = adjacent_quads[i]
                for other_quad in relevant_quads[:]:
                    if quad.rect.colliderect(other_quad.rect):
                        adjacent_quads.append(other_quad)
                        relevant_quads.remove(other_quad)
                i += 1

            # Create a polygon from the adjacent quads
            polygon_points = []
            for quad in adjacent_quads:
                polygon_points.extend(quad.rect.vertices)
            polygons.append(polygon_points)

        return polygons