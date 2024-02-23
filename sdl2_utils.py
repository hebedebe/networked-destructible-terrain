import pygame._sdl2 as sdl2
from pygame import Vector2


def draw_polygon(texture: sdl2.Texture, points: list[tuple]):
    num_points = len(points)
    if not num_points:
        return

    avg_point = Vector2()
    for point in points:
        avg_point += point
    avg_point /= num_points

    for i, point in enumerate(points):
        texture.draw_triangle(avg_point, point, points[i-1])

