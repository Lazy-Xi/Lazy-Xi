"""Two small CSS animations on the 53 × 7 contribution grid."""


def motion(name, points):
    steps = "".join(
        f"{time:.3f}%{{transform:translate({x:g}px,{y:g}px)}}"
        for time, x, y in points
    )
    return f"@keyframes {name}{{{steps}}}"


def breakout(grid):
    # Clear exposed bricks from the bottom up, alternating direction per row.
    bricks = [(x, y) for (x, y), level in grid.items() if level]
    bricks.sort(key=lambda p: (-p[1], p[0] if p[1] % 2 else -p[0]))
    hits = [(24 + 16*x, 27 + 16*y) for x, y in bricks[:25]]
    if not hits:
        hits = [(200, 6), (680, 6)]

    # Each leg starts on the paddle, reaches a brick, then returns.
    # Center the paddle between consecutive targets, including at the loop.
    paddles = [max(42, min(838, (x + hits[i-1][0]) / 2)) for i, (x, _) in enumerate(hits)]
    duration = max(8, 1.4 * len(hits))
    ball, paddle, rules = [], [], []
    for i, (x, y) in enumerate(hits):
        start = i * 100 / len(hits)
        impact = (i + .5) * 100 / len(hits)
        ball.extend([(start, paddles[i], 167), (impact, x, y)])
        paddle.append((start, paddles[i], 172))
        if bricks:
            col, row = bricks[i]
            rules.append(
                f"#c{row*53+col}{{animation:hit{i} {duration}s steps(1) infinite}}"
                f"@keyframes hit{i}{{{impact:.3f}%{{fill:#ffb25b}}"
                f"{impact + 12/duration:.3f}%{{fill:var(--empty)}}}}"
            )

    css = (
        ":root{--empty:#ebedf0}@media(prefers-color-scheme:dark){:root{--empty:#1b232e}}"
        f".ball{{animation:volley {duration}s linear infinite}}"
        f".paddle{{animation:slide {duration}s ease-in-out infinite}}"
        + motion("volley", ball) + motion("slide", paddle) + "".join(rules)
    )
    art = f"""
    <g class="paddle" style="transform:translate({paddles[0]}px,172px)">
      <rect x="-38" width="76" height="11" rx="4" fill="#7261ce"/>
      <rect x="-27" width="54" height="8" fill="#47c6ac"/>
      <path fill="#9bf8d7" d="M-27 0h54v3h-54z"/>
    </g>
    <g class="ball" style="transform:translate({paddles[0]}px,167px)">
      <circle r="6" fill="#da6845"/><circle cy="-1" r="4.5" fill="#ffc261"/>
      <circle cx="-1" cy="-2" r="1.7" fill="#fff6cb"/>
    </g>"""
    return css, art


def runner(grid):
    # Put chips under active weeks. Leave room for the cat to land.
    weeks = sorted({x for (x, _), level in grid.items() if level})
    chips = []
    for week in weeks:
        if 3 <= week <= 49 and (not chips or week - chips[-1] >= 9):
            chips.append(week)

    jumps = [(0, -40, 170)]
    obstacles = []
    for week in chips:
        center = 24 + 16 * week
        for offset in range(-64, 65, 16):
            x = center + offset
            jumps.append(((x + 40) / 9.6, x, 118 + 52 * (offset / 64)**2))
        obstacles.append(f"""
        <g transform="translate({center} 149)">
          <path stroke="#aa93be" stroke-width="4" stroke-dasharray="3 3" d="M-15 5h30m-30 11h30"/>
          <rect x="-11" width="22" height="21" rx="3" fill="#493e6a"/>
          <rect x="-8" y="2" width="16" height="15" rx="2" fill="#736598"/>
          <circle cx="-5" cy="6" r="2" fill="#9cf3c6"/>
        </g>""")
    jumps.append((100, 920, 170))
    css = motion("jump", jumps) + """
      .cat{animation:jump 12s linear -3s infinite}
      .feet{animation:stride .32s steps(1) infinite}
      .back{animation-delay:-.16s}
      @keyframes stride{50%{opacity:0}}
    """
    art = """
    <path d="M16 171H864M16 181h90l8-8h50l8 8h158m100 0h240l8-8h50l8 8h128"
          stroke="#699e9e" stroke-width="2" fill="none"/>
    <path d="M16 177h848" stroke="#699e9e" stroke-opacity=".5" stroke-dasharray="3 7"/>
    """ + "".join(obstacles) + """
    <g class="cat"><g transform="scale(2) translate(-14 -19)" shape-rendering="crispEdges">
      <path class="feet" fill="#d5773d" d="M5 14h5v3H8v2H3v-2h2zm11 0h5v2h3v3h-5v-2h-3z"/>
      <path class="feet back" fill="#d5773d" d="M7 14h4v3h2v2H8v-2H7zm10 0h4v2h-2v3h-5v-2h3z"/>
      <path fill="#512e46" d="M0 3h4v3h2v2h2V7h7V1h3v2h2v1h3V2h2V1h2v6h1v6h-2v2h-4v1H7v-2H5v-3H3V9H1V7H0z"/>
      <path fill="#ffa44f" d="M1 4h2v3h2v2h3V8h8V3h1v1h2v1h5V4h1V3h1v5h1v4h-2v2h-4v1H8v-2H6v-3H4V9H2V7H1z"/>
      <path fill="#d76039" d="M9 8h2v3H9zm4 0h2v3h-2zm6-3h2v2h-2zm3 0h2v2h-2z"/>
      <path fill="#ffedbd" d="M1 4h2v2H1zm9 9h8v-2h3v1h2v-2h4v2h-2v2h-4v1H10z"/>
      <path fill="#412341" d="M20 8h2v2h-2zm6 1h2v2h-2z"/>
      <path fill="#ff7c70" d="M18 10h2v1h-2z"/>
    </g></g>"""
    return css, art
