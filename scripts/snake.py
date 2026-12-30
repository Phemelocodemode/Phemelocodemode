"""Draw a snake that eats my GitHub contributions. Usage: snake.py <user> <out.svg> (needs the gh CLI signed in)."""
import json
import subprocess
import sys

user, out = sys.argv[1], sys.argv[2]
QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
weeks{contributionDays{weekday contributionLevel}}}}}}"""
raw = subprocess.run(["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"u={user}"],
                     capture_output=True, text=True, check=True).stdout
weeks = json.loads(raw)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
SHADE = {"NONE": "#26372f", "FIRST_QUARTILE": "#4a6a5a", "SECOND_QUARTILE": "#6a937e",
         "THIRD_QUARTILE": "#8fb8a0", "FOURTH_QUARTILE": "#c9e0d2"}
cells = {(x, d["weekday"]): d["contributionLevel"] for x, w in enumerate(weeks) for d in w["contributionDays"]}
food = {c for c, level in cells.items() if level != "NONE"}

# Walk to the nearest food until it is all gone, then leave on the right.
head, path, eaten, left = (-6, 3), [(-6, 3)], {}, set(food)


def walk(to):
    global head
    while head != to:
        x, y = head
        head = (x + (to[0] > x) - (to[0] < x), y) if x != to[0] else (x, y + (to[1] > y) - (to[1] < y))
        path.append(head)
        if head in left:
            left.discard(head)
            eaten[head] = len(path) - 1


while left:
    walk(min(left, key=lambda c: (abs(c[0] - head[0]) + abs(c[1] - head[1]), c)))
walk((len(weeks) + 6, head[1]))

STEP, PAUSE = 0.16, 12                      # seconds per square, squares to wait before starting again
total = len(path) + PAUSE
pct = lambda i: f"{100 * i / total:.2f}%"
pos = lambda c: (24 + c[0] * 15.8, 24 + c[1] * 15.8)
corners = [i for i in range(len(path)) if i in (0, len(path) - 1)
           or (path[i][0] - path[i-1][0], path[i][1] - path[i-1][1]) != (path[i+1][0] - path[i][0], path[i+1][1] - path[i][1])]
frame = lambda i: "transform:translate({:.1f}px,{:.1f}px)".format(*pos(path[i]))
css = ["@keyframes go{" + "".join(f"{pct(i)}{{{frame(i)}}}" for i in corners) + f"100%{{{frame(-1)}}}}}"]
squares = []
for c, level in cells.items():
    x, y = pos(c)
    extra = ""
    if c in eaten:
        n = len(css)
        css.append(f"@keyframes e{n}{{0%,{pct(eaten[c])}{{fill:{SHADE[level]}}}{pct(eaten[c] + .5)},99%{{fill:{SHADE['NONE']}}}}}")
        extra = f' style="animation:e{n} {total * STEP:.1f}s linear infinite"'
    squares.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="12" height="12" rx="3" fill="{SHADE[level]}"{extra}/>')
body = [f'<rect class="s" x="{i * .6:.1f}" y="{i * .6:.1f}" width="{12 - i * 1.2:.1f}" height="{12 - i * 1.2:.1f}" rx="4" '
        f'style="animation-delay:{i * STEP:.2f}s"/>' for i in range(5)]
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 152" role="img" aria-label="A snake eating my GitHub contributions">
<style>
.s{{fill:#f0b65a;transform:translate(-90px,70px);animation:go {total * STEP:.1f}s linear infinite}}
@media (prefers-reduced-motion:reduce){{.s,rect{{animation:none!important}}}}
{chr(10).join(css)}
</style>
<clipPath id="c"><rect x="1" y="1" width="878" height="150" rx="14"/></clipPath>
<rect x="1" y="1" width="878" height="150" rx="14" fill="#1c2823" stroke="#34493f"/>
<g clip-path="url(#c)">{"".join(squares)}
{"".join(reversed(body))}</g>
</svg>
''')
print(f"{len(food)} days with contributions, one round takes {total * STEP:.0f} seconds")
