# Titles: small line → key word → support line

Timing and movement are taken from it; fonts and colours stay ours.
Code: `engine/text/lockup.py`. In a depth film: `F.lockup(start, end, preset, small, key, sub, key_t=…)`. In a map film: `F.title(start, end, preset, small, key, sub)`.

**Beats:** small line at 0, key word 0.24 s later (or exactly on its spoken word: `key_t`), support line 0.26 s after that, still for the rest, out in 0.3 s with the last line first.
The key word is 2.5-4 times the small line and carries the only gradient and glow. One key idea per title.

| Preset | Movement | Use for |
| --- | --- | --- |
| `nang-len` | key rises out of its line | default opening, project name |
| `tha-xuong` | small line written, key falls into place | result, "thành…" |
| `luot-ngang` | sideways glide with blur | change of topic, direction, travel |
| `gian-chu` | wide letters close up | calm, luxury |
| `quet-sang` | light sweeps and leaves the letters | question, reveal |
| `loe-sang` | flash of light | the peak: product name, price. Once per film |
| `nay-chu` | letters spring one by one | fun, travel, event |
| `ghep-doi` | two halves of the word join | comparison, "A gặp B" |
| `so-lon` | big number stamps down, words slide out from behind it (`num=`) | price, area, years |
| `nhan-tem` | support line on a solid bar | place, floor, category |
| `ve-icon` | icon draws itself (`icon=` nha, ghim, lich) | address, date |
| `but-ky` | small line written by hand, key brightens slowly | people, wedding, emotional event |

- Never the same preset twice in a row; 3-5 different ones in a 30-60 s film.
- `font`: heavy (Be Vietnam Pro), serif (Playfair italic), anton (numbers). Tones: xanh, vang, trang, cam, ngoc; one tone per film.
- A long key word: lower `size` until it is under 920 px wide. Anton and stacked accents need the built-in gap: do not tighten it.
