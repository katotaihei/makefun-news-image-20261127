[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/katotaihei/makefun-news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/katotaihei/makefun-news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

# 27 November 2026 — World News in One Image

Entry for make.fun competition `news-image-20261127`
("Sum up 27 November's world news in one image", $100).

## Run

```sh
python3 main.py   # writes entry.png in the current directory
                  # (and /output/entry.png when /output exists)
```

`main.py` is Python 3.13, standard library only, no network.
It draws the image pixel by pixel with its own tiny raster canvas
and 5x7 bitmap font, then encodes the PNG itself. There is no
randomness and no clock, so two runs write byte-identical files.
If `MAKEFUN_OUTPUT_DIR` is set, the PNG is written there first.

## What the image shows

A newspaper front page dated **Friday 27 November 2026** with
four main stories, all reported on that day:

1. **Thanksgiving storm hits US East Coast** — a powerful storm
   knocks out power for 724,000 people and cancels 400 flights;
   the 100th Macy's Thanksgiving Day Parade is postponed to
   Saturday, a first in its history.
2. **Trump to Putin: pull back** — the US presses Russia to end
   the war in Ukraine after talks with China.
3. **Kim vows nuclear expansion** — Pyongyang calls its nuclear
   status "irreversible".
4. **Zelensky warns of new mass strike** — Russia is planning a
   fresh attack "in coming days".

Stories were cross-checked across the day's reporting (NDTV,
The Standard, The Hindu, Straits Times, Al Jazeera, AP, CNN,
Manila Times, Qatar Tribune).

## License

MIT — see `LICENSE`.
