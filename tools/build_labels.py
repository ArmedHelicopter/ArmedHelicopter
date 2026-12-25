# -*- coding: utf-8 -*-
"""Draws the three exhibit niches in the README as SVG, one light and one dark file each.

Text is converted to outlines, because an SVG loaded through <img> cannot load web fonts.

    python tools/build_labels.py --font NotoSerifSC-VF.ttf
"""
import argparse
import math
import random
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

W, H = 268, 366
XL, XR, SPRING, BASE, R = 16, 252, 170, 262, 160
THEMES = {
    'day': dict(niche='#f6f0e3', line='#22385a', gold='#a97f2c', name='#14294a', text='#56606f'),
    'night': dict(niche='#0e1a33', line='#e6dcc6', gold='#e0bb6a', name='#f3ead7', text='#a3adbd'),
}


def arch(xl, xr, spring, base, r):
    """Pointed arch outline: two arcs of radius r meeting over the middle."""
    half = (xr - xl) / 2
    apex = spring - math.sqrt(r * r - (r - half) ** 2)
    return (f'M{xl} {base}V{spring}A{r} {r} 0 0 1 {xl + half:g} {apex:.2f}'
            f'A{r} {r} 0 0 1 {xr} {spring}V{base}')


def polyline(points):
    return 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in points)


class Outliner:
    def __init__(self, path, weight):
        font = instantiateVariableFont(TTFont(path), {'wght': weight})
        self.glyphs, self.cmap = font.getGlyphSet(), font.getBestCmap()
        self.upm = font['head'].unitsPerEm

    def centered(self, text, y, size, spacing=0.0):
        scale = size / self.upm
        names = [self.cmap[ord(ch)] for ch in text]
        width = sum(self.glyphs[n].width * scale + spacing for n in names) - spacing
        assert width < W - 8, f'{text!r} is {width:.0f}px wide'
        x = (W - width) / 2
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f'{v:.2f}'.rstrip('0').rstrip('.'))
        for n in names:
            self.glyphs[n].draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
            x += self.glyphs[n].width * scale + spacing
        return pen.getCommands()


def research_loop():
    """Three rooms, one thread: propose, run under lock, audit."""
    first = 'M134 73C134 98 92 84 92 105V114C92 131 134 116 134 131'
    second = 'M134 170C134 187 176 171 176 188V197C176 211 134 200 134 213'
    body = f'''
<g clip-path="url(#niche)">
  <path d="M0 106H86M98 106H268M0 113H86M98 113H268M86 106V113M98 106V113"/>
  <path d="M0 189H170M182 189H268M0 196H170M182 196H268M170 189V196M182 189V196"/>
</g>
<path d="M120 37H142L149 44V71H120ZM142 37V44H149M126 51H142M126 57H142M126 63H136"/>
<path d="M118 147H150V168H118ZM125 147V143A9 9 0 0 1 143 143V147"/>
<circle class="g" cx="134" cy="156" r="2.6"/><path class="g" d="M134 158.6V163"/>
<path d="M134 214V249M122 249H146M106 221H162M106 221L97 238M106 221L115 238M162 221L153 238M162 221L171 238M95 238A11 7 0 0 0 117 238ZM151 238A11 7 0 0 0 173 238Z"/>
<path class="g thread" d="{first}{second}"/>
<circle class="spark" r="3" style="offset-path:path('{first}')"/>
<circle class="spark later" r="3" style="offset-path:path('{second}')"/>'''
    css = '''
.thread{stroke-dasharray:2 4}
.spark{fill:var(--gold);stroke:none;opacity:0}
@media (prefers-reduced-motion:no-preference){.spark{animation:go 9s ease-in-out infinite}.later{animation-delay:4s}}
@keyframes go{0%{offset-distance:0%;opacity:0}5%{opacity:1}34%{offset-distance:100%;opacity:1}40%,100%{offset-distance:100%;opacity:0}}'''
    return body, css


def hankel():
    """Noisy tape in, Hankel matrix (equal values along each anti-diagonal), clean stereo pair out."""
    def tone(x):
        return math.sin(x / 11.0) * 0.72 + math.sin(x / 5.5 + 0.6) * 0.28

    rng = random.Random(1955)
    noisy = polyline([(x, 88 + 9 * tone(x) + rng.uniform(-9, 9))
                      for x in [57 + 1.5 * i for i in range(104)]])
    left, right = (polyline([(x, y + 8 * tone(x)) for x in range(40, 229, 2)]) for y in (225, 240))
    rows, cols, s = 7, 12, 12
    x0, y0 = (W - cols * s) / 2, 116
    cells = []
    for k in range(rows + cols - 1):
        level = 0.10 + 0.55 * abs(tone(60 + k * 9))
        d = ''.join(f'M{x0 + (k - r) * s + 1:g} {y0 + r * s + 1:g}h{s - 2}v{s - 2}h-{s - 2}z'
                    for r in range(rows) if 0 <= k - r < cols)
        cells.append(f'<path class="c" style="--o:{level:.2f};animation-delay:{k * 0.11 - 6:.2f}s" d="{d}"/>')
    body = f'''
<path class="thin" d="{noisy}"/>
{"".join(cells)}
<path class="g" d="{left}"/><path class="g" d="{right}" opacity=".6"/>'''
    css = '''
.thin{stroke-width:.8;opacity:.75}
.c{stroke:none;fill:var(--line);opacity:var(--o)}
@media (prefers-reduced-motion:no-preference){.c{animation:sweep 6s linear infinite}}
@keyframes sweep{0%,14%,100%{fill:var(--line);opacity:var(--o)}5%,8%{fill:var(--gold);opacity:.95}}'''
    return body, css


def gate():
    """Three lamps, one gate: it lifts only once the last lamp is lit."""
    door = arch(74, 194, 185, BASE, 80)
    xs = range(82, 194, 13)
    bars = ''.join(f'M{x} 60V252' for x in xs)
    tips = ''.join(f'M{x - 2.5} 251L{x} 259L{x + 2.5} 251' for x in xs)
    rails = ''.join(f'M60 {y}H208' for y in range(83, 250, 18))
    body = f'''
<clipPath id="door"><path d="{door}Z"/></clipPath>
<path class="stone" d="M16 163H68M200 163H252M16 196H68M200 196H252M16 229H68M200 229H252M42 163V196M226 163V196M42 229V262M226 229V262M29 196V229M55 196V229M213 196V229M239 196V229"/>
<g clip-path="url(#door)">
  <path class="g far" d="M74 222H194M129 222L98 262M139 222L170 262M134 228V233M134 239V245M134 252V260"/>
  <path class="g far" d="M120 222A14 14 0 0 1 148 222M134 202V197M115 208L111 204M153 208L157 204"/>
  <path class="grid" d="{bars}{rails}{tips}"/>
</g>
<path d="{door}"/><path d="{arch(68, 200, 185, BASE, 88)}"/>
<circle class="lamp on" cx="104" cy="82" r="5"/><circle class="lamp on" cx="134" cy="66" r="5"/><circle class="lamp last" cx="164" cy="82" r="5"/>'''
    css = '''
.stone{opacity:.28}
.far{opacity:.75}
.lamp{stroke:var(--gold);fill:var(--gold);fill-opacity:0}
.on{fill-opacity:1}
@media (prefers-reduced-motion:no-preference){.last{animation:lit 10s ease infinite}.grid{animation:lift 10s cubic-bezier(.6,0,.3,1) infinite}}
@keyframes lit{0%,24%{fill-opacity:0}29%,84%{fill-opacity:1}89%,100%{fill-opacity:0}}
@keyframes lift{0%,33%{transform:none}50%,72%{transform:translateY(-92px)}84%,100%{transform:none}}'''
    return body, css


LABELS = {
    'research-loop': (research_loop, 'research-loop', ('提假设、跑实验、做判决', '交给三个互不越权的 agent')),
    'hankel': (hankel, 'Hankel-Stereo-Purify', ('从 1950 年代的磁带底噪里', '把小提琴的声音找回来')),
    'ai4s-gate': (gate, 'ai4s-gate', ('前置条件不齐', '科学工具就不许运行')),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--font', required=True, help='variable serif font with CJK glyphs')
    ap.add_argument('--out', default=str(Path(__file__).resolve().parent.parent / 'assets'))
    args = ap.parse_args()
    bold, regular = Outliner(args.font, 600), Outliner(args.font, 400)
    niche = arch(XL, XR, SPRING, BASE, R)
    for slug, (draw, name, lines) in LABELS.items():
        body, css = draw()
        title = bold.centered(name, 301, 18, 0.2)
        text = regular.centered(lines[0], 328, 13.5, 0.4) + regular.centered(lines[1], 349, 13.5, 0.4)
        for theme, c in THEMES.items():
            svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<style>
svg{{--line:{c['line']};--gold:{c['gold']}}}
.art{{fill:none;stroke:var(--line);stroke-width:1.2;stroke-linecap:round;stroke-linejoin:round}}
.g{{stroke:var(--gold)}}{css}
</style>
<clipPath id="niche"><path d="{niche}Z"/></clipPath>
<path d="{niche}Z" fill="{c['niche']}"/>
<g class="art">{body}
<path d="{niche}"/><path d="{arch(XL - 6, XR + 6, SPRING, BASE, R + 6)}" stroke-width=".8" opacity=".55"/>
<path d="M4 {BASE}H264M8 {BASE + 6}H260"/>
</g>
<path d="{title}" fill="{c['name']}"/>
<path d="{text}" fill="{c['text']}"/>
</svg>
'''
            path = Path(args.out) / f'{slug}-{theme}.svg'
            path.write_text(svg, encoding='utf-8', newline='\n')
            print(path.name, f'{path.stat().st_size / 1024:.1f} KB')


if __name__ == '__main__':
    main()
