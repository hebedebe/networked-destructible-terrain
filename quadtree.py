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

    def getAllVertices(self, filter):
        start_time = time.time_ns()
        quads = self.getAllQuads(filter)
        points = []
        for quad in quads:
            points.extend(quad.getVertices())
        end_time = time.time_ns()
        print(f"Got all vertices in {(end_time-start_time)/1000000}ms")
        return points

    def getEdgeVertices(self):
        """
        Finds the points along the entire circumference of the compound shape formed by rectangles.

        Args:
          rectangles: A list of rectangles, where each rectangle is a list of four
            floats representing the bottom-left and top-right corners in the format
            [x1, y1, x2, y2].

        Returns:
          A list of points along the entire circumference of the compound shape.
        """

        all_points = []
        edge_points = set()

        quads = self.getAllQuads()

        for quad in quads:
            rect = quad.rect
            x1, y1, x2, y2 = rect.topleft[0], rect.topleft[1], rect.bottomright[0], rect.bottomleft[1]

            # Bottom edge
            for x in range(x1, x2 + 1):
                point = (x, y1)
                if point not in edge_points:
                    all_points.append(point)
                    edge_points.add(point)

            # Right edge
            for y in range(y1, y2 + 1):
                point = (x2, y)
                if point not in edge_points:
                    all_points.append(point)
                    edge_points.add(point)

            # Top edge
            for x in reversed(range(x1, x2 + 1)):
                point = (x, y2)
                if point not in edge_points:
                    all_points.append(point)
                    edge_points.add(point)

            # Left edge
            for y in reversed(range(y1, y2 + 1)):
                point = (x1, y)
                if point not in edge_points:
                    all_points.append(point)
                    edge_points.add(point)

        return all_points

    def getPolygon(self, filter):
        start_time = time.time_ns()
        points = self.getAllVertices(filter)
        position_counts = {}
        for point in points:
            if point not in position_counts:
                position_counts[point] = 0
            position_counts[point] += 1

        culled_points = []
        for point in points:
            if position_counts[point] > 3:
                culled_points.append(point)

        for point in culled_points:
            points.remove(point)

        # points = list(set(points))

        end_time = time.time_ns()

        print(f"Found polygon in {(end_time-start_time)/1000000}ms")

        return points