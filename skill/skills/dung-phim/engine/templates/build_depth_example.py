#!/usr/bin/env python3
"""WORKED EXAMPLE of the depth style (sample product, first 9.8 s). Copy, then rewrite DUR and the beats.
Usage: build.py <project>   (after scripts/prep.py and depth/matte.py). Every time = the START of the spoken word."""
import os, sys
sys.path.insert(0, os.path.expanduser("S/engine/depth"))
from film import Film
P = sys.argv[1]; DUR = 9.8
f = Film(P, DUR, tone="light", bgm="assets/audio/bgm.wav" if os.path.exists(f"{P}/assets/audio/bgm.wav") else None)
IMG = [f"assets/img/p{i}.jpg" for i in range(1, 6)]

# 1  "Xe nhỏ hơn nhưng mà ngồi rộng hơn"
f.arc(.06, 2.2)
f.ring_word(.10, 2.3, "Xe nhỏ hơn", -43, size=74, dim_at=1.42)
f.ring_word(.62, 2.3, "nhưng mà ngồi", 47, size=74, dim_at=1.42)
f.orbit(1.12, 2.3, IMG)
f.title(1.42, 2.22, "", "rộng hơn", size=250, frm="y")
# 2  "cắt giảm option, nhưng lại tăng giá trị"
f.title(2.15, 3.18, "cắt giảm", "option", key_t=2.66, size=290, frm="-x")
f.toggle(2.70, 4.62, "Option", "Giá trị", flip_t=4.01)
f.title(3.16, 4.72, "nhưng lại tăng", "giá trị", key_t=4.01, size=265, frm="x")
f.rise(3.70, 4.72)
# 3  "Nghe rất vô lý"
f.search(4.72, 6.02, "xe nhỏ hơn mà rộng hơn?", typed_by=5.55)
f.title(4.75, 6.04, "nghe rất", "vô lý?", key_t=5.20, size=290, frm="y", sfx="pop")
# 4  "nhưng đó là trải nghiệm thực tế"
f.ribbon(6.06, 7.62)
f.title(6.10, 7.52, "trải nghiệm", "thực tế", key_t=6.48, size=290, frm="-x")
# 5  "Thương hiệu Sản phẩm"
f.title(7.60, DUR, "Thương hiệu", "MẪU", key_t=8.13, size=430, small_size=84, frm="y", sfx="impact-bass-1")
f.html("ui", "All New", 8.57, DUR, '<div id="u" class="h glassd" style="position:absolute;left:345px;top:1240px;width:390px;height:124px;border-radius:62px;text-align:center;font-family:PFD;font-style:italic;font-weight:600;font-size:72px;line-height:112px">All New</div>',
       "IN('#u',0,{y:140,d:.55});", follow=False)
f.sfx(8.13, "riser"); f.sfx(8.6, "sparkle")

# camera: pull out of frame 1, fly through the ring words, breathe, push on the reveal
f.camera(0, z=300, x=-40, y=150); f.camera(.95, z=0, e="out")
f.camera(1.75, z=40, x=-40, y=60, e="sine"); f.camera(2.42, z=430, x=-40, y=60, e="io"); f.camera(3.25, z=60, x=-40, y=60, e="io")
f.camera(4.60, z=130, x=-40, y=60, e="sine"); f.camera(5.15, z=0, e="io"); f.camera(6.0, z=60, x=-60, y=60, e="sine")
f.camera(6.55, z=0, e="io"); f.camera(7.7, z=50, x=-60, y=0, e="sine"); f.camera(8.13, z=190, x=-60, y=-20, e="in"); f.camera(8.75, z=60, x=-40, y=-20, e="out"); f.camera(DUR, z=110, x=-40, y=-20, e="sine")
f.write()
