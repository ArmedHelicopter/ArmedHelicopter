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


def violin():
    """A constructivist violin: tape hiss arrives from the left, clean sound leaves to the right."""
    rng = random.Random(1955)
    hiss = ''.join('<path class="thin" d="' + polyline([(x, y + rng.uniform(-7, 7) * min(1, (108 - x) / 40 + 0.2)) for x in range(14, end, 3)]) + '"/>'
                   for y, end in ((148, 86), (163, 80), (178, 76)))
    waves = ''.join(f'<path class="g wave" style="animation-delay:{i * 0.45:.2f}s" d="M{x1:.1f} {y1:.1f}A{r} {r} 0 0 1 {x2:.1f} {y2:.1f}"/>'
                    for i, r in enumerate((62, 76, 90, 104))
                    for (x1, y1), (x2, y2) in [[(122 + r * math.cos(k), 178 + r * math.sin(k)) for k in (-0.42, 0.62)]])
    # one side of the body, seen from its own axis: upper bout, waist, lower bout
    half = 'M0 -58C20 -60 31 -48 29 -33C28 -23 18 -21 18 -8C18 5 36 6 37 28C38 50 22 62 0 62Z'
    strings = ''.join(f'<path d="M{t:g} -112L{b:g} 36"/>' for t, b in ((-2.4, -5.4), (-0.8, -1.8), (0.8, 1.8), (2.4, 5.4)))
    pegs = 'M-13 -124H-4M-13 -116H-4M4 -128H13M4 -120H13'
    body = f'''
<g clip-path="url(#niche)">
  <circle class="sun" cx="142" cy="160" r="76"/>
  <path class="beam" d="M16 262L96 262L252 74V38Z"/>
  {hiss}{waves}
</g>
<g transform="translate(121 178) rotate(24) scale(.97)">
  <path class="solid" transform="translate(-2.5 -5) scale(-1 1)" d="{half}"/>
  <path class="plate" transform="translate(2.5 5)" d="{half}"/>
  <path class="hatch" d="M8 -44H27M8 -38H30M8 -32H31M8 -26H28M8 50H34M8 56H29M8 44H37"/>
  <path class="solid" d="M-4 -112H4L7.5 4H-7.5Z"/>
  <path class="gilt" d="M-7 33H7L3.5 60H-3.5Z"/>
  <path class="solid" d="M-4 -110V-128A8 8 0 1 1 8 -128H4V-110Z"/><circle class="gilt" cx="0.5" cy="-129" r="2.6"/>
  <path class="peg" d="{pegs}"/>
  <path class="light" d="M-17 2C-23 6 -13 18 -19 23"/><path d="M20 10C26 14 16 26 22 31"/>
  <circle class="lit" cx="-15.5" cy="2.5" r="1.9"/><circle class="lit" cx="-20.5" cy="22.5" r="1.9"/><circle class="dot" cx="18.5" cy="10.5" r="1.9"/><circle class="dot" cx="23.5" cy="30.5" r="1.9"/>
  <path class="bridge" d="M-11 17H11"/>
  <g class="strings">{strings}</g>
</g>
<g transform="translate(121 178) rotate(-31)"><g class="bow">
  <path class="stick" d="M-88 -5C-40 -1 40 -1 92 -6"/><path class="g" d="M-86 1H88"/><path class="solid" d="M74 -5H88V2H74ZM-90 -7L-84 -5V2H-88Z"/>
</g></g>'''
    css = '''
.thin{stroke-width:.8;opacity:.7}
.sun{fill:var(--gold);stroke:none;opacity:.2}
.beam{fill:var(--line);stroke:none;opacity:.09}
.solid{fill:var(--line)}
.plate{fill:var(--paper)}
.gilt{fill:var(--gold);stroke:none}
.hatch{stroke-width:.8;opacity:.6}
.peg{stroke-width:2.4}
.light{stroke:var(--paper)}
.lit{fill:var(--paper);stroke:none}
.dot{fill:var(--line);stroke:none}
.bridge{stroke:var(--gold);stroke-width:2.6}
.strings{stroke:var(--gold);stroke-width:.7}
.stick{stroke-width:2.4}
@media (prefers-reduced-motion:no-preference){.bow{animation:bow 7s ease-in-out infinite}.wave{animation:ring 3.5s ease-in-out infinite}}
@keyframes bow{0%,100%{transform:translateX(-15px)}50%{transform:translateX(15px)}}
@keyframes ring{0%,100%{opacity:.35}40%{opacity:1}}'''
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
    'research-loop': (research_loop, 'research-loop', ('一个问题，怎样问', '才能判断对错')),
    'hankel': (violin, 'Hankel-Stereo-Purify', ('一个人的感受', '怎样抵达另一个人')),
    'ai4s-gate': (gate, 'ai4s-gate', ('一个结论，靠哪个', '没写出来的假设支撑')),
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
svg{{--line:{c['line']};--gold:{c['gold']};--paper:{c['niche']}}}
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
