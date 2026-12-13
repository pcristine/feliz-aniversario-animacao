#!/usr/bin/env python3
"""
Gera o GIF de demonstração (assets/gifs/demo.gif) e os keyframes
(assets/keyframes/) a partir da animação do main.py.

Uso:
    python gerar_gif.py
"""

import os
import time

from PIL import Image

import main as animacao

GIF_PATH = os.path.join("assets", "gifs", "demo.gif")
KEYFRAME_DIR = os.path.join("assets", "keyframes")
GIF_WIDTH = 360          # largura do GIF (altura proporcional: 450)
FRAME_STEP = 4           # usa 1 a cada 4 frames -> 7,5 FPS no GIF
KEYFRAMES = [90, 180, 270, animacao.TOTAL_FRAMES - 1]

# Prévia leve: sem o film-grain, o GIF fica muito menor para compartilhar.
# O main.py continua gerando a animação completa, com grain.
animacao.add_grain = lambda img, intensity=5: img


def main() -> None:
    os.makedirs(os.path.dirname(GIF_PATH), exist_ok=True)
    os.makedirs(KEYFRAME_DIR, exist_ok=True)

    gif_height = int(GIF_WIDTH * animacao.HEIGHT / animacao.WIDTH)
    duration_ms = int(1000 * FRAME_STEP / animacao.FPS)

    frames: list[Image.Image] = []
    start = time.time()
    frame_numbers = list(range(0, animacao.TOTAL_FRAMES, FRAME_STEP))

    # Keyframes de prévia (1080x1350)
    for idx, frame_num in enumerate(KEYFRAMES, start=1):
        img = animacao.render_frame(frame_num)
        path = os.path.join(
            KEYFRAME_DIR, f"keyframe_{idx:02d}_frame_{frame_num:04d}.png"
        )
        img.save(path, "PNG")
        print(f"Keyframe salvo: {path}")

    for i, frame_num in enumerate(frame_numbers):
        img = animacao.render_frame(frame_num)
        frames.append(
            img.resize((GIF_WIDTH, gif_height), Image.LANCZOS).convert(
                "P", palette=Image.ADAPTIVE, colors=96
            )
        )
        if i % 20 == 0:
            print(f"  {i}/{len(frame_numbers)} frames do GIF...")

    frames[0].save(
        GIF_PATH,
        save_all=True,
        append_images=frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=True,
    )
    size_mb = os.path.getsize(GIF_PATH) / (1024 * 1024)
    print(
        f"\nGIF salvo: {GIF_PATH} "
        f"({GIF_WIDTH}x{gif_height}, {len(frames)} frames, {size_mb:.1f} MB) "
        f"em {time.time() - start:.0f}s"
    )


if __name__ == "__main__":
    main()
