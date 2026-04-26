#!/usr/bin/env python3
# main.py — Battleship / Морський Бій — entry point

import sys
import os

# Allow imports from project root when running as .exe or from any CWD
sys.path.insert(0, os.path.dirname(__file__))

import pygame
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE
from ui.screens import ScreenManager


def main():
    pygame.init()
    try:
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    except pygame.error:
        pass   # no audio hardware — continue silently

    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(TITLE)
    icon_surf = pygame.Surface((32, 32))
    icon_surf.fill((20, 80, 160))
    pygame.display.set_icon(icon_surf)

    clock   = pygame.time.Clock()
    manager = ScreenManager(screen)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            manager.handle_event(event)

        manager.update(dt)
        manager.draw()
        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == '__main__':
    main()
