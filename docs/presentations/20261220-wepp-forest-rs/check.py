"""Check the compiled handout and the rendered widescreen slides."""
import struct
import subprocess
from pathlib import Path
from xml.etree import ElementTree

folder = Path("build")
pdf = folder / "wepp-forest-rs.pdf"
bbox = subprocess.check_output(["pdftotext", "-bbox", pdf, "-"])
pages = ElementTree.fromstring(bbox).findall(".//{*}page")
assert len(pages) == 19
for i, page in enumerate(pages, 1):
    assert (float(page.get("width")), float(page.get("height"))) == (960, 540)
    words = page.findall(".//{*}word")
    assert any(word.text == "WEPPcloud" for word in words), i
    for word in words:
        bounds = [float(word.get(key)) for key in ("xMin", "yMin", "xMax", "yMax")]
        assert bounds[0] > 20 and bounds[1] > 10 and bounds[2] < 940 and bounds[3] < 535, (i, word.text, bounds)
    path = folder / "screens" / f"slide-{i:02d}.png"
    with path.open("rb") as f:
        assert struct.unpack(">II", f.read(24)[16:]) == (1920, 1080)
text = (folder / "text.txt").read_text().split("\f")
assert all(text[11].count(unit) == n for unit,n in [("mg/L",4),("mg/kg",1)])
assert all(s in text[8] for s in ["555.5","26.6","37.5","241.8","31.9","Rust 1.3.3"])
assert "1.0.0" not in text[8]
assert all(s in text[13] for s in ["40%","8:1","5 kg of nitrogen","20%","80%","5%","0.08"])
assert all(s in text[14] for s in ["60.01","8.08","7.79","0.04","5.18","1.86"])
assert "32.3" in text[15] and "Measured" in text[15]
assert "0.846" in text[6] and "0.846" in text[17]
assert all(s not in (folder / "wepp-forest-rs.log").read_text() for s in ("Overfull", "Missing character"))
print("Checked all 19 slides, branding, text bounds, concentration units, key results and PNG sizes.")
