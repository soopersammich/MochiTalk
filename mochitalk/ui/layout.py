"""Logical 320x170 layout. The renderer multiplies these by the window scale."""

SCREEN_W = 320
SCREEN_H = 170
BAR_H = 16
# Dialogue card on the right. The left column is the companion portrait.
# 100×146 logical pixels is 300×438 at --scale 3, matching the portrait assets 1:1.
PANEL = (98, 18, 216, 148)
PORTRAIT = (2, 18, 100, 146)
# Waveform sits inside the dialogue card while listening.
WAVE = (108, 42, 190, 40)
CHAR = (2, 16)
