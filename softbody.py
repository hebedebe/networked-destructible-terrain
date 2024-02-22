from pygame import Vector2
import pygame
import math

GRAVITY = Vector2(0, 100)


class Point:
    def __init__(self, pos, mass):
        self.pos = Vector2(pos)
        self.vel = Vector2()
        self.force = Vector2()
        self.mass = mass

    def update(self, delta_time):
        self.pos += self.vel * delta_time


class Spring:
    def __init__(self, points, rest_length, stiffness, damping_factor):
        self.points = points
        self.stiffness = stiffness
        self.rest_length = rest_length
        self.damping_factor = damping_factor

    def update(self, delta_time):
        force = self.getStress() + self.getDamping()
        force_vec2 = self.getPointDirection() * force

        self.points[0].vel += force_vec2 * delta_time
        self.points[1].vel -= force_vec2 * delta_time

    def getPointDirection(self):
        return (self.points[1].pos - self.points[0].pos).normalized()

    def getStress(self):  # returns the diff between the dist between the two points and the resting length * stiffness
        p1 = self.points[0].pos
        p2 = self.points[1].pos

        point_dist = math.hypot(p1.x-p2.x, p1.y-p2.y)
        stress = abs(point_dist - self.rest_length) * self.stiffness

        return stress

    def getDamping(self):
        p1 = self.points[0]
        p2 = self.points[1]

        vel_diff = p2.vel - p1.vel
        damp_force = self.getPointDirection().dot(vel_diff) * self.damping_factor
        return damp_force


class Softbody:
    def __init__(self):
        self.points = []
        self.springs = []

    def update(self, gamedata):
        for spring in self.springs:
            spring.update(gamedata.delta_time)

        for point in self.points:
            point.update(gamedata.delta_time)

    def getBoundingBox(self):
        ...
