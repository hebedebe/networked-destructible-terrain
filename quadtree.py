import time
import numpy as np
import pygame
from pygame import Vector2
from pygame._sdl2 import Texture
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import NoReturn

import tiles


class Quad:
    def __init__(self, position: Vector2 | tuple[int, int], size: Vector2 | tuple[int, int], tile_type: tiles.Tile,
                 max_depth: int, depth: int = 0,
                 parent=None):
        self.position: Vector2 = Vector2(position)
        self.parent: Quad = parent
        self.size: Vector2 = Vector2(size)
        self.rect: pygame.Rect = pygame.Rect(self.position, self.size)
        self.tile_type: tiles.Tile = tile_type
        self.children: None | list[Quad] = None
        self.depth: int = depth
        self.max_depth: int = max_depth
        self.dirty: bool = True
        self.quad_cache = {}
        self.quad_cache_dirty = True

    @property
    def vertices(self):
        vertices = [
            self.rect.topleft,
            self.rect.topright,
            self.rect.bottomright,
            self.rect.bottomleft
        ]
        return vertices

    def setTileType(self, tile_type):
        self.tile_type = tile_type
        self.setDirty()

    def draw(self, gamedata) -> NoReturn:
        gamedata.assets.get(self.tile_type.path).draw(self.rect, self.rect)

    def getAllQuads(self, type_filter=None, max_depth=99) -> list:
        if type_filter:
            type_filter = tuple(type_filter)

        if not self.quad_cache_dirty and (type_filter, max_depth) in self.quad_cache:
            return self.quad_cache[(type_filter, max_depth)]

        self.quad_cache[(type_filter, max_depth)] = [self]
        if type_filter:
            if self.tile_type not in type_filter or self.depth > max_depth:
                self.quad_cache[(type_filter, max_depth)] = []

        if self.children:
            for child in self.children:
                self.quad_cache[(type_filter, max_depth)].extend(child.getAllQuads(type_filter, max_depth))

        self.quad_cache_dirty = False

        return self.quad_cache[(type_filter, max_depth)]

    def queryType(self, position) -> tiles.Tile:
        if not self.children or self.depth >= self.max_depth:
            return self.tile_type
        for child in self.children:
            if child.rect.collidepoint(position):
                return child.queryType(position)

    def fastMergeChildren(self) -> NoReturn:
        if not self.dirty:
            return

        self.dirty = False
        self.quad_cache_dirty = True

        # Return if the current quad has no children
        if not self.children:
            return

        # Recursively try to merge children first
        for child in self.children:
            child.fastMergeChildren()

        # Check if all children have the same tile type
        children_types = np.array([child.tile_type for child in self.children])
        if np.all(children_types == children_types[0]) and self.children[0].tile_type is not None:
            # Merge children into one node and remove them
            self.setTileType(self.children[0].tile_type)
            self.children = None

    def tryMergeChildren(self) -> NoReturn:
        if not self.children:
            return

        # Recursively try to merge children first
        for child in self.children:
            child.tryMergeChildren()

        try:
            # Check if all children have the same tile type
            if (all(child.tile_type == self.children[0].tile_type for child in self.children) and
                    self.children[0].tile_type is not None):
                # Merge children into one node and remove them
                self.tile_type = self.children[0].tile_type
                self.children = None
        except TypeError as e:
            print("An error occurred in tryMergeChildren. This was likely due to a thread conflict")
            print(e)

    def fastMergeInBackground(self) -> NoReturn:
        # Perform merging in the background to avoid blocking the main thread
        with ThreadPoolExecutor() as executor:
            executor.submit(self.tryMergeChildren)

    def mergeInBackground(self) -> NoReturn:
        # Perform merging in the background to avoid blocking the main thread
        thread = threading.Thread(target=self.tryMergeChildren)
        thread.start()

    def setDirty(self, do_parent=True, do_children=True) -> NoReturn:
        # if self.dirty:
        #     return
        self.dirty = True
        self.quad_cache_dirty = True
        self.quad_cache = {}
        if self.parent and do_parent:
            self.parent.setDirty(do_children=False)
        if self.children and do_children:
            for child in self.children:
                child.setDirty(do_parent=False)

    def subdivide(self) -> NoReturn:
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

        self.setDirty()

    def queryQuad(self, position):
        if not self.children or self.depth >= self.max_depth:
            return self
        for child in self.children:
            if child.rect.collidepoint(position):
                quad = child.queryQuad(position)
                if quad:
                    return quad

    def setQuad(self, position, tile_type) -> NoReturn:
        target_quad = self.queryQuad(position)
        target_quad.tile_type = tile_type
        target_quad.setDirty()

    def insert(self, position, tile_type) -> NoReturn:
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

    def getAllVertices(self, type_filter, max_depth=99) -> list[tuple[int, int]]:
        start_time = time.time_ns()
        quads = self.getAllQuads(type_filter)
        points = []
        for quad in quads:
            points.extend(quad.vertices)
        end_time = time.time_ns()
        print(f"Got all vertices in {(end_time - start_time) / 1000000}ms")
        return points

    @property
    def neighbours(self) -> list:
        neighbors = []
        if self.parent:
            for sibling in self.parent.children:
                if sibling != self:
                    neighbors.append(sibling)
        return neighbors

    def findQuadsWithDepth(self, type_filter, depth) -> list:
        quads = [self]

        if self.depth >= depth:
            return quads

        if type_filter:
            if self.tile_type not in type_filter:
                quads = []

        if self.children:
            for child in self.children:
                quads.extend(child.findQuadsWithDepth(type_filter, depth))
        return quads

    def findQuadsForCollision(self, rect, type_filter=None, max_depth=None) -> list:
        relevant_quads = []

        # If the current quad doesn't intersect with the given rect, return empty list
        if not self.rect.colliderect(rect) or (max_depth is not None and self.depth > max_depth):
            return relevant_quads

        # If the current quad's children exist, check each child
        if self.children:
            for child in self.children:
                relevant_quads.extend(child.findQuadsForCollision(rect, type_filter, max_depth))

        # Check if the current quad's rect intersects with or is contained within the given rect
        if (self.rect.colliderect(rect) or rect.contains(self.rect)) and (
                type_filter is None or self.tile_type in type_filter):
            relevant_quads.append(self)

        return relevant_quads

    def findCollisionPoint(self, start_pos: Vector2, direction: Vector2, type_filter, max_iterations: float = 1024) -> Vector2:
        # Iterate until collision or out of bounds
        current_pos = start_pos
        iterations = 0

        while iterations < max_iterations:
            iterations += 1

            # Check if the current position collides with the quad
            if self.queryType(current_pos) in type_filter:
                return current_pos  # Collision detected

            # Move the current position along the direction vector
            current_pos += direction

        return start_pos + direction * max_iterations
