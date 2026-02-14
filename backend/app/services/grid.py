from io import BytesIO

from PIL import Image, ImageDraw


def make_mock_grid(rows: int, cols: int, label_prefix: str) -> bytes:
    tile_w, tile_h = 512, 512
    canvas = Image.new('RGB', (cols * tile_w, rows * tile_h), color=(245, 245, 245))
    draw = ImageDraw.Draw(canvas)
    for r in range(rows):
        for c in range(cols):
            x1, y1 = c * tile_w, r * tile_h
            x2, y2 = x1 + tile_w - 1, y1 + tile_h - 1
            idx = r * cols + c + 1
            draw.rectangle((x1, y1, x2, y2), outline=(120, 120, 120), width=3)
            draw.text((x1 + 20, y1 + 20), f'{label_prefix} {idx}', fill=(20, 20, 20))
    bio = BytesIO()
    canvas.save(bio, format='PNG')
    return bio.getvalue()


def split_grid(image_bytes: bytes, rows: int, cols: int):
    src = Image.open(BytesIO(image_bytes)).convert('RGB')
    w, h = src.size
    tile_w = w // cols
    tile_h = h // rows
    out = []
    for r in range(rows):
        for c in range(cols):
            box = (c * tile_w, r * tile_h, (c + 1) * tile_w, (r + 1) * tile_h)
            crop = src.crop(box)
            bio = BytesIO()
            crop.save(bio, format='PNG')
            out.append(bio.getvalue())
    return out
