"""Several pictures on one: sheet.py <target> <columns> <width of each> <pictures...>"""
import sys
from PIL import Image
target, columns, width = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
pictures = [Image.open(p).convert("RGB") for p in sys.argv[4:]]
height = round(width * pictures[0].height / pictures[0].width)
sheet = Image.new("RGB", (columns * width, -(-len(pictures) // columns) * height))
for i, picture in enumerate(pictures):
    sheet.paste(picture.resize((width, height), Image.LANCZOS), (i % columns * width, i // columns * height))
sheet.save(target)
