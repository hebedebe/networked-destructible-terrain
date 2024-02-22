from pygame import Vector2
import pygame
import math


class Point:
    def __init__(self, pos, mass):
        self.pos = Vector2(pos)
        self.mass = mass
        self.vel = Vector2()


class Spring:
    ...


class Softbody:
    def __init__(self, pos, mass, num_points, target_distance, spring_strength, spring_dampening):
        angle_per_step = 360/num_points
        self.points = [Point(pos + Vector2(math.cos(angle_per_step * point), math.sin(angle_per_step * point)), mass) for point in range(num_points)]

        self.bounding_rect = pygame.Rect(pos, (0, 0))
