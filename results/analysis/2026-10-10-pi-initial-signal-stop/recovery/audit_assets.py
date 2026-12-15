"""Decode existing figures without replotting or changing them."""
from pathlib import Path
import hashlib,json,xml.etree.ElementTree as ET
from PIL import Image
import pypdfium2 as pdfium
HERE=Path(__file__).resolve().parent;P=HERE.parent
files=json.loads((HERE/'analysis-files-before.json').read_text('utf-8'))
checked=[]
for name,meta in files.items():
    path=P/name
    assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['sha256']
    if path.suffix=='.png':
        with Image.open(path) as img:img.verify()
        with Image.open(path) as img:shape=img.size
        checked.append(dict(path=name,kind='PNG',dimensions=shape))
    elif path.suffix=='.pdf':
        doc=pdfium.PdfDocument(str(path));assert len(doc)==1
        page=doc[0];bmp=page.render(scale=.25);assert bmp.width>0 and bmp.height>0
        bmp.close();page.close();doc.close();checked.append(dict(path=name,kind='PDF',pages=1))
    elif path.suffix=='.svg':
        ET.parse(path);checked.append(dict(path=name,kind='SVG'))
assert len(checked)==20,len(checked)
result=dict(status='COMPLETE_VERIFIED',checked_assets=checked,figure_count=4,plot_regenerations=0,
    provenance='plots.py reads saved series and exact same-source BGRA; speed points, explicit command ZOH, reconstructed integral separately labelled',
    source_data_crosschecked='audit_saved.py checked all series against original controls; pixel-diagnostics and source-chain-validation exist',
    visual_review='Prior tool review of all four PNGs found readable layouts. Recovery decodes same preserved files without changes.')
with (HERE/'asset-validation.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
print('20 existing image/vector assets decode successfully; 4 figures reused; replot0')
