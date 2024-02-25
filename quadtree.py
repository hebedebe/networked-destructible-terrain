import time
import numpy as np
import pygame
from pygame import Vector2
from pygame._sdl2 import Texture
import threading
from concurrent.futures import ThreadPoolExecutor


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
        self.dirty = True

    def getVertices(self):
        vertices = [
            self.rect.topleft,
            self.rect.topright,
            self.rect.bottomright,
            self.rect.bottomleft
        ]
        return vertices

    def draw(self, source: Texture):
        source.draw(self.rect, self.rect)

    def getAllQuads(self, filter=None, max_depth=99):
        quads = [self]
        if filter:
            if self.tile_type not in filter or self.depth > max_depth:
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

    def fastMergeChildren(self):
        if not self.dirty:
            return

        self.dirty = False

        if not self.children:
            return

        # Recursively try to merge children first
        for child in self.children:
            child.fastMergeChildren()

        try:
            # Check if all children have the same tile type
            children_types = np.array([child.tile_type for child in self.children])
            if np.all(children_types == children_types[0]) and self.children[0].tile_type is not None:
                # Merge children into one node and remove them
                self.tile_type = self.children[0].tile_type
                self.children = None
        except Exception as e:
            print("An error occurred in tryMergeChildren. This was likely due to a thread conflict")
            print(e)

    def tryMergeChildren(self):
        if not self.children:
            return

        # Recursively try to merge children first
        for child in self.children:
            child.tryMergeChildren()

        try:
            # Check if all children have the same tile type
            if all(child.tile_type == self.children[0].tile_type for child in self.children) and self.children[
                0].tile_type is not None:
                # Merge children into one node and remove them
                self.tile_type = self.children[0].tile_type
                self.children = None
        except TypeError as e:
            print("An error occurred in tryMergeChildren. This was likely due to a thread conflict")
            print(e)

    def fastMergeInBackground(self):
        # Perform merging in the background to avoid blocking the main thread
        with ThreadPoolExecutor() as executor:
            executor.submit(self.tryMergeChildren)

    def mergeInBackground(self):
        # Perform merging in the background to avoid blocking the main thread
        thread = threading.Thread(target=self.tryMergeChildren)
        thread.start()

    def setDirty(self):
        self.dirty = True
        if self.parent:
            self.parent.setDirty()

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

        self.setDirty()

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
        self.setDirty()

        if not self.rect.collidepoint(*position) or self.queryType(position) == tile_type:
            return

        node = self
        while True:
            if node.depth >= node.max_depth:
                node.tile_type = tile_type
                node.setDirty()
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

    def getAllVertices(self, filter):
        start_time = time.time_ns()
        quads = self.getAllQuads(filter)
        points = []
        for quad in quads:
            points.extend(quad.getVertices())
        end_time = time.time_ns()
        print(f"Got all vertices in {(end_time - start_time) / 1000000}ms")
        return points

    def getNeighbors(self):
        neighbors = []
        if self.parent:
            for sibling in self.parent.children:
                if sibling != self:
                    neighbors.append(sibling)
        return neighbors

    def findQuadsWithDepth(self, filter, depth):
        quads = [self]

        if self.depth >= depth:
            return quads

        if filter:
            if self.tile_type not in filter:
                quads = []

        if self.children:
            for child in self.children:
                quads.extend(child.findQuadsWithDepth(filter, depth))
        return quads

    def findQuadsForCollision(self, rect, filter=None, max_depth=None):
        relevant_quads = []

        # If the current quad doesn't intersect with the given rect, return empty list
        if not self.rect.colliderect(rect) or (max_depth is not None and self.depth > max_depth):
            return relevant_quads

        # If the current quad's children exist, check each child
        if self.children:
            for child in self.children:
                relevant_quads.extend(child.findQuadsForCollision(rect, filter, max_depth))

        # Check if the current quad's rect intersects with or is contained within the given rect
        if (self.rect.colliderect(rect) or rect.contains(self.rect)) and (filter is None or self.tile_type in filter):
            relevant_quads.append(self)

        return relevant_quads




