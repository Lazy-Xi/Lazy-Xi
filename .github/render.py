"""Render one contribution animation. Only the output SVG is published."""

import json
import secrets
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from games import breakout, runner

ARCADE = ("lifegrid", "snake", "matrix", "defrag")
MODES = ("classic", "breakout", "runner", *ARCADE)
# Keep the original raw URL working, including before the first rotation.
OUTPUT = Path("dist/github-contribution-grid-snake.svg")
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
LIGHT = ("#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39")
DARK = ("#1b232e", "#0e4429", "#006d32", "#26a641", "#39d353")


def choose(previous: Path) -> str:
    last = None
    if previous.exists():
        last = ET.parse(previous).getroot().get("data-mode", "classic")
    return secrets.choice([mode for mode in MODES if mode != last])


def calendar_grid(calendar):
    # GitHub can return partial weeks at either end. Keep the last 53 columns.
    weeks = calendar["weeks"][-53:]
    if len(weeks) < 52:
        raise ValueError("Incomplete contribution calendar")
    grid = {}
    for x, week in enumerate(weeks, 53 - len(weeks)):
        for day in week["contributionDays"]:
            grid[x, day["weekday"]] = LEVELS.index(day["contributionLevel"])
    return grid


def arcade_frames(mode, login, calendar):
    """Use README Arcade's renderers without giving them a credential."""
    from readme_arcade.config import load_config
    from readme_arcade.modes import defrag, lifegrid, matrix, snake

    renderer = {"lifegrid": lifegrid, "snake": snake, "matrix": matrix, "defrag": defrag}[mode]
    with TemporaryDirectory() as folder:
        config = load_config(Path(folder) / "defaults.json")
        config[mode]["holdFrames"] = 10
        files = renderer.render(login, config, calendar, Path(folder))
        # Pair the frame colors so one file responds to the visitor's theme.
        themes = {}
        for path in files:
            cells = ET.parse(path).findall(".//{*}rect/{*}animate")
            if len(cells) != 53 * 7:
                raise ValueError("Unexpected README Arcade grid")
            themes[path.stem.endswith("-dark")] = [c.get("values").split(";") for c in cells]
        return list(zip(themes[False], themes[True], strict=True))


def arcade(mode, login, calendar, grid):
    frames = arcade_frames(mode, login, calendar)
    palette = {}
    css = []

    def color(pair):
        return f"var(--p{palette.setdefault(pair, len(palette))})"

    # The unanimated grid is the real calendar. Hold it for 3s before the
    # login and arcade sequence. Reuse one keyframe for each run of a color.
    for i, (light, dark) in enumerate(frames):
        x, y = i % 53, i // 53
        if (x, y) not in grid:
            continue
        changes = []
        previous = None
        for n, pair in enumerate(zip(light, dark, strict=True)):
            if previous != pair:
                at = 10 + 90 * n / len(light)
                changes.append(f"{at:.2f}%{{fill:{color(pair)}}}")
                previous = pair
        css.append(f"#c{i}{{animation:k{i} 30s steps(1) infinite}}")
        css.append(f"@keyframes k{i}{{{''.join(changes)}}}")

    def colors(theme):
        return "".join(f"--p{idx}:{pair[theme]};" for pair, idx in palette.items())

    rules = ":root{" + colors(0) + "}@media(prefers-color-scheme:dark){:root{" + colors(1) + "}}"
    return rules + "".join(css), ""


def render(mode, login):
    if mode == "classic":
        svg = Path("snake.svg").read_text(encoding="utf-8")
        css = (
            "@media(prefers-color-scheme:dark){:root{--ce:#161b22;--cs:#ffc179;"
            "--c0:#161b22;--c1:#0e4429;--c2:#006d32;--c3:#26a641;--c4:#39d353}}"
            "@media(prefers-reduced-motion:reduce){.c,.s,.u{animation:none!important}.s,.u{display:none}}"
        )
        if "</style>" not in svg:
            raise ValueError("Unrecognized Platane/snk output")
        return svg.replace("<svg ", '<svg data-mode="classic" ', 1).replace("</style>", css + "</style>", 1)

    calendar = json.loads(Path("calendar.json").read_text(encoding="utf-8"))
    grid = calendar_grid(calendar)
    if mode in ARCADE:
        css, art = arcade(mode, login, calendar, grid)
    else:
        css, art = {"runner": runner, "breakout": breakout}[mode](grid)

    def fills(palette):
        return "".join(f".l{i}{{fill:{color}}}" for i, color in enumerate(palette))

    cells = "".join(
        f'<rect id="c{y*53+x}" class="l{level}" x="{x*16+18}" y="{y*16+10}" width="12" height="12" rx="2"/>'
        for (x, y), level in grid.items()
    )
    height = 128 if mode in ARCADE else 192
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" data-mode="{mode}" '
        f'width="880" height="{height}" viewBox="0 0 880 {height}">'
        f'<title>GitHub contributions · {mode}</title><style>{fills(LIGHT)}'
        f'@media(prefers-color-scheme:dark){{{fills(DARK)}}}'
        f'@media(prefers-reduced-motion:no-preference){{{css}}}'
        '@media(prefers-reduced-motion:reduce){.game{display:none}}'
        f'</style>{cells}<g class="game">{art}</g></svg>'
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["--choose"]:
        selected = choose(Path("previous.svg"))
        print(f"mode={selected}")
        print(f"arcade={str(selected in ARCADE).lower()}")
    else:
        mode, login = sys.argv[1:]
        svg = render(mode, login)
        ET.fromstring(svg)
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_text(svg, encoding="utf-8")
