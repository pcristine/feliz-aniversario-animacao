# 🎂 Feliz Aniversário — Gerador de Animação

Animação de aniversário gerada 100% com código Python (Pillow + NumPy):
estrelas, balões subindo, bolo com velas tremulantes, título surgindo
letra por letra e uma frase final com confetes.

**Formato:** 1080×1350 (vertical, ideal para stories/feed) · 30 FPS · ~12 segundos · 360 frames PNG + MP4 opcional

## ▶️ Prévia animada

![Demonstração da animação](assets/gifs/demo.gif)

> O GIF acima é uma prévia leve (360×450). Rodando o código, você gera a
> animação completa em 1080×1350, com film-grain.

## 🖼️ Keyframes

| Início | Bolo e balões | Título | Final |
|---|---|---|---|
| ![Keyframe 1](assets/keyframes/keyframe_01_frame_0090.png) | ![Keyframe 2](assets/keyframes/keyframe_02_frame_0180.png) | ![Keyframe 3](assets/keyframes/keyframe_03_frame_0270.png) | ![Keyframe 4](assets/keyframes/keyframe_04_frame_0359.png) |

## 💻 Como usar no PC (VS Code)

1. Instale o **Python 3.10 ou mais novo** e o **Visual Studio Code**
   (com a extensão **Python**, da Microsoft — o VS Code sugere ela ao abrir a pasta).
2. Baixe esta pasta (botão **Code → Download ZIP** no GitHub, ou clone o repositório)
   e extraia, se for ZIP.
3. No VS Code: **Arquivo → Abrir Pasta** e selecione a pasta do projeto.
4. Abra o terminal do VS Code (**Terminal → Novo Terminal**) e instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

5. Rode a animação:

   ```bash
   python main.py
   ```

   No Windows, se `python` não funcionar, tente `py main.py`.

6. Resultado:
   - `frames/` — os 360 frames PNG (1080×1350)
   - `keyframes/` — 4 imagens de prévia
   - `feliz_aniversario.mp4` — só se o OpenCV estiver instalado (passo opcional abaixo)

### Gerar o GIF de demonstração

```bash
python gerar_gif.py
```

Isso recria `assets/gifs/demo.gif` e os keyframes de `assets/keyframes/`.

### Gerar o vídeo MP4 (opcional)

```bash
pip install opencv-python
python main.py
```

Ou, com os frames já gerados, usando ffmpeg:

```bash
ffmpeg -framerate 30 -i frames/frame_%04d.png -c:v libx264 -pix_fmt yuv420p feliz_aniversario.mp4
```

## 📱 Como usar no celular

O VS Code do navegador **edita** o código, mas não executa Python sozinho.
Você tem estas opções:

1. **Editar no celular (VS Code no navegador)**
   - Abra o repositório no GitHub pelo navegador e troque `github.com` por
     `github.dev` no endereço — abre o VS Code direto no celular para ver e editar.
   - Ou acesse [vscode.dev](https://vscode.dev) e abra a pasta do projeto.

2. **Executar no celular com ambiente online**
   - No GitHub, abra o repositório → botão **Code → Codespaces → Create codespace**.
     Isso abre um VS Code completo no navegador, com terminal para rodar
     `pip install -r requirements.txt` e `python main.py`.
     (Depende da disponibilidade do Codespaces na sua conta do GitHub.)

3. **Executar direto no Android**
   - Use um aplicativo Python, como o **Pydroid 3**, abra o `main.py`,
     instale `pillow` e `numpy` pelo pip do aplicativo e execute.
     A geração dos 360 frames pode demorar alguns minutos no celular.

## ✏️ Como personalizar

No começo do `main.py` você pode mudar:

- **Frase final:** procure por `phrase =` e `phrase2 =` na Fase 5.
- **Título:** procure por `text = "FELIZ ANIVERSÁRIO"` na Fase 4.
- **Cores:** a paleta fica nas constantes `C_BG`, `C_RED_DARK`, `C_AMBER` etc.
- **Tamanho e duração:** `WIDTH`, `HEIGHT`, `FPS` e `DURATION`.

## 📂 Estrutura da pasta

```text
feliz-aniversario-animacao/
├── main.py              # código principal da animação
├── gerar_gif.py         # gera o GIF de demonstração e os keyframes
├── requirements.txt     # dependências (Pillow e NumPy)
├── README.md            # este arquivo
├── .vscode/             # configurações prontas para o VS Code
└── assets/
    ├── gifs/
    │   └── demo.gif     # prévia animada
    └── keyframes/       # imagens de prévia
```

Feito pela Paula 💜
