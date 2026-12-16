"""Genera los recursos de marca de Solidify (propuesta "Aurora técnica").

El lobo facetado se define aquí como geometría (viewBox 0..100) y de ella salen:
  - src/assets/brand/solidify-mark.svg        marca para fondos oscuros
  - src/assets/brand/solidify-mark-light.svg  marca para fondos claros
  - public/favicon.svg                        ícono de pestaña
  - src/components/brand/BrandMark.vue        componente con variantes dark/light

Uso, desde la raíz del repositorio:
    python tools/brand/build_brand.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

POINTS = {
    'N': (75, 9), 'U': (80, 15), 'Mc': (66, 32), 'L': (84, 25), 'Ch': (72, 41),
    'T1': (75, 53), 'T1i': (69, 52), 'T2': (76, 65), 'T2i': (68, 64), 'BR': (63, 88), 'BL': (35, 88),
    'M3': (27, 74), 'M3i': (33, 72), 'M2': (25, 61), 'M2i': (31, 58), 'M1': (27, 47), 'M1i': (32, 44),
    'H': (33, 31), 'E2t': (34, 12), 'E2f': (40, 24), 'E1t': (46, 6), 'E1f': (52, 21), 'S': (58, 21),
    'X1': (46, 22), 'X2': (37, 26),
    'K0': (62, 26), 'K1': (54, 34), 'K2': (45, 30), 'K3': (60, 45), 'K4': (45, 50), 'K5': (58, 62), 'K6': (42, 70), 'K7': (52, 78),
}

# (vértices, tono 1 = más claro ... 9 = más oscuro). La luz viene de arriba a la derecha.
FACETS = [
    (('S', 'N', 'K0'), 2), (('N', 'U', 'K0'), 1), (('U', 'Mc', 'K0'), 3),  # hocico
    (('E1f', 'S', 'K0'), 3), (('E1f', 'K0', 'K1'), 4),  # frente
    (('E2f', 'E1t', 'X1'), 8), (('E1t', 'E1f', 'X1'), 3), (('E2t', 'E2f', 'X2'), 6), (('H', 'E2t', 'X2'), 8),  # orejas
    (('X2', 'E2f', 'K2'), 6), (('E2f', 'X1', 'K2'), 5), (('X1', 'E1f', 'K1'), 5), (('X1', 'K1', 'K2'), 6), (('H', 'X2', 'K2'), 7),  # cráneo
    (('Mc', 'L', 'Ch'), 5), (('Mc', 'Ch', 'K3'), 6), (('K0', 'Mc', 'K1'), 5), (('Mc', 'K3', 'K1'), 6),  # mandíbula
    (('H', 'K2', 'M1i'), 8), (('K2', 'K4', 'M1i'), 7), (('M1i', 'M1', 'M2i'), 9), (('M1i', 'M2i', 'K4'), 8),  # melena
    (('M2i', 'M2', 'M3i'), 9), (('M2i', 'M3i', 'K6'), 8), (('M2i', 'K6', 'K4'), 7), (('M3i', 'M3', 'BL'), 9), (('M3i', 'BL', 'K6'), 8),
    (('K2', 'K1', 'K4'), 6), (('K1', 'K3', 'K4'), 5), (('K4', 'K3', 'K5'), 6), (('K4', 'K5', 'K6'), 7),  # cuello
    (('K6', 'K5', 'K7'), 7), (('K6', 'K7', 'BL'), 8), (('K7', 'BR', 'BL'), 9),
    (('Ch', 'T1', 'T1i'), 3), (('Ch', 'T1i', 'K3'), 5), (('K3', 'T1i', 'K5'), 6), (('T1i', 'T2', 'T2i'), 4),  # garganta
    (('T1i', 'T2i', 'K5'), 6), (('T2i', 'BR', 'K5'), 7), (('K5', 'BR', 'K7'), 8),
]
TONES = {1: '#FBE3FF', 2: '#F5B8FD', 3: '#E879F9', 4: '#C084FC', 5: '#A855F7', 6: '#8B5CF6', 7: '#7C3AED', 8: '#6D28D9', 9: '#5B21B6'}
EYE = [(53.5, 29.5), (57, 26.6), (62.5, 23.6), (58.6, 28.6)]
NOSE = [(71.6, 11.2), (75, 9), (78.6, 13.2), (75.4, 13.9)]
BRACKETS = ('20,38 9,50 20,62', '80,38 91,50 80,62')

NIGHT = '#0A0B14'
CYAN = '#22E4E8'
NOSE_COLOR = '#1E0B4B'


def fmt(points):
    return ' '.join(f'{x:g},{y:g}' for x, y in points)


def facets_markup(indent=''):
    lines = []
    for keys, tone in FACETS:
        color = TONES[tone]
        lines.append(f'{indent}<polygon points="{fmt(POINTS[k] for k in keys)}" fill="{color}" stroke="{color}" stroke-width=".45" stroke-linejoin="round"/>')
    lines.append(f'{indent}<polygon points="{fmt(NOSE)}" fill="{NOSE_COLOR}"/>')
    return '\n'.join(lines)


def static_svg(detail, title='Solidify', background=None):
    bg = f'  <rect width="100" height="100" rx="22" fill="{background}"/>\n' if background else ''
    brackets = '\n'.join(
        f'  <polyline points="{b}" fill="none" stroke="{detail}" stroke-width="5.5" stroke-linecap="square"/>' for b in BRACKETS
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img" aria-label="{title}">\n'
        f'{bg}{facets_markup("  ")}\n'
        f'  <polygon points="{fmt(EYE)}" fill="{detail}"/>\n'
        f'{brackets}\n'
        '</svg>\n'
    )


def vue_component():
    brackets = '\n'.join(
        f'    <polyline points="{b}" fill="none" :stroke="detail" stroke-width="5.5" stroke-linecap="square"/>' for b in BRACKETS
    )
    return f'''<!-- Generado por tools/brand/build_brand.py: no editar a mano. -->
<script setup lang="ts">
import {{ computed }} from 'vue'

const props = withDefaults(defineProps<{{ variant?: 'dark' | 'light'; label?: string }}>(), {{ variant: 'dark', label: '' }})
const detail = computed(() => (props.variant === 'dark' ? '{CYAN}' : '{NIGHT}'))
</script>

<template>
  <svg viewBox="0 0 100 100" :role="label ? 'img' : undefined" :aria-label="label || undefined" :aria-hidden="label ? undefined : 'true'">
{facets_markup("    ")}
    <polygon points="{fmt(EYE)}" :fill="detail"/>
{brackets}
  </svg>
</template>
'''


def main():
    outputs = {
        ROOT / 'src/assets/brand/solidify-mark.svg': static_svg(CYAN),
        ROOT / 'src/assets/brand/solidify-mark-light.svg': static_svg(NIGHT),
        ROOT / 'public/favicon.svg': static_svg(CYAN, background=NIGHT),
        ROOT / 'src/components/brand/BrandMark.vue': vue_component(),
    }
    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8', newline='\n')
        print('generado', path.relative_to(ROOT))


if __name__ == '__main__':
    main()
