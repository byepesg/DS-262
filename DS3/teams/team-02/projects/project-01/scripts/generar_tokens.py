"""Genera web/tokens.css desde docs/diseno/tokens.json (el sistema de diseno exportado de Claude Design). No editar tokens.css a mano.
Uso: python3 scripts/generar_tokens.py"""
import json
from pathlib import Path

R = Path(__file__).resolve().parent.parent
d = json.loads((R / "docs/diseno/tokens.json").read_text())
toks = d["color"]["tokens"]


def val(t, tema):
    v = t["value"][tema]
    return f"var(--{v[1:-1]})" if v.startswith("{") else v


def tema(nombre):
    return "\n".join(f"  --{t['name']}: {val(t, nombre)};" for t in toks) + "\n  --shadow-pop: " + next(s["value"][nombre] for s in d["shadow"]["tokens"]) + ";"


fijos = "\n".join(f"  --{t['name']}: {t['value']};" for k in ("spacing", "radius", "size") for t in d[k]["tokens"])
fam = d["type"]["families"]
out = f"""/* GENERADO por scripts/generar_tokens.py desde docs/diseno/tokens.json. No editar a mano. */
:root, [data-theme="dark"] {{
  color-scheme: dark;
{tema('dark')}
{fijos}
  --font-sans: {fam['sans']};
  --font-mono: {fam['mono']};
}}
[data-theme="light"] {{
  color-scheme: light;
{tema('light')}
}}
"""
(R / "web/tokens.css").write_text(out)
print("web/tokens.css:", len(toks), "colores,", out.count("--"), "variables")
