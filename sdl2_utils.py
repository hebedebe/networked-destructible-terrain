import pygame._sdl2 as sdl2
from pygame import Vector2


def draw_polygon_outline(texture: sdl2.Texture, points):
    num_points = len(points)
    if not num_points:
        return

    for i, point in enumerate(points):
        texture.renderer.draw_line(point, points[i-1])

    start_colour = texture.renderer.draw_color
    texture.renderer.draw_color = (255, 0, 0, 255)
    texture.renderer.draw_point(points[0])
    texture.renderer.draw_color = start_colour


def draw_polygon(texture: sdl2.Texture, points: list[tuple]):
    num_points = len(points)
    if not num_points:
        return

    avg_point = Vector2()
    for point in points:
        avg_point += point
    avg_point /= num_points

    for i, point in enumerate(points):
        texture.draw_triangle(avg_point, point, points[i - 1])

    texture.renderer.draw_point(avg_point)


def draw_convex_polygon(texture: sdl2.Texture, points: list[tuple]):
    num_points = len(points)
    if not num_points:
        return

    for i, point in enumerate(points):
        texture.draw_triangle(points[0], point, points[i - 1])


def draw_rect(renderer, rect, colour):
    start_colour = renderer.draw_color
    renderer.draw_color = colour
    renderer.draw_rect(rect)
    renderer.draw_color = start_colour
