"""Render SVG counterparts with Chromium and validate the generated PPTX.

This verifies drawing geometry and OOXML structure. It does not claim to run
PowerPoint itself or to certify a third-party viewer's animation support.
"""
from pathlib import Path
import json
import zipfile
import xml.etree.ElementTree as ET
from PIL import Image, ImageOps, ImageDraw
from playwright.sync_api import sync_playwright
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'presentation'
ASSETS = OUT/'assets'
CHROME = Path('C:/Users/omar/AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe')
PPTX = OUT/'HouseIQ_SOA_5min_FR.pptx'
NS = {'p':'http://schemas.openxmlformats.org/presentationml/2006/main', 'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}

def main():
    ppt=Presentation(PPTX)
    assert len(ppt.slides)==9
    geometry=[]
    for i,slide in enumerate(ppt.slides,1):
        for shape in slide.shapes:
            # Connectors may reverse endpoints but their bounding box is normalized.
            if shape.left < 0 or shape.top < 0 or shape.left+shape.width > ppt.slide_width+10 or shape.top+shape.height > ppt.slide_height+10:
                geometry.append({'slide':i,'shape':shape.shape_id,'name':shape.name})
    assert not geometry, geometry
    with zipfile.ZipFile(PPTX) as z:
        assert z.testzip() is None
        for name in z.namelist():
            if name.endswith('.xml') or name.endswith('.rels'):
                ET.fromstring(z.read(name))
        s4=ET.fromstring(z.read('ppt/slides/slide4.xml'))
        ids={n.attrib['id'] for n in s4.findall('.//p:cNvPr',NS)}
        targets=[n.attrib['spid'] for n in s4.findall('.//p:timing//p:spTgt',NS)]
        assert targets and set(targets)<=ids
        click_groups=s4.findall('.//p:cTn[@nodeType="mainSeq"]/p:childTnLst/p:par',NS)
        assert len(click_groups)==8, len(click_groups)
        node_ids=[n.attrib['id'] for n in s4.findall('.//p:timing//p:cTn',NS)]
        assert len(node_ids)==len(set(node_ids))
        for index in range(1,10):
            slide=ET.fromstring(z.read(f'ppt/slides/slide{index}.xml'))
            assert slide.find('p:transition/p:fade',NS) is not None
            note=ET.fromstring(z.read(f'ppt/notesSlides/notesSlide{index}.xml'))
            assert 'DURÉE CONSEILLÉE' in ''.join(note.itertext())

    contact=Image.new('RGB',(1600,990),'#E6EBEA')
    label=ImageDraw.Draw(contact)
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(CHROME),headless=True)
        page=browser.new_page(viewport={'width':1600,'height':900},device_scale_factor=1)
        page.on('pageerror',lambda error: errors.append(str(error)))
        text_overflows=[]
        for index in range(1,10):
            page.goto((ASSETS/f'slide-{index:02}.svg').as_uri())
            page.evaluate('document.fonts.ready')
            overflow=page.evaluate("""() => [...document.querySelectorAll('text')].map(t => ({text:t.textContent, box:t.getBBox()})).filter(({box:b})=>b.x<0 || b.x+b.width>1600 || b.y<0 || b.y+b.height>900)""")
            text_overflows.extend([{'slide':index,**item} for item in overflow])
            page.screenshot(path=str(ASSETS/f'slide-{index:02}.png'))
            thumb=Image.open(ASSETS/f'slide-{index:02}.png').resize((512,288),Image.Resampling.LANCZOS)
            x=16+((index-1)%3)*532; y=15+((index-1)//3)*326
            contact.paste(thumb,(x,y))
            label.text((x+6,y+295),f'{index:02d} / HouseIQ',fill='#172F43')
        contact.save(OUT/'apercu-diaporama.png')
        # Initial and intermediate snapshots of the native animation counterparts.
        page.goto((ASSETS/'slide-04.svg').as_uri())
        for stage in [0,1,3,5,8]:
            page.evaluate("""limit => document.querySelectorAll('[data-stage]').forEach(g=>g.style.display=Number(g.dataset.stage)<=limit?'':'none')""",stage)
            page.screenshot(path=str(ASSETS/f'animation-etape-{stage}.png'))
        # High-resolution architecture image, matching the completed diagram.
        hires=browser.new_page(viewport={'width':1600,'height':900},device_scale_factor=2)
        hires.goto((OUT/'conception-houseiq.svg').as_uri())
        hires.screenshot(path=str(OUT/'conception-houseiq.png'))
        # Offline PDF companion, no animation, with the same slide geometry.
        svg_pages=''.join('<section>'+ (ASSETS/f'slide-{i:02}.svg').read_text(encoding='utf-8')+'</section>' for i in range(1,10))
        html='<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>HouseIQ — aperçu des diapositives</title><style>@page{size:1600px 900px;margin:0}*{box-sizing:border-box}body{margin:0;background:#ddd}section{width:1600px;height:900px;break-after:page}section:last-child{break-after:auto}svg{display:block;width:1600px;height:900px}</style></head><body>'+svg_pages+'</body></html>'
        preview=ASSETS/'apercu.html'
        preview.write_text(html,encoding='utf-8')
        page.goto(preview.as_uri())
        page.pdf(path=str(OUT/'HouseIQ_SOA_5min_FR.pdf'),print_background=True,prefer_css_page_size=True)
        browser.close()
    assert not errors,errors
    assert not text_overflows,text_overflows
    report={'slides':9,'duration_seconds':300,'native_animation_clicks':8,'animation_targets_valid':True,'unique_timing_ids':True,'slide_geometry_valid':True,'xml_valid':True,'fade_transitions':9,'speaker_notes':9,'svg_page_overflows':text_overflows,'preview_errors':errors,'powerpoint_playback_checked':False,'preview_method':'SVG counterparts rendered with Chromium; PowerPoint not installed'}
    (OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True,indent=2))

if __name__=='__main__':
    main()
