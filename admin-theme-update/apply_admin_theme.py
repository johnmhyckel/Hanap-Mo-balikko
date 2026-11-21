"""Safely add admin-only theme support to the existing emerald UI.
No third-party Python packages. Run with --check first.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import uuid

TARGETS = (
    "templates/admin/console.html",
    "static/css/admin-console.css",
    "static/js/admin-console.js",
)


def replace_once(text, old, new, description):
    count = text.count(old)
    if count != 1:
        raise ValueError(f"{description}: expected one matching anchor, found {count}. "
                         "No project files were changed. Supply the current three UI files "
                         "for a compatible update; do not force this patch.")
    return text.replace(old, new, 1)


def build_updates(original, payload):
    html, css, js = (original[key] for key in TARGETS)
    installed = ["HBK_ADMIN_THEME_V1_HEAD" in html,
                 "HBK_ADMIN_THEME_V1_CONTROL" in html,
                 "HBK_ADMIN_THEME_V1_STYLES" in css,
                 "HBK_ADMIN_THEME_V1_CONTROLLER" in js,
                 "HBK_ADMIN_THEME_V1_CHARTS" in js]
    if all(installed):
        return None
    if any(installed):
        raise ValueError("Partial or previously edited theme installation detected. "
                         "Restore the original three files before reapplying.")
    for expected in ("id=\"admin-shell\"", "id=\"admin-confirm\"", "admin_csrf_token()"):
        if expected not in html:
            raise ValueError("console.html is not the expected emerald template: " + expected)
    link = re.search(r"<link\b", html, flags=re.IGNORECASE)
    if not link:
        raise ValueError("No head link anchor found in console.html.")
    html = html[:link.start()] + payload["theme_head.html"] + "\n" + html[link.start():]
    html = replace_once(html, '<div class="topbar-end">',
                        '<div class="topbar-end">\n'+payload["theme_control.html"]+'\n',
                        "Topbar insertion")
    css = css.rstrip() + "\n\n" + payload["theme_styles.css"] + "\n"
    chart_helpers = """/* HBK_ADMIN_THEME_V1_CHARTS */
  function adminChartToken(name, fallback) {
    return window.getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
  }
  function adminChartPalette() {
    return {lost:adminChartToken('--admin-chart-lost','#dfa13a'),
            found:adminChartToken('--admin-chart-found','#1d8953'),
            matched:adminChartToken('--admin-chart-matched','#8dcfa4')};
  }
  let colors=adminChartPalette();"""
    js = replace_once(js, "const colors={lost:'#dfa13a',found:'#1d8953',matched:'#8dcfa4'};",
                      chart_helpers, "Canvas palette")
    js = replace_once(js, "const draw=()=>{", "const draw=()=>{\n      colors=adminChartPalette();",
                      "Doughnut redraw palette")
    js = replace_once(js, "function drawChart(){", "function drawChart(){\n    colors=adminChartPalette();",
                      "Monthly redraw palette")
    replacements = [
        ("ctx.strokeStyle='#eef4ef'", "ctx.strokeStyle=adminChartToken('--admin-chart-track','#eef4ef')"),
        ("ctx.fillStyle='#8a9c90'", "ctx.fillStyle=adminChartToken('--admin-chart-empty','#8a9c90')"),
        ("ctx.strokeStyle='#edf2ee'", "ctx.strokeStyle=adminChartToken('--admin-chart-grid','#edf2ee')"),
        ("ctx.fillStyle='#94a49a'", "ctx.fillStyle=adminChartToken('--admin-chart-label','#94a49a')"),
        ("ctx.fillStyle='#8fa195'", "ctx.fillStyle=adminChartToken('--admin-chart-label','#8fa195')"),
    ]
    for old,new in replacements:
        js = replace_once(js, old, new, "Canvas color token: " + old)
    donut = "if(window.ResizeObserver)new ResizeObserver(draw).observe(distribution);else window.addEventListener('resize',draw);draw();"
    js = replace_once(js, donut,
                      "window.addEventListener('hanapmo:admin-theme-change',draw);\n    " + donut,
                      "Doughnut theme listener")
    monthly = "if(window.ResizeObserver)new ResizeObserver(drawChart).observe(canvas);else window.addEventListener('resize',drawChart);drawChart();"
    js = replace_once(js, monthly,
                      "window.addEventListener('hanapmo:admin-theme-change',()=>{tooltip.hidden=true;drawChart();});\n  " + monthly,
                      "Monthly theme listener")
    js = js.rstrip() + "\n\n" + payload["theme_controller.js"] + "\n"
    return dict(zip(TARGETS,(html,css,js)))


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-root',default='.',help='Project containing the templates and static folders')
    parser.add_argument('--check',action='store_true',help='Validate compatibility without writing anything')
    args=parser.parse_args()
    root=Path(args.project_root).resolve()
    payload_root=Path(__file__).resolve().parent/'theme_payload'
    try:
        original={path:(root/path).read_bytes().decode('utf-8') for path in TARGETS}
        payload={name:(payload_root/name).read_text(encoding='utf-8') for name in
                 ('theme_head.html','theme_control.html','theme_styles.css','theme_controller.js')}
        updates=build_updates(original,payload)
        if updates is None:
            print('Theme v1 already installed. No files changed.')
            return 0
        print('Compatible emerald UI found. Target files:')
        for name in TARGETS:
            print('  '+name)
        if args.check:
            print('CHECK PASSED. No files changed. Run again without --check to apply.')
            return 0
        stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:6]
        backup=root/'.admin-theme-backups'/stamp
        for name in TARGETS:
            for folder,content in [('original',original[name]),('updated',updates[name])]:
                target=backup/folder/name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(content.encode('utf-8'))
        manifest={name:{'original_sha256':sha(original[name]),'updated_sha256':sha(updates[name])} for name in TARGETS}
        (backup/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
        written=[]
        try:
            for name in TARGETS:
                (root/name).write_bytes(updates[name].encode('utf-8'))
                written.append(name)
        except Exception:
            for name in written:
                (root/name).write_bytes(original[name].encode('utf-8'))
            raise
        print('Theme installed. Backend and database untouched.')
        print('Backup and COMPLETE UPDATED SOURCE files: '+str(backup))
        print('Originals are in original/; full replacement source files are in updated/.')
        print('Restart Flask and hard-refresh the browser (Ctrl+F5).')
        return 0
    except (OSError,UnicodeError,ValueError) as error:
        print('UPDATE STOPPED: '+str(error),file=sys.stderr)
        return 1


if __name__=='__main__':
    raise SystemExit(main())
