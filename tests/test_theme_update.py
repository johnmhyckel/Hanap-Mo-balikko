import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('theme_update',ROOT/'apply_admin_theme.py')
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
HTML='<!doctype html><html><head><meta name="color-scheme" content="light"><link rel="stylesheet" href="/static/css/admin-console.css"></head><body class="admin-ui"><div id="admin-shell"><div class="topbar-end"><span>Admin</span></div><dialog id="admin-confirm"></dialog><form action="{{ url_for(\'admin.update_user\',user_id=\'abc\') }}" method="post"><input type="hidden" name="csrf_token" value="{{ admin_csrf_token() }}"><select name="role"></select><select name="state"></select><button type="submit">Save</button></form></div></body></html>'
JS="(() => {\nconst colors={lost:'#dfa13a',found:'#1d8953',matched:'#8dcfa4'};\nconst distribution={};\nconst canvas={};\nconst ctx={};\nconst tooltip={hidden:false};\nconst draw=()=>{\nctx.strokeStyle='#eef4ef';\n};\nif(window.ResizeObserver)new ResizeObserver(draw).observe(distribution);else window.addEventListener('resize',draw);draw();\nfunction drawChart(){\nctx.fillStyle='#8a9c90';\nctx.strokeStyle='#edf2ee';\nctx.fillStyle='#94a49a';\nctx.fillStyle='#8fa195';\n}\nif(window.ResizeObserver)new ResizeObserver(drawChart).observe(canvas);else window.addEventListener('resize',drawChart);drawChart();\n})();\n"

class ThemeUpdateTests(unittest.TestCase):
    def setUp(self):
        self.payload={p.name:p.read_text(encoding='utf-8') for p in (ROOT/'theme_payload').iterdir() if p.is_file()}
        self.original=dict(zip(m.TARGETS,[HTML,'/* Original CSS */',JS]))

    def test_original_forms_unchanged(self):
        changed=m.build_updates(self.original,self.payload)
        form=HTML[HTML.index('<form'):HTML.index('</form>')+7]
        self.assertIn(form,changed[m.TARGETS[0]])

    def test_bootstrap_before_stylesheet(self):
        text=m.build_updates(self.original,self.payload)[m.TARGETS[0]]
        self.assertLess(text.index('hbk-admin-theme-bootstrap'),text.index('<link'))

    def test_idempotent(self):
        changed=m.build_updates(self.original,self.payload)
        self.assertIsNone(m.build_updates(changed,self.payload))

    def test_incompatible_chart_refused(self):
        original=dict(self.original)
        original[m.TARGETS[2]]=JS.replace('function drawChart(){','function missing(){')
        with self.assertRaises(ValueError): m.build_updates(original,self.payload)

    def test_partial_update_refused(self):
        original=dict(self.original)
        original[m.TARGETS[0]]+='<!-- HBK_ADMIN_THEME_V1_HEAD -->'
        with self.assertRaises(ValueError): m.build_updates(original,self.payload)

    def test_complete_outputs_backups_and_backend_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name,text in self.original.items():
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(text,encoding='utf-8')
            backend=root/'app.py';backend.write_text('# Do not change',encoding='utf-8')
            base=[sys.executable,str(ROOT/'apply_admin_theme.py'),'--project-root',str(root)]
            check=subprocess.run(base+['--check'],capture_output=True,text=True)
            self.assertEqual(check.returncode,0,check.stderr)
            self.assertFalse((root/'.admin-theme-backups').exists())
            for name,text in self.original.items(): self.assertEqual((root/name).read_text(encoding='utf-8'),text)
            applied=subprocess.run(base,capture_output=True,text=True)
            self.assertEqual(applied.returncode,0,applied.stderr)
            backup=list((root/'.admin-theme-backups').iterdir())[0]
            for name,text in self.original.items():
                self.assertEqual((backup/'original'/name).read_text(encoding='utf-8'),text)
                self.assertEqual((backup/'updated'/name).read_bytes(),(root/name).read_bytes())
            self.assertEqual(backend.read_text(encoding='utf-8'),'# Do not change')
            again=subprocess.run(base,capture_output=True,text=True)
            self.assertEqual(again.returncode,0,again.stderr)
            self.assertEqual(len(list((root/'.admin-theme-backups').iterdir())),1)

if __name__=='__main__': unittest.main()
