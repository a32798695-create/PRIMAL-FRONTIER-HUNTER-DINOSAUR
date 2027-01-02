#!/usr/bin/env python3
"""preview_foliage.py out.png name... : cards on a mid grey-green ground"""
import os
import sys

import numpy as np
from PIL import Image

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.scratch/foliage")
ns = sys.argv[2:]
cols = min(4, len(ns))
size = 520
rows = (len(ns) + cols - 1) // cols
sheet = Image.new("RGB", (cols * size, rows * size), (128, 140, 150))
for i, n in enumerate(ns):
    a = Image.open(os.path.join(D, n + "_a.png")).resize((size, size), Image.LANCZOS)
    sheet.paste(a.convert("RGB"), ((i % cols) * size, (i // cols) * size), a.split()[3])
sheet.save(sys.argv[1])
