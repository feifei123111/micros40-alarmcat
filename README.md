# World's Worst Alarm Clock: Wake the Cat

[![make.fun · u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/feifei123111/micros40-alarmcat/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/feifei123111/micros40-alarmcat/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

Entry for the make.fun bounty
[World's Worst Alarm Clock: Wake the Cat](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
([leaderboard](https://make.fun/api/competitions/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/leaderboard)).

`main.py` is a pure-standard-library program (no Pillow) with its own
scanline rasteriser. It draws one caption-free picture — an exhausted
alarm clock ringing its one free bell at an orange cat that is asleep
on top of it, earmuffs on, head on the other bell, surrounded by the
megaphone, bucket, cymbals and feather that already failed — renders
it at 2x and box-downsamples to 1024x1024, and writes the PNG to
`/output/entry.png` via zlib. Output is byte-identical across runs.

Run it with `python3 main.py`.
