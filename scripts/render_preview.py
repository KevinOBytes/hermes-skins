#!/usr/bin/env python3
"""Render a static HTML preview of a skin YAML.

Colours are read from the YAML itself, so a preview can never drift from the
skin it documents.

Usage: python scripts/render_preview.py skins/deja.yaml previews/deja.html
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

import yaml

# Fallbacks keep a partial skin renderable without inventing brand colours.
FALLBACK = {
    "background": "#101014", "banner_title": "#F2F2F2", "banner_text": "#DADADA",
    "banner_dim": "#8A8A8A", "ui_accent": "#6CC6E0", "ui_tool": "#8FD8EC",
    "ui_thinking": "#9AA3B2", "ui_label": "#C0B0F0", "ui_border": "#2A2A32",
    "ui_ok": "#5FD08A", "ui_warn": "#E8A33D", "ui_error": "#F26B5E",
    "selection_bg": "#26303C", "completion_menu_bg": "#141820",
    "completion_menu_current_bg": "#1E2A38", "completion_menu_meta_bg": "#10141A",
    "status_bar_bg": "#0B0E12", "status_bar_text": "#C2CAD4",
    "status_bar_strong": "#EDEDED", "status_bar_good": "#54C98A",
    "status_bar_warn": "#E8A33D", "status_bar_bad": "#F0803C",
    "input_rule": "#3A4757", "response_border": "#6CC6E0",
    "diff_added": "#54C98A", "diff_added_word": "#83E0AC",
    "diff_removed": "#C25A50", "diff_removed_word": "#F08070",
    "prompt": "#DADADA", "ui_text": "#DADADA",
}


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 2

    src = Path(sys.argv[1])
    out = Path(sys.argv[2])
    data = yaml.safe_load(src.read_text())
    colors = data.get("colors") or {}
    branding = data.get("branding") or {}
    spinner = data.get("spinner") or {}

    def c(key: str) -> str:
        return colors.get(key) or FALLBACK.get(key, "#000000")

    name = data.get("name", src.stem)
    verb = (spinner.get("thinking_verbs") or ["thinking"])[0]
    face = (spinner.get("thinking_faces") or [""])[0]
    label = branding.get("response_label") or f" {name} "
    symbol = branding.get("prompt_symbol") or ">"
    agent = branding.get("agent_name") or name
    tool_prefix = data.get("tool_prefix") or "┊"

    rows = [
        ("background", "Base surface"), ("banner_title", "Headings"),
        ("banner_text", "Body"), ("banner_dim", "Muted"),
        ("ui_accent", "Accent"), ("ui_tool", "Tool markers"),
        ("ui_thinking", "Thinking voice"), ("ui_label", "Labels"),
        ("ui_border", "Borders"), ("ui_ok", "Success"),
        ("ui_warn", "Warning"), ("ui_error", "Error"),
        ("selection_bg", "Selection"), ("completion_menu_current_bg", "Menu row"),
    ]
    swatches = "\n".join(
        f'<tr><td><span class="chip" style="background:{c(k)}"></span></td>'
        f'<td class="k">{k}</td><td class="hex">{c(k)}</td>'
        f'<td class="note">{html.escape(desc)}</td></tr>'
        for k, desc in rows
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{html.escape(name)} skin preview</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{ margin:0; background:{c('background')}; color:{c('banner_text')};
    font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
    padding:48px 40px 72px; }}
  h1 {{ color:{c('banner_title')}; font-size:30px; font-weight:600; margin:0 0 6px; }}
  h2 {{ color:{c('banner_dim')}; font-size:12px; font-weight:600; letter-spacing:.14em;
    text-transform:uppercase; margin:42px 0 12px; }}
  .sub {{ color:{c('banner_dim')}; margin:0; }}
  .term {{ background:{c('background')}; border:1px solid {c('ui_border')};
    border-radius:8px; padding:22px 24px; max-width:900px;
    font:13.5px/1.75 ui-monospace,SFMono-Regular,Menlo,monospace; }}
  .banner {{ color:{c('banner_title')}; font-weight:700; }}
  .banner .accent {{ color:{c('ui_accent')}; }}
  .dim {{ color:{c('banner_dim')}; }}
  .welcome {{ color:{c('banner_dim')}; margin-bottom:18px; }}
  .rule {{ border-top:1px solid {c('input_rule')}; margin:16px 0; }}
  .user {{ color:{c('ui_text')}; }}
  .user .p {{ color:{c('prompt')}; font-weight:700; }}
  .reply {{ border-left:2px solid {c('response_border')}; padding-left:14px; margin:12px 0; }}
  .rlabel {{ color:{c('ui_label')}; }}
  .tool {{ color:{c('banner_dim')}; }}
  .tool .dot {{ color:{c('ui_tool')}; }}
  .tool .name {{ color:{c('ui_text')}; }}
  .think {{ color:{c('ui_thinking')}; }}
  .ok {{ color:{c('ui_ok')}; }}
  .warn {{ color:{c('ui_warn')}; }}
  .err {{ color:{c('ui_error')}; }}
  .status {{ display:flex; gap:22px; background:{c('status_bar_bg')};
    border:1px solid {c('ui_border')}; border-radius:6px; padding:7px 12px;
    max-width:900px; margin-top:18px; color:{c('status_bar_text')};
    font:12px/1.4 ui-monospace,Menlo,monospace; }}
  .status .s {{ color:{c('status_bar_strong')}; }}
  .status .gd {{ color:{c('status_bar_good')}; }}
  .status .wd {{ color:{c('status_bar_warn')}; }}
  .status .bd {{ color:{c('status_bar_bad')}; }}
  .diff {{ font:13px/1.6 ui-monospace,Menlo,monospace; border:1px solid {c('ui_border')};
    border-radius:8px; overflow:hidden; max-width:900px; }}
  .diff div {{ padding:1px 14px; }}
  .add {{ background:color-mix(in srgb, {c('diff_added')} 16%, transparent);
    color:{c('diff_added_word')}; }}
  .del {{ background:color-mix(in srgb, {c('diff_removed')} 16%, transparent);
    color:{c('diff_removed_word')}; }}
  .ctx {{ color:{c('banner_dim')}; }}
  .menu {{ background:{c('completion_menu_bg')}; border:1px solid {c('ui_border')};
    border-radius:8px; max-width:420px; padding:6px 0;
    font:13px/1.9 ui-monospace,Menlo,monospace; }}
  .menu .item {{ padding:0 14px; color:{c('ui_text')}; }}
  .menu .cur {{ background:{c('completion_menu_current_bg')}; }}
  .menu .meta {{ color:{c('banner_dim')}; font-size:11.5px; }}
  .menu .cur .meta {{ color:{c('ui_accent')}; }}
  table {{ border-collapse:collapse; max-width:900px; }}
  td {{ padding:6px 14px 6px 0; vertical-align:middle; }}
  .chip {{ display:inline-block; width:34px; height:18px; border-radius:3px;
    border:1px solid {c('ui_border')}; }}
  .k {{ font:12.5px ui-monospace,Menlo,monospace; color:{c('banner_text')}; }}
  .hex {{ font:12.5px ui-monospace,Menlo,monospace; color:{c('ui_accent')}; }}
  .note {{ color:{c('banner_dim')}; font-size:13px; }}
  .bar {{ display:flex; height:44px; border-radius:8px; overflow:hidden;
    max-width:900px; border:1px solid {c('ui_border')}; }}
  .bar span {{ flex:1; }}
  .cap {{ color:{c('banner_dim')}; font-size:12.5px; margin-top:8px; }}
</style></head><body>

<h1>{html.escape(agent)}</h1>
<p class="sub">{html.escape(str(data.get('description', '')))}</p>

<h2>Conversation</h2>
<div class="term">
  <div class="banner"><span class="accent">{html.escape(symbol)}</span>
    {html.escape(agent)} <span class="dim">— session ready</span></div>
  <div class="welcome">{html.escape(str(branding.get('welcome', '')))}</div>

  <div class="user"><span class="p">{html.escape(symbol)}</span> What is the read on
    the storage pool warning?</div>

  <div class="reply">
    <div class="rlabel">{html.escape(label)}</div>
    <div>One member reported errors, so the pool is degraded but serving reads.
      The replacement disk arrives Thursday.</div>
  </div>

  <div class="tool"><span class="pre">{html.escape(tool_prefix)}</span>
    <span class="dot">●</span> <span class="name">terminal</span>
    <span class="dim">smartctl -a /dev/sdc</span></div>
  <div class="think">{html.escape(face)} {html.escape(str(verb))}...</div>

  <div class="rule"></div>
  <div class="user"><span class="p">{html.escape(symbol)}</span> Confirm it is not
    the cable.</div>
  <div class="reply">
    <div class="rlabel">{html.escape(label)}</div>
    <div>Confirmed. <span class="ok">Reallocated sectors are climbing</span>, so the
      <span class="err">disk is failing</span>, not the link.
      <span class="warn">Pool stays read-degraded until the swap.</span></div>
  </div>
</div>

<div class="status">
  <span class="s">{html.escape(label.strip())}</span>
  <span>ctx <span class="gd">72%</span></span>
  <span>tokens <span class="wd">118k</span></span>
  <span>cost <span class="gd">$0.41</span></span>
  <span>pool <span class="bd">DEGRADED</span></span>
</div>

<h2>Diff</h2>
<div class="diff">
  <div class="ctx">  def check_pool(self):</div>
  <div class="del">-     return "online"</div>
  <div class="add">+     return "degraded" if self.errors &gt; 0 else "online"</div>
</div>

<h2>Completion menu</h2>
<div class="menu">
  <div class="item">/skin <span class="meta">switch theme</span></div>
  <div class="item cur">/sessions <span class="meta">resume a session</span></div>
  <div class="item">/status <span class="meta">runtime health</span></div>
</div>

<h2>Palette</h2>
<div class="bar">
  <span style="background:{c('background')}"></span>
  <span style="background:{c('ui_border')}"></span>
  <span style="background:{c('ui_accent')}"></span>
  <span style="background:{c('ui_tool')}"></span>
  <span style="background:{c('ui_thinking')}"></span>
  <span style="background:{c('ui_label')}"></span>
  <span style="background:{c('ui_ok')}"></span>
  <span style="background:{c('ui_warn')}"></span>
  <span style="background:{c('ui_error')}"></span>
</div>
<div class="cap">surface · border · accent · tool · thinking · label · ok · warn · error</div>

<table>{swatches}</table>

</body></html>
""")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
