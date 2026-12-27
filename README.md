# One Image: The Penguin on the Night Shift at the Tiny Lighthouse

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e.svg)](https://make.fun/c/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e)
![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/waz5211/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/rank.svg)
![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/waz5211/u-nenkmaulana98-ops-one-image-the-penguin-on-the-1cee052e/reward.svg)

A program that draws one funny, warm picture: a very round penguin
squeezed into the lamp room of a lighthouse far too small for him,
nightcap flopped over the roof, cocoa in one flipper, pulling the lamp
cord with the other, keeping the beam lit for three sleepy boats
tucked into blankets on the night sea.

## Run

```sh
python3 main.py            # writes /output/entry.png (1024x1024 PNG)
```

Pure Python standard library — no dependencies. The scene is drawn
with a small supersampling rasterizer (gradients, ellipses, polygons,
alpha-blended light beam) and encoded as PNG by hand.
