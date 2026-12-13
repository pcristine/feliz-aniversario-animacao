#!/usr/bin/env python3
"""
Feliz Aniversário — Gerador de Animação
=========================================
Gera uma sequência de frames PNG (1080×1350, 30 FPS, ~12 s) e, opcionalmente,
compila um vídeo MP4.

Instalação:
    pip install pillow numpy
    pip install opencv-python   # opcional, para gerar o MP4

Uso:
    python main.py

O script irá:
  1. Criar a pasta frames/ e salvar cada frame como PNG.
  2. Salvar 4 keyframes separados para visualização rápida.
  3. Se opencv-python estiver instalado, compilar um vídeo MP4.
  4. Exibir instruções no terminal.
"""

import os
import sys
import math
import random
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ─── Verificação de opencv (opcional para MP4) ────────────────
VIDEO_AVAILABLE = True
try:
    import cv2
except ImportError:
    VIDEO_AVAILABLE = False

# ─── Constantes de configuração ───────────────────────────────
WIDTH: int = 1080
HEIGHT: int = 1350
FPS: int = 30
DURATION: int = 12  # segundos
TOTAL_FRAMES: int = FPS * DURATION  # 360 frames
OUT_DIR: str = "frames"
KEYFRAME_DIR: str = "keyframes"
FRAMES_PER_KEYFRAME: int = TOTAL_FRAMES // 4  # ~90 frames

# ─── Paleta de cores (fria, escura, sofisticada) ─────────────
C_BG         = (8, 7, 10)           # fundo quase preto
C_RED_DARK   = (142, 14, 30)        # #8E0E1E
C_RED_MID    = (179, 18, 46)        # #B3122E
C_RED_DEEP   = (92, 7, 16)          # #5C0710
C_GRAY_DARK  = (34, 34, 42)         # #22222A
C_GRAY_MID   = (58, 58, 68)         # #3A3A44
C_WHITE_SOFT = (237, 231, 227)      # #EDE7E3
C_AMBER      = (255, 180, 80)       # fogo das velas
C_AMBER_SOFT = (255, 155, 50)
C_AMBER_DIM  = (180, 100, 20)
C_STAR       = (200, 200, 220)      # brilho frio das estrelas
C_EMBER      = (220, 70, 35)        # faíscas
C_CONFETTI_C = [
    (142, 14, 30), (179, 18, 46), (92, 7, 16),
    (100, 100, 120), (70, 70, 90), C_AMBER_DIM,
]

# ─── Janelas de fases (em segundos) ──────────────────────────
P1_START, P1_END = 0.0, 2.0
P2_START, P2_END = 2.0, 5.0
P3_START, P3_END = 4.0, 7.0
P4_START, P4_END = 6.0, 9.0
P5_START, P5_END = 9.0, 12.0

# ─── Fontes ────────────────────────────────────────────────────
FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/Library/Fonts/Arial.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/NSFont.ttc",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
]


# ═══════════════════════════════════════════════════════════════
#  FUNÇÕES UTILITÁRIAS
# ═══════════════════════════════════════════════════════════════

def ease_in_out(t: float) -> float:
    """Easing smoothstep — entrada e saída suaves."""
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_out(t: float) -> float:
    """Easing ease-out — deceleração suave."""
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) * (1.0 - t)


def ease_in(t: float) -> float:
    """Easing ease-in — aceleração suave."""
    t = max(0.0, min(1.0, t))
    return t * t


def clamp(v: float, lo: float, hi: float) -> float:
    """Limita um valor entre lo e hi."""
    return max(lo, min(hi, v))


def progress_in_phase(frame_num: int, t_start: float, t_end: float) -> float:
    """Retorna o progresso 0-1 de uma fase para um número de frame."""
    t = frame_num / FPS
    dur = t_end - t_start
    if dur <= 0:
        return 0.0
    return clamp((t - t_start) / dur, 0.0, 1.0)


def lerp(a: float, b: float, t: float) -> float:
    """Interpolação linear."""
    return a + (b - a) * t


def lerp_color(c1: tuple, c2: tuple, t: float) -> tuple:
    """Interpolação linear entre duas cores RGB."""
    t = clamp(t, 0.0, 1.0)
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))


def find_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Tenta encontrar uma fonte TrueType no sistema; fallback para padrão."""
    for path in FONT_PATHS:
        if bold and "bold" not in path.lower():
            continue
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    # Busca genérica por fontes TrueType
    import glob as _glob
    for pattern in [
        "/usr/share/fonts/**/*.ttf",
        "/usr/share/fonts/**/*.otf",
        "/usr/local/share/fonts/**/*.ttf",
    ]:
        for f in _glob.glob(pattern, recursive=True):
            if bold and "bold" not in f.lower():
                continue
            try:
                return ImageFont.truetype(f, size)
            except Exception:
                pass
    return ImageFont.load_default()


# ═══════════════════════════════════════════════════════════════
#  PRÉ-COMPUTAÇÃO DE ELEMENTOS ALEATÓRIOS
# ═══════════════════════════════════════════════════════════════

random.seed(42)

# Estrelas de fundo (drift lento)
NUM_STARS = 80
stars: list[dict] = []
for _ in range(NUM_STARS):
    stars.append({
        "x": random.uniform(0, WIDTH),
        "y": random.uniform(0, HEIGHT),
        "r": random.uniform(0.3, 1.8),
        "alpha": random.uniform(0.2, 0.85),
        "drift_x": random.uniform(-0.04, 0.04),
        "drift_y": random.uniform(-0.02, 0.02),
    })

# Balões (propriedades pré-definidas)
NUM_BALLOONS = 8
balloons: list[dict] = []
for _ in range(NUM_BALLOONS):
    balloons.append({
        "base_x": random.uniform(WIDTH * 0.12, WIDTH * 0.88),
        "base_y": HEIGHT + random.uniform(50, 250),
        "size": random.uniform(28, 58),
        "color": random.choice([C_RED_DARK, C_RED_MID, C_RED_DEEP, C_GRAY_DARK, C_GRAY_MID]),
        "phase_delay": random.uniform(0.0, 0.7),
        "rise_speed": random.uniform(35, 65),
        "sine_amp": random.uniform(15, 45),
        "sine_freq": random.uniform(0.4, 1.2),
        "depth": random.uniform(0.25, 0.75),
        "hl_off": (random.uniform(-6, 6), random.uniform(-10, -3)),
        "string_len": random.uniform(45, 90),
    })

# Confetes para fase 5
NUM_CONFETTI = 50
confetti: list[dict] = []
for _ in range(NUM_CONFETTI):
    confetti.append({
        "x": random.uniform(0, WIDTH),
        "y": random.uniform(-HEIGHT, 0),
        "w": random.uniform(3, 7),
        "h": random.uniform(3, 7),
        "color": random.choice(C_CONFETTI_C),
        "speed": random.uniform(50, 130),
        "drift": random.uniform(-25, 25),
        "alpha": random.uniform(0.3, 0.85),
    })


# ═══════════════════════════════════════════════════════════════
#  EFEITOS GLOBAIS (reutilizáveis)
# ═══════════════════════════════════════════════════════════════

def make_vignette() -> Image.Image:
    """Cria máscara de vinheta radial para reutilização."""
    vignette = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw_v = ImageDraw.Draw(vignette)
    max_r = math.sqrt((WIDTH / 2) ** 2 + (HEIGHT / 2) ** 2)
    steps = 40
    for i in range(steps):
        r = int(max_r * (1.0 - i / steps))
        alpha = int(110 * (i / steps))
        draw_v.ellipse(
            [WIDTH / 2 - r, HEIGHT / 2 - r, WIDTH / 2 + r, HEIGHT / 2 + r],
            fill=(0, 0, 0, alpha),
        )
    return vignette


VIGNETTE_MASK = make_vignette()


def apply_vignette(img: Image.Image) -> Image.Image:
    """Aplica vinheta radial escurecendo as bordas."""
    if img.mode == "RGB":
        img = img.convert("RGBA")
    return Image.alpha_composite(img, VIGNETTE_MASK)


def add_grain(img: Image.Image, intensity: int = 6) -> Image.Image:
    """Adiciona ruído film-grain leve usando numpy."""
    arr = np.array(img, dtype=np.float32)
    noise = np.random.normal(0, intensity, arr.shape).astype(np.float32)
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def apply_zoom(img: Image.Image, zoom_factor: float) -> Image.Image:
    """Zoom sutil via redimensionamento + recorte central."""
    if abs(zoom_factor - 1.0) < 0.001:
        return img
    small = img.resize(
        (int(WIDTH * zoom_factor), int(HEIGHT * zoom_factor)),
        Image.LANCZOS,
    )
    l = (small.width - WIDTH) // 2
    t = (small.height - HEIGHT) // 2
    return small.crop((l, t, l + WIDTH, t + HEIGHT))


# ═══════════════════════════════════════════════════════════════
#  FASE 1 — Fundo, estrelas, embers/faíscas
# ═══════════════════════════════════════════════════════════════

def draw_phase1(draw: ImageDraw.ImageDraw, frame_num: int, t: float) -> None:
    """Desenha fundo escuro, estrelas com drift e faíscas/embers vermelhos."""
    # Estrelas com movimento lento
    for star in stars:
        sx = (star["x"] + star["drift_x"] * frame_num) % WIDTH
        sy = (star["y"] + star["drift_y"] * frame_num) % HEIGHT
        alpha = int(star["alpha"] * 255)
        r = max(1, int(star["r"]))
        draw.ellipse(
            [sx - r, sy - r, sx + r, sy + r],
            fill=(*C_STAR, alpha),
        )

    # Embers (faíscas ascendentes) — aparecem e desaparecem na Fase 1
    p1 = progress_in_phase(frame_num, P1_START, P1_END)
    if p1 > 0:
        num_embers = int(18 * ease_out(p1))
        for i in range(num_embers):
            seed_val = (frame_num * 13 + i * 173) % 10000
            ex = seed_val % WIDTH
            # Ascendem do fundo para cima
            ey = HEIGHT - ((seed_val * 7) % int(HEIGHT * p1 * 0.8))
            er = random.uniform(0.8, 2.5)
            ea = int(160 * p1 * (0.3 + 0.7 * math.sin(frame_num * 0.12 + i * 1.7)))
            draw.ellipse(
                [ex - er, ey - er, ex + er, ey + er],
                fill=(*C_EMBER, ea),
            )


# ═══════════════════════════════════════════════════════════════
#  FASE 2 — Balões subindo com movimento senoidal
# ═══════════════════════════════════════════════════════════════

def draw_phase2(draw: ImageDraw.ImageDraw, frame_num: int, t: float) -> None:
    """Balões de cores frias subindo com brilho elíptico e cordinhas curvas."""
    p2 = progress_in_phase(frame_num, P2_START, P2_END)
    if p2 <= 0:
        return

    for bal in balloons:
        # Entrada escalonada por balão
        entry = clamp(
            (p2 - bal["phase_delay"]) / max(1e-4, 1.0 - bal["phase_delay"]),
            0.0, 1.0,
        )
        if entry <= 0:
            continue

        entry_eased = ease_out(entry)

        # Posição: sobe do fundo e oscila horizontalmente
        y_pos = bal["base_y"] - bal["base_y"] * entry_eased * 0.88
        x_pos = bal["base_x"] + math.sin(t * bal["sine_freq"] * 2.0 + bal["phase_delay"] * 6) * bal["sine_amp"]

        base_alpha = int(255 * bal["depth"] * entry_eased)
        size = bal["size"]
        bx, by = int(x_pos), int(y_pos)

        # Corpo do balão (elipse mais alta que larga)
        body_alpha = int(base_alpha * 0.65)
        draw.ellipse(
            [bx - size, by - int(size * 1.15), bx + size, by + int(size * 1.15)],
            fill=(*bal["color"], body_alpha),
        )

        # Brilho / reflexo elíptico (canto superior esquerdo)
        hl_x = bx + bal["hl_off"][0]
        hl_y = by + bal["hl_off"][1]
        hl_w = int(size * 0.45)
        hl_h = int(size * 0.3)
        hl_alpha = int(base_alpha * 0.55)
        draw.ellipse(
            [hl_x - hl_w, hl_y - hl_h, hl_x + hl_w, hl_y + hl_h],
            fill=(*C_WHITE_SOFT, hl_alpha),
        )

        # Cordinha curva do balão
        string_start_y = by + int(size * 1.15)
        string_end_y = string_start_y + int(bal["string_len"] * entry_eased)
        pts = []
        steps_n = 18
        for s in range(steps_n + 1):
            st = s / steps_n
            px = bx + math.sin(st * math.pi * 2.8 + bal["phase_delay"]) * 7 * entry_eased
            py = string_start_y + st * (string_end_y - string_start_y)
            pts.append((int(px), int(py)))
        if len(pts) >= 2:
            for i in range(len(pts) - 1):
                draw.line(
                    [pts[i], pts[i + 1]],
                    fill=(*C_GRAY_DARK, int(base_alpha * 0.35)),
                    width=1,
                )


# ═══════════════════════════════════════════════════════════════
#  FASE 3 — Bolo procedural com velas e chamas tremulantes
# ═══════════════════════════════════════════════════════════════

def draw_phase3(draw: ImageDraw.ImageDraw, frame_num: int, t: float) -> None:
    """Desenha bolo com camadas, cobertura, decorações, velas e chamas com flicker."""
    p3 = progress_in_phase(frame_num, P3_START, P3_END)
    if p3 <= 0:
        return

    entry = ease_in_out(p3)
    cx = WIDTH // 2
    base_y = int(HEIGHT * 0.82)

    # --- Prato do bolo (elipse) ---
    plate_rx = int(175 * entry)
    plate_ry = int(16 * entry)
    draw.ellipse(
        [cx - plate_rx, base_y - plate_ry, cx + plate_rx, base_y + plate_ry],
        fill=(*C_GRAY_DARK, int(210 * entry)),
    )
    # Borda do prato
    draw.ellipse(
        [cx - plate_rx, base_y - plate_ry, cx + plate_rx, base_y + plate_ry],
        outline=(*C_GRAY_MID, int(120 * entry)),
        width=2,
    )

    # --- Camadas do bolo ---
    layers_def = [
        {"w": 290, "h": 38, "y_off": 0, "color": C_RED_DEEP},
        {"w": 250, "h": 34, "y_off": -38, "color": (130, 18, 35)},
        {"w": 210, "h": 30, "y_off": -70, "color": C_RED_DEEP},
    ]

    top_of_top_layer = base_y + layers_def[-1]["y_off"] - layers_def[-1]["h"]

    for layer in layers_def:
        lw = int(layer["w"] * entry)
        lh = int(layer["h"] * entry)
        ly = base_y + layer["y_off"] * entry
        lx = cx - lw // 2
        alpha = int(220 * entry)
        # Corpo da camada
        draw.rounded_rectangle(
            [lx, ly - lh, lx + lw, ly],
            radius=int(5 * entry),
            fill=lerp_color(layer["color"], C_GRAY_DARK, 0.25 * (1 - entry)),
        )
        # Linha de cobertura no topo da camada
        frosting_c = lerp_color(C_RED_MID, layer["color"], 0.4)
        draw.rectangle(
            [lx, ly - lh, lx + lw, ly - lh + max(1, int(3 * entry))],
            fill=(*frosting_c, alpha),
        )
        top_of_top_layer = ly - lh

    # --- Glaceado no topo do bolo ---
    glaze_h = int(8 * entry)
    draw.ellipse(
        [cx - int(105 * entry), top_of_top_layer - glaze_h,
         cx + int(105 * entry), top_of_top_layer + glaze_h],
        fill=(*C_RED_MID, int(100 * entry)),
    )

    # --- Detalhes decorativos (pontos vermelhos) ---
    for di in range(3):
        dot_x = cx - 55 + di * 55
        dot_y = base_y - 4
        dot_r = int(3 * entry)
        draw.ellipse(
            [dot_x - dot_r, dot_y - dot_r, dot_x + dot_r, dot_y + dot_r],
            fill=(*C_RED_MID, int(180 * entry)),
        )

    # --- Velas ---
    candle_positions = [cx - 55, cx - 18, cx + 18, cx + 55]
    candle_colors = [C_WHITE_SOFT, (240, 230, 210), C_WHITE_SOFT, (240, 230, 210)]
    candle_heights = [55, 65, 50, 60]

    glow_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_layer)

    for ci, (cxp, chc, ch) in enumerate(zip(candle_positions, candle_colors, candle_heights)):
        cw = int(5 * entry)
        chh = int(ch * entry)
        candle_alpha = int(240 * entry)

        # Corpo da vela
        draw.rectangle(
            [cxp - cw, top_of_top_layer - chh, cxp + cw, top_of_top_layer],
            fill=(*chc, candle_alpha),
        )
        # Topo derretido
        draw.ellipse(
            [cxp - cw - 1, top_of_top_layer - chh - 2,
             cxp + cw + 1, top_of_top_layer - chh + 4],
            fill=(*C_WHITE_SOFT, candle_alpha),
        )

        # --- Chama com flicker ---
        flame_phase = (frame_num * 0.35 + ci * 1.9) % (2 * math.pi)
        flicker_h = chh * 0.5 * (0.65 + 0.35 * math.sin(flame_phase))
        flicker_w = cw * 0.85 * (0.65 + 0.35 * math.cos(flame_phase * 1.3))
        flame_cx = cxp
        flame_cy = top_of_top_layer - chh - flicker_h * 0.45

        # Chama externa (âmbar)
        flame_alpha = int(210 * entry)
        draw.ellipse(
            [flame_cx - flicker_w, flame_cy - flicker_h,
             flame_cx + flicker_w, flame_cy + flicker_h * 0.3],
            fill=(*C_AMBER, flame_alpha),
        )
        # Núcleo interno (mais claro)
        draw.ellipse(
            [flame_cx - flicker_w * 0.35, flame_cy - flicker_h * 0.55,
             flame_cx + flicker_w * 0.35, flame_cy + flicker_h * 0.15],
            fill=(*C_AMBER_SOFT, int(255 * entry)),
        )

        # Halo de luz (camada separada para blur)
        halo_r = int(50 * entry)
        halo_alpha = int(50 * entry * (0.6 + 0.4 * math.sin(flame_phase * 2.3)))
        glow_draw.ellipse(
            [flame_cx - halo_r, flame_cy - halo_r,
             flame_cx + halo_r, flame_cy + halo_r],
            fill=(*C_AMBER, halo_alpha),
        )

    # Aplica blur no halo e composita no canvas principal
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=18))
    # O glow_layer será retornado e composto no render_frame
    return glow_layer


# ═══════════════════════════════════════════════════════════════
#  FASE 4 — Título "FELIZ ANIVERSÁRIO" com typewriter e glow
# ═══════════════════════════════════════════════════════════════

def draw_phase4(draw: ImageDraw.ImageDraw, frame_num: int, t: float) -> Image.Image | None:
    """Texto surge letra por letra com glow (GaussianBlur) e linha decorativa."""
    p4 = progress_in_phase(frame_num, P4_START, P4_END)
    if p4 <= 0:
        return None

    entry = ease_in_out(p4)
    text = "FELIZ ANIVERSÁRIO"
    font_big = find_font(68, bold=True)

    # Quantos caracteres revelar
    chars_to_show = max(1, int(len(text) * entry))
    visible_text = text[:chars_to_show]

    # Medir texto para centralizar
    bbox = draw.textbbox((0, 0), visible_text, font=font_big)
    text_w = bbox[2] - bbox[0]
    tx = (WIDTH - text_w) // 2
    ty = int(HEIGHT * 0.32)

    text_alpha = int(255 * entry)

    # --- Glow: desenha texto em camada, aplica blur, compõe ---
    glow_canvas = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_canvas)
    glow_draw.text((tx, ty), visible_text, font=font_big, fill=(*C_AMBER, text_alpha))
    glow_layer = glow_canvas.filter(ImageFilter.GaussianBlur(radius=14))

    # --- Texto nítido ---
    draw.text((tx, ty), visible_text, font=font_big, fill=(*C_WHITE_SOFT, text_alpha))

    # --- Linha decorativa sob o título ---
    line_y = ty + int((bbox[3] - bbox[1]) * 1.2)
    line_max_w = text_w
    line_w = int(line_max_w * entry)
    line_alpha = int(180 * entry)
    draw.line(
        [tx, line_y, tx + line_w, line_y],
        fill=(*C_AMBER, line_alpha),
        width=2,
    )

    return glow_layer


# ═══════════════════════════════════════════════════════════════
#  FASE 5 — Frase bonita, confete, pulsar, flare final
# ═══════════════════════════════════════════════════════════════

def draw_phase5(draw: ImageDraw.ImageDraw, frame_num: int, t: float) -> None:
    """Frase com fade-in, confetes caindo, pulsar no brilho do texto e flare final."""
    p5 = progress_in_phase(frame_num, P5_START, P5_END)
    if p5 <= 0:
        return

    entry = ease_in_out(p5)

    # --- Frase principal ---
    phrase = "Que este novo ciclo venha com luz, calma"
    phrase2 = "e tudo o que o seu coração já sabe merecer."
    font_phrase = find_font(28, bold=False)
    font_phrase_sm = find_font(24, bold=False)

    # Fade-in da frase
    text_alpha = int(255 * entry)
    # Pulsar suave no brilho
    pulse = 0.85 + 0.15 * math.sin(t * 2.5)
    text_alpha = int(text_alpha * pulse)

    # Primeira linha
    bbox1 = draw.textbbox((0, 0), phrase, font=font_phrase)
    tw1 = bbox1[2] - bbox1[0]
    tx1 = (WIDTH - tw1) // 2
    ty1 = int(HEIGHT * 0.50)
    draw.text((tx1, ty1), phrase, font=font_phrase, fill=(*C_WHITE_SOFT, text_alpha))

    # Segunda linha
    bbox2 = draw.textbbox((0, 0), phrase2, font=font_phrase_sm)
    tw2 = bbox2[2] - bbox2[0]
    tx2 = (WIDTH - tw2) // 2
    ty2 = ty1 + (bbox1[3] - bbox1[1]) + 12
    draw.text((tx2, ty2), phrase2, font=font_phrase_sm, fill=(*C_WHITE_SOFT, text_alpha))

    # --- Confetes caindo ---
    for c in confetti:
        # Posição atual baseada no tempo
        cy = (c["y"] + c["speed"] * t) % (HEIGHT + 100) - 50
        cx = (c["x"] + c["drift"] * math.sin(t * 0.8 + c["x"] * 0.01)) % WIDTH
        ca = int(c["alpha"] * entry * 200)
        draw.rectangle(
            [cx - c["w"] // 2, cy - c["h"] // 2,
             cx + c["w"] // 2, cy + c["h"] // 2],
            fill=(*c["color"], ca),
        )

    # --- Flare final no final da animação ---
    flare_p = ease_in_out(clamp((p5 - 0.7) / 0.3, 0.0, 1.0))
    if flare_p > 0:
        flare_alpha = int(70 * flare_p)  # suave, para não apagar o texto
        flare_r = int(300 + 100 * flare_p)
        flare_cx = WIDTH // 2
        flare_cy = int(HEIGHT * 0.45)
        flare_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        flare_draw = ImageDraw.Draw(flare_layer)
        flare_draw.ellipse(
            [flare_cx - flare_r, flare_cy - flare_r,
             flare_cx + flare_r, flare_cy + flare_r],
            fill=(*C_AMBER, flare_alpha),
        )
        flare_layer = flare_layer.filter(ImageFilter.GaussianBlur(radius=60))
        # Retorna a camada para o render_frame compor sobre o overlay
        # (draw.bitmap pintaria o flare de branco/cinza, não de âmbar).
        return flare_layer
    return None


# ═══════════════════════════════════════════════════════════════
#  RENDERIZAÇÃO DE UM FRAME COMPLETO
# ═══════════════════════════════════════════════════════════════

def render_frame(frame_num: int) -> Image.Image:
    """Renderiza o frame completo com todas as fases e efeitos globais."""
    t = frame_num / FPS

    # Canvas base em RGB para desenho direto
    base = Image.new("RGB", (WIDTH, HEIGHT), C_BG)
    base_draw = ImageDraw.Draw(base)

    # Overlay RGBA para elementos transparentes e efeitos
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)

    # ── Fase 1: Fundo, estrelas, embers ──
    draw_phase1(base_draw, frame_num, t)

    # ── Fase 2: Balões ──
    draw_phase2(overlay_draw, frame_num, t)

    # ── Fase 3: Bolo ──
    glow_from_cake = draw_phase3(overlay_draw, frame_num, t)
    if glow_from_cake is not None:
        overlay = Image.alpha_composite(overlay, glow_from_cake)
        # alpha_composite cria uma nova imagem: o Draw precisa ser refeito,
        # senão as fases seguintes desenham na imagem antiga e somem.
        overlay_draw = ImageDraw.Draw(overlay)

    # ── Fase 4: Título ──
    glow_from_title = draw_phase4(overlay_draw, frame_num, t)
    if glow_from_title is not None:
        overlay = Image.alpha_composite(overlay, glow_from_title)
        overlay_draw = ImageDraw.Draw(overlay)

    # ── Fase 5: Frase, confete, flare ──
    flare_from_phase5 = draw_phase5(overlay_draw, frame_num, t)
    if flare_from_phase5 is not None:
        overlay = Image.alpha_composite(overlay, flare_from_phase5)

    # ── Compositar overlay sobre base ──
    result = Image.alpha_composite(base.convert("RGBA"), overlay)

    # ── Efeitos globais ──
    result = apply_vignette(result)
    result = add_grain(result, intensity=5)

    # Zoom sutil: 1.0 → 1.05 ao longo da animação
    zoom = 1.0 + 0.05 * (t / DURATION)
    result = apply_zoom(result, zoom)

    return result.convert("RGB")


# ═══════════════════════════════════════════════════════════════
#  SALVAR KEYFRAMES ISOLADOS
# ═══════════════════════════════════════════════════════════════

def save_keyframes(frame_num: int) -> None:
    """Salva keyframes nos pontos 1/4, 1/2, 3/4 e final da animação."""
    os.makedirs(KEYFRAME_DIR, exist_ok=True)
    kf_indices = [
        FRAMES_PER_KEYFRAME,
        FRAMES_PER_KEYFRAME * 2,
        FRAMES_PER_KEYFRAME * 3,
        TOTAL_FRAMES - 1,
    ]
    if frame_num in kf_indices:
        idx = kf_indices.index(frame_num)
        path = os.path.join(KEYFRAME_DIR, f"keyframe_{idx + 1:02d}_frame_{frame_num:04d}.png")
        frame_img = render_frame(frame_num)
        frame_img.save(path, "PNG")


# ═══════════════════════════════════════════════════════════════
#  COMPILAÇÃO DO VÍDEO MP4 (opcional, via opencv)
# ═══════════════════════════════════════════════════════════════

def compile_video() -> None:
    """Compila os frames em um vídeo MP4 usando OpenCV, se disponível."""
    if not VIDEO_AVAILABLE:
        print("\n[AVISO] opencv-python não está instalado.")
        print("         Para compilar o MP4, execute:")
        print("         pip install opencv-python")
        print("         e depois rode este script novamente.\n")
        return

    if not os.path.isdir(OUT_DIR):
        print(f"\n[ERRO] Pasta '{OUT_DIR}/' não encontrada.")
        print("       Gere os frames primeiro rodando o script.\n")
        return

    mp4_path = "feliz_aniversario.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(mp4_path, fourcc, FPS, (WIDTH, HEIGHT))

    print(f"\n[VIDEO] Compilando {TOTAL_FRAMES} frames em '{mp4_path}'...")

    for i in range(TOTAL_FRAMES):
        frame_path = os.path.join(OUT_DIR, f"frame_{i:04d}.png")
        if os.path.exists(frame_path):
            img = cv2.imread(frame_path)
            if img is not None:
                out.write(img)
            if i % FPS == 0 and i > 0:
                print(f"  ... {i}/{TOTAL_FRAMES} frames processados")
        else:
            print(f"  [AVISO] Frame {i} não encontrado, pulando.")

    out.release()

    if os.path.exists(mp4_path):
        size_mb = os.path.getsize(mp4_path) / (1024 * 1024)
        print(f"\n[VIDEO] Vídeo salvo: '{mp4_path}' ({size_mb:.1f} MB)")
    else:
        print(f"\n[ERRO] Falha ao criar o vídeo '{mp4_path}'.")


# ═══════════════════════════════════════════════════════════════
#  LOOP PRINCIPAL — GERAÇÃO DOS FRAMES
# ═══════════════════════════════════════════════════════════════

def main() -> None:
    """Função principal: gera todos os frames e opcionalmente compila o vídeo."""
    print("=" * 60)
    print("  Feliz Aniversário — Gerador de Animação")
    print("=" * 60)
    print(f"  Resolução : {WIDTH}x{HEIGHT}")
    print(f"  FPS       : {FPS}")
    print(f"  Duração   : {DURATION}s ({TOTAL_FRAMES} frames)")
    print(f"  Pasta     : '{OUT_DIR}/'")
    print("=" * 60)

    # Criar diretórios
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(KEYFRAME_DIR, exist_ok=True)

    start_time = time.time()

    for frame_num in range(TOTAL_FRAMES):
        # Renderizar o frame
        frame_img = render_frame(frame_num)

        # Salvar frame PNG
        frame_path = os.path.join(OUT_DIR, f"frame_{frame_num:04d}.png")
        frame_img.save(frame_path, "PNG")

        # Salvar keyframes isolados
        save_keyframes(frame_num)

        # Progresso no terminal a cada segundo (a cada FPS frames)
        if frame_num % FPS == 0 and frame_num > 0:
            elapsed = time.time() - start_time
            eta = (elapsed / frame_num) * (TOTAL_FRAMES - frame_num)
            print(
                f"  Frame {frame_num:04d}/{TOTAL_FRAMES}  "
                f"({frame_num / TOTAL_FRAMES * 100:.0f}%)  "
                f"elapsed: {elapsed:.0f}s  ETA: {eta:.0f}s"
            )

    total_time = time.time() - start_time
    print(f"\n[OK] {TOTAL_FRAMES} frames gerados em {total_time:.1f}s.")
    print(f"     Pasta '{OUT_DIR}/' contém todos os frames PNG.")
    print(f"     Pasta '{KEYFRAME_DIR}/' contém 4 keyframes isolados.")

    # Compilar vídeo se opencv estiver disponível
    if VIDEO_AVAILABLE:
        print("\n[INFO] opencv-python detectado. Compilando vídeo MP4...")
        compile_video()
    else:
        print("\n[INFO] opencv-python não instalado — pulando a compilação do MP4.")
        print("       Para gerar o vídeo, instale com:")
        print("       pip install opencv-python")
        print("       e depois chame a função compile_video() manualmente,\n"
              "       ou use este comando no terminal:")
        print("       ffmpeg -framerate 30 -i frames/frame_%04d.png -c:v libx264 -pix_fmt yuv420p feliz_aniversario.mp4")

    # ── Instruções finais ──
    print("\n" + "=" * 60)
    print("  INSTRUÇÕES")
    print("=" * 60)
    print(f"""
  1. Para rodar a animação novamente:
       python main.py

  2. Para gerar o vídeo MP4 (se opencv não estiver instalado):
       pip install opencv-python
       python main.py

  3. Ou use ffmpeg diretamente nos frames:
       ffmpeg -framerate {FPS} -i {OUT_DIR}/frame_%04d.png \\
              -c:v libx264 -pix_fmt yuv420p feliz_aniversario.mp4

  4. Para visualizar os keyframes isolados:
       ls {KEYFRAME_DIR}/

  5. Cada frame PNG está em '{OUT_DIR}/' como frame_XXXX.png.

  Paleta de cores: tons frios e escuros (preto, vermelho escuro,
  cinza escuro, branco suave e âmbar apenas nas chamas).
""")


# ═══════════════════════════════════════════════════════════════
#  PONTO DE ENTRADA
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    main()
