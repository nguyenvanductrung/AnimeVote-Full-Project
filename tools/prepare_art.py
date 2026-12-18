"""Prepare the original, generated editorial artwork for Android resources."""
from pathlib import Path
from PIL import Image
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("hero")
parser.add_argument("covers")
parser.add_argument("products")
args = parser.parse_args()
out = Path(__file__).resolve().parents[1] / "Android/app/src/main/res/drawable-nodpi"
out.mkdir(parents=True, exist_ok=True)
with Image.open(args.hero) as image:
    image.thumbnail((1200, 800))
    image.convert("RGB").save(out / "editorial_rooftop.webp", quality=87)
for source, cols, rows, prefix in [(args.covers, 3, 2, "editorial_cover"),
                                  (args.products, 2, 2, "merch_studio")]:
    with Image.open(source) as image:
        w, h = image.size
        for row in range(rows):
            for col in range(cols):
                tile = image.crop((col*w//cols, row*h//rows, (col+1)*w//cols, (row+1)*h//rows))
                tile.thumbnail((480, 480))
                tile.convert("RGB").save(out / f"{prefix}_{row*cols+col}.webp", quality=86)
