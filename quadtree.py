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

    def linecast(self, start_pos, end_pos, collision_types):
        # If this node has children, check them
        if self.children:
            hits = []
            for child in self.children:
                hit_quad = child.linecast(start_pos, end_pos, collision_types)
                if hit_quad:
                    hits.append(hit_quad)
            if hits:
                return hits[-1]  # Return the last hit encountered (closest to the end position)
        else:
            # If this node is a leaf node, perform line-quad intersection test
            if self.tile_type in collision_types:
                if line_rect_intersect(start_pos, end_pos, self.rect):
                    return self

        return None


def line_rect_intersect(start, end, rect):
    # Convert rect to a sequence of vertices
    vertices = [(rect.left, rect.top), (rect.right, rect.top),
                (rect.right, rect.bottom), (rect.left, rect.bottom)]

    # Iterate over each edge of the quad
    for i in range(len(vertices)):
        p1 = vertices[i]
        p2 = vertices[(i + 1) % len(vertices)]

        # Check for intersection between line segment and edge
        if line_line_intersect(start, end, p1, p2):
            return True

    return False


def line_line_intersect(p1, p2, p3, p4):
    # Calculate the direction vectors of the lines
    p1p2 = (p2[0] - p1[0], p2[1] - p1[1])
    p3p4 = (p4[0] - p3[0], p4[1] - p3[1])

    # Calculate the denominator
    denominator = p1p2[0] * p3p4[1] - p1p2[1] * p3p4[0]

    # If the denominator is zero, lines are parallel
    if denominator == 0:
        return False

    # Calculate the numerator parameters
    t = ((p1[0] - p3[0]) * p3p4[1] - (p1[1] - p3[1]) * p3p4[0]) / denominator
    u = -((p1[0] - p3[0]) * p1p2[1] - (p1[1] - p3[1]) * p1p2[0]) / denominator

    # Check if intersection is within the line segments
    if 0 <= t <= 1 and 0 <= u <= 1:
        return True
    return False