#!/usr/bin/env bash
set -eu
mkdir -p src test
cat > package.json <<'SCAFFOLD_EOF'
{
  "name": "fruit-cart",
  "private": true,
  "scripts": { "test": "node --test" }
}
SCAFFOLD_EOF

cat > src/cart.js <<'SCAFFOLD_EOF'
function createCart(names = []) {
  const items = [...names]
  let count = items.length
  return {
    items: () => [...items],
    count: () => count,
    add(name) {
      items.push(name)
      count = items.length
    },
    remove(name) {
      const index = items.indexOf(name)
      if (index >= 0) items.splice(index, 1)
    },
  }
}

module.exports = { createCart }
SCAFFOLD_EOF

cat > test/cart.test.js <<'SCAFFOLD_EOF'
const { test } = require('node:test')
const assert = require('node:assert')
const { createCart } = require('../src/cart')

test('adding an item raises the count', () => {
  const cart = createCart(['apple'])
  cart.add('pear')
  assert.deepStrictEqual(cart.items(), ['apple', 'pear'])
  assert.strictEqual(cart.count(), 2)
})
SCAFFOLD_EOF

python3 - <<'SCAFFOLD_EOF'
import subprocess

W, H, FPS = 360, 640, 15
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "C": "01111 10000 10000 10000 10000 10000 01111",
    "E": "11111 10000 10000 11110 10000 10000 11111", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "R": "11110 10001 10001 11110 10100 10010 10001", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "3": "11110 00001 00001 01110 00001 00001 11110",
}


def rect(px, x, y, w, h, color):
    for row in range(y, y + h):
        px[(row * W + x) * 3:(row * W + x + w) * 3] = bytes(color) * w


def text(px, x, y, string, color, size=4):
    for char in string:
        for r, line in enumerate(FONT.get(char, "").split()):
            for c, bit in enumerate(line):
                if bit == "1":
                    rect(px, x + c * size, y + r * size, size, size, color)
        x += 6 * size


def screen(items, pressed=None):
    px = bytearray(b"\xff" * (W * H * 3))
    rect(px, 0, 0, W, 70, (20, 40, 80))
    text(px, 20, 22, "CART", (255, 255, 255))
    for i, name in enumerate(items):
        y = 110 + i * 90
        text(px, 20, y + 14, name, (20, 20, 20))
        rect(px, 190, y, 150, 56, (120, 20, 20) if name == pressed else (210, 60, 60))
        text(px, 200, y + 18, "REMOVE", (255, 255, 255), 3)
    rect(px, 0, H - 100, W, 2, (180, 180, 180))
    text(px, 20, H - 70, "COUNT 3", (20, 20, 20), 5)
    return bytes(px)


ALL = ["APPLE", "PEAR", "PLUM"]
shots = [(2.0, ALL, None), (0.4, ALL, "PLUM"), (2.0, ALL[:2], None), (0.4, ALL[:2], "PEAR"), (2.4, ALL[:1], None)]
raw = b"".join(screen(items, pressed) * round(seconds * FPS) for seconds, items, pressed in shots)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                "-i", "-", "-pix_fmt", "yuv420p", "cart-bug.mp4"], input=raw, check=True)
SCAFFOLD_EOF

git init -q
git add -A
git -c user.name=dev -c user.email=dev@example.com -c commit.gpgsign=false commit -qm "Initial import"
