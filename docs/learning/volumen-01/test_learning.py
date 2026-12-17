import unittest
from pathlib import Path
from html.parser import HTMLParser
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent

class Document(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.ids = set()
        self.links = []
        self.labels = []
        self.controls = []
        self.duplicates = []
        self.feed((ROOT / name).read_text(encoding="utf-8"))
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            if a["id"] in self.ids:
                self.duplicates.append(a["id"])
            self.ids.add(a["id"])
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag == "label" and "for" in a:
            self.labels.append(a["for"])
        if tag in ("select", "input"):
            self.controls.append(a.get("id"))

class LearningTests(unittest.TestCase):
    def test_local_navigation(self):
        docs = {name: Document(name) for name in ("../index.html", "index.html", "laboratorio.html")}
        for name, doc in docs.items():
            self.assertFalse(doc.duplicates)
            for link in doc.links:
                if link.startswith("https://"):
                    continue
                path, _, anchor = link.partition("#")
                import posixpath
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) if path else name
                if target == "..":
                    target = "../index.html"
                if target.startswith("../volumen-01/"):
                    target = target.removeprefix("../volumen-01/")
                if target == "main.pdf":
                    continue  # Checked after PDF compilation.
                self.assertTrue((ROOT / target).is_file(), link)
                if anchor:
                    self.assertIn(anchor, docs[target].ids, link)
    def test_control_labels(self):
        d = Document("laboratorio.html")
        self.assertTrue(d.controls)
        for control in d.controls:
            self.assertIn(control, d.labels)
        for label in d.labels:
            self.assertIn(label, d.ids)
    def test_five_units(self):
        d = Document("../index.html")
        self.assertIn("volumen-01/main.pdf", d.links)
        self.assertIn("volumen-01/laboratorio.html", d.links)
        self.assertNotIn("volumen-01/index.html", d.links)
        tex = (ROOT / "main.tex").read_text(encoding="utf-8")
        self.assertEqual(tex.count(r"\unidad{"), 5)
    def test_lab_javascript(self):
        html = (ROOT / "laboratorio.html").read_text(encoding="utf-8")
        js = html.split("<script>", 1)[1].split("</script>", 1)[0]
        harness = """
const assert = require("node:assert/strict");
const nodes = {};
for (const id of ["a","b","scale","instant","base","g1","g2","g3","r1","r2","r3"]) {
  nodes[id] = {value:"", valueAsNumber:20, textContent:"", innerHTML:"", addEventListener(){}};
}
nodes.a.value="0";nodes.b.value="2";nodes.scale.value="full";nodes.instant.value="3";
global.document = {getElementById:id=>nodes[id]};
"""
        checks = """
assert.match(nodes.r1.textContent,/2 cm en 2 s.*1 cm/);
nodes.scale.value="zoom";graphs();
assert.match(nodes.r1.textContent,/2 cm en 2 s.*1 cm/);
nodes.a.value="4";nodes.b.value="5";graphs();
assert.match(nodes.r1.textContent,/2 cm en 1 s.*2 cm/);
nodes.b.value="4";graphs();
assert.match(nodes.r1.textContent,/posterior/);
for(let i=0;i<signal.length;i++){nodes.instant.value=String(i);signals();assert.ok(nodes.r2.textContent.startsWith(signal[i]+" mV"));}
for(let b=10;b<=35;b++){nodes.base.valueAsNumber=b;pulses();assert.equal(nodes.r3.textContent,"80 − "+b+" = "+(80-b)+" mV.");}
nodes.base.valueAsNumber=36;pulses();assert.match(nodes.r3.textContent,/entre 10 y 35/);
nodes.base.valueAsNumber=NaN;pulses();assert.match(nodes.r3.textContent,/entero/);
console.log("Laboratory logic assertions passed");
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"test.cjs"
            path.write_text(harness+js+checks,encoding="utf-8")
            subprocess.run(["node", str(path)],check=True)

if __name__ == "__main__":
    unittest.main()
