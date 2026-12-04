"""Build the French HouseIQ deck and matching SVG previews.

All diagrams are editable PowerPoint shapes. Native OOXML animation sequences
reveal the architecture on click. The completed scene is also exported as SVG.
Run render_presentation.py afterward for PNG/PDF exports and preview checks.
"""
from pathlib import Path
from html import escape
import json
import math
import textwrap

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'presentation'
ASSETS = OUT / 'assets'
ASSETS.mkdir(parents=True, exist_ok=True)
W, H = 1600, 900
BG = 'F5F4EF'
NAVY = '172F43'
TEAL = '127D82'
ORANGE = 'E8784F'
INK = '142E40'
MUTED = '657582'
LINE = 'D6DEDD'
WHITE = 'FFFFFF'
PALE = 'E7EEEB'
BLUE = 'BDD8E4'

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333333), Inches(7.5)
prs.core_properties.title = 'HouseIQ — Architecture SOA et services web'
prs.core_properties.subject = 'Présentation en français — 5 minutes'
prs.core_properties.author = 'Projet HouseIQ'
prs.core_properties.keywords = 'SOA, SOAP, WSDL, Jakarta XML Web Services, REST, FastAPI'
prs.core_properties.comments = 'Schémas fondés sur le code et les supports de cours du projet.'

def rgb(c):
    return RGBColor.from_string(c)

def px(n):
    return Inches(n / 120)

def el(name, **attrs):
    e = OxmlElement(name)
    for k, v in attrs.items():
        e.set(k, str(v))
    return e

def native_animations(slide, steps):
    """One standard entrance 'appear' click per group of diagram shapes.

    The visibility SET behavior follows the standard PowerPoint timing tree.
    Each click group uses fade animEffect behaviors, with hold fill. Animations
    are genuine p:timing content; there are no macros or embedded executables.
    """
    if not steps:
        return
    timing = el('p:timing')
    tn = el('p:tnLst'); timing.append(tn)
    par = el('p:par'); tn.append(par)
    root = el('p:cTn', id='1', dur='indefinite', restart='never', nodeType='tmRoot')
    par.append(root)
    children = el('p:childTnLst'); root.append(children)
    seq = el('p:seq', concurrent='1', nextAc='seek'); children.append(seq)
    main = el('p:cTn', id='2', dur='indefinite', nodeType='mainSeq'); seq.append(main)
    click_list = el('p:childTnLst'); main.append(click_list)
    ident = 3
    for shape_ids in steps:
        click_par = el('p:par'); click_list.append(click_par)
        click_time = el('p:cTn', id=ident, fill='hold'); ident += 1
        click_par.append(click_time)
        cond = el('p:stCondLst'); cond.append(el('p:cond', delay='indefinite')); click_time.append(cond)
        click_children = el('p:childTnLst'); click_time.append(click_children)
        inner_par = el('p:par'); click_children.append(inner_par)
        inner_time = el('p:cTn', id=ident, fill='hold'); ident += 1
        inner_par.append(inner_time)
        cond = el('p:stCondLst'); cond.append(el('p:cond', delay='0')); inner_time.append(cond)
        effects = el('p:childTnLst'); inner_time.append(effects)
        for index, sid in enumerate(shape_ids):
            effect_par = el('p:par'); effects.append(effect_par)
            effect_time = el('p:cTn', id=ident, presetID='10', presetClass='entr', presetSubtype='0', fill='hold', grpId='0', nodeType='clickEffect' if index == 0 else 'withEffect'); ident += 1
            effect_par.append(effect_time)
            cond = el('p:stCondLst'); cond.append(el('p:cond', delay='0')); effect_time.append(cond)
            behaviors = el('p:childTnLst'); effect_time.append(behaviors)
            visibility = el('p:set'); behaviors.append(visibility)
            bhvr = el('p:cBhvr'); visibility.append(bhvr)
            vis_time = el('p:cTn', id=ident, dur='1', fill='hold'); ident += 1
            cond = el('p:stCondLst'); cond.append(el('p:cond', delay='0')); vis_time.append(cond)
            bhvr.append(vis_time)
            target = el('p:tgtEl'); target.append(el('p:spTgt', spid=sid)); bhvr.append(target)
            names = el('p:attrNameLst'); name = el('p:attrName'); name.text = 'style.visibility'; names.append(name); bhvr.append(names)
            to = el('p:to'); to.append(el('p:strVal', val='visible')); visibility.append(to)
            fade = el('p:animEffect', transition='in', filter='fade'); behaviors.append(fade)
            bhvr = el('p:cBhvr'); fade.append(bhvr)
            bhvr.append(el('p:cTn', id=ident, dur='500')); ident += 1
            target = el('p:tgtEl'); target.append(el('p:spTgt', spid=sid)); bhvr.append(target)
    for tag, event in [('p:prevCondLst', 'onPrev'), ('p:nextCondLst', 'onNext')]:
        conditions = el(tag)
        cond = el('p:cond', evt=event, delay='0')
        target = el('p:tgtEl'); target.append(el('p:sldTgt')); cond.append(target)
        conditions.append(cond); seq.append(conditions)
    build = el('p:bldLst')
    for ids in steps:
        for sid in ids:
            build.append(el('p:bldP', spid=sid, grpId='0', animBg='1'))
    timing.append(build)
    slide._element.append(timing)


class Scene:
    def __init__(self, number, section, title=None, subtitle=None, dark=False):
        self.number, self.dark = number, dark
        self.slide = prs.slides.add_slide(prs.slide_layouts[6])
        self.svg = []
        self.stage = 0
        self.steps = []
        self.notes = ''
        self.fg = WHITE if dark else INK
        self.muted = BLUE if dark else MUTED
        self.slide.background.fill.solid()
        self.slide.background.fill.fore_color.rgb = rgb(NAVY if dark else BG)
        self.svg.append(f'<rect width="1600" height="900" fill="#{NAVY if dark else BG}"/>')
        self.text('H / IQ', 66, 35, 110, 35, 25, ORANGE, True)
        self.text('ARCHITECTURE SOA & SERVICES WEB', 190, 41, 650, 30, 17, self.muted, True)
        self.text(section.upper(), 1190, 42, 340, 28, 16, self.muted, align='right')
        self.line(66, 92, 1534, 92, '365063' if dark else LINE, 1)
        if title:
            self.text(title, 66, 117, 1470, 75, 54, self.fg, True)
        if subtitle:
            self.text(subtitle, 69, 198, 1460, 54, 23, self.muted)
        self.line(66, 831, 1534, 831, '365063' if dark else LINE, 1)
        self.text('HOUSEIQ  /  PROJET SOA', 68, 847, 730, 25, 15, self.muted)
        self.text(f'{number:02d} / 09', 1370, 846, 161, 26, 17, self.muted, align='right')

    def remember(self, shape, markup):
        if self.stage:
            while len(self.steps) < self.stage:
                self.steps.append([])
            self.steps[self.stage - 1].append(shape.shape_id)
        self.svg.append(f'<g data-stage="{self.stage}">{markup}</g>')
        return shape

    def rect(self, x, y, w, h, fill, stroke=None, radius=0, width=1):
        s = self.slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE, px(x), px(y), px(w), px(h))
        if radius:
            s.adjustments[0] = min(0.15, radius / min(w, h))
        s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
        if stroke:
            s.line.color.rgb = rgb(stroke); s.line.width = Pt(width * .6)
        else:
            s.line.fill.background()
        return self.remember(s, f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="#{fill}" stroke="#{stroke or fill}" stroke-width="{width}"/>')

    def circle(self, x, y, r, fill):
        s = self.slide.shapes.add_shape(MSO_SHAPE.OVAL, px(x-r), px(y-r), px(2*r), px(2*r))
        s.fill.solid(); s.fill.fore_color.rgb = rgb(fill); s.line.fill.background()
        return self.remember(s, f'<circle cx="{x}" cy="{y}" r="{r}" fill="#{fill}"/>')

    def text(self, text, x, y, w, h, size=26, color=None, bold=False, align='left', font='Segoe UI'):
        color = color or self.fg
        font_file = ('consolab.ttf' if bold else 'consola.ttf') if font == 'Consolas' else ('segoeuib.ttf' if bold else 'segoeui.ttf')
        font_path = Path('C:/Windows/Fonts') / font_file
        if font_path.exists():
            measured = ImageFont.truetype(str(font_path), round(size * 4))
            longest = max(measured.getlength(line) / 4 for line in text.split('\n'))
            if longest > w * .975:
                size = round(size * w * .975 / longest, 2)
            required_height = size * 1.12 * len(text.split('\n'))
            if required_height > h:
                size = round(size * h / required_height, 2)
        s = self.slide.shapes.add_textbox(px(x), px(y), px(w), px(h))
        tf = s.text_frame
        tf.clear(); tf.word_wrap = False
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.TOP
        pieces = []
        for i, line in enumerate(text.split('\n')):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = line
            p.font.name = font; p.font.size = Pt(size * .6)
            p.font.bold = bold; p.font.color.rgb = rgb(color)
            p.space_before = Pt(0); p.space_after = Pt(0)
            p.line_spacing = 1.12
            p.alignment = {'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT}[align]
            anchor = {'left':'start','center':'middle','right':'end'}[align]
            tx = x if align == 'left' else x+w/2 if align == 'center' else x+w
            pieces.append(f'<text x="{tx}" y="{y+size+size*1.12*i}" text-anchor="{anchor}" fill="#{color}" font-family="{font}" font-size="{size}" font-weight="{600 if bold else 400}">{escape(line)}</text>')
        return self.remember(s, ''.join(pieces))

    def line(self, x1, y1, x2, y2, color=TEAL, width=2, arrow=False, dash=False):
        s = self.slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, px(x1), px(y1), px(x2), px(y2))
        s.line.color.rgb = rgb(color); s.line.width = Pt(width*.6)
        ln = s._element.spPr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}ln')
        if dash:
            ln.append(el('a:prstDash', val='dash'))
        if arrow:
            ln.append(el('a:tailEnd', type='triangle', w='med', len='med'))
        stroke = ' stroke-dasharray="8 6"' if dash else ''
        marker = f' marker-end="url(#arrow-{color})"' if arrow else ''
        return self.remember(s, f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#{color}" stroke-width="{width}"{stroke}{marker}/>')

    def pill(self, text, x, y, w, fill=TEAL, color=WHITE, size=18):
        self.rect(x,y,w,36,fill,radius=18)
        self.text(text,x+10,y+4,w-20,28,size,color,True,align='center')

    def node(self, x,y,w,h,kicker,title,detail,accent=TEAL,dark=False):
        self.rect(x,y,w,h,'213F54' if dark else WHITE, '3B596B' if dark else LINE, 12)
        self.rect(x,y,5,h,accent,radius=2)
        self.text(kicker.upper(),x+21,y+14,w-35,25,15,ORANGE if dark else accent,True)
        self.text(title,x+21,y+42,w-35,40,28,WHITE if dark else INK,True)
        self.text(detail,x+21,y+85,w-35,50,18,BLUE if dark else MUTED)

    def finalize(self, notes, duration, animate=False):
        self.notes = notes
        self.duration = duration
        self.slide.notes_slide.notes_text_frame.text = f'DURÉE CONSEILLÉE : {duration} secondes\n\n{notes}'
        transition = el('p:transition', spd='med', advClick='1')
        transition.append(el('p:fade'))
        self.slide._element.append(transition)
        if animate:
            native_animations(self.slide, self.steps)
        markers = ''.join(f'<marker id="arrow-{c}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#{c}"/></marker>' for c in [TEAL, ORANGE, BLUE, MUTED, WHITE, LINE, '8EADB9'])
        self.svg_doc = f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900"><defs>{markers}</defs>' + ''.join(self.svg) + '</svg>'
        (ASSETS/f'slide-{self.number:02}.svg').write_text(self.svg_doc,encoding='utf-8')
        return self


scenes=[]
s=Scene(1,'Projet HouseIQ',dark=True)
s.pill('JAVA  ×  PYTHON',72,160,207,TEAL)
s.text('HouseIQ',67,219,960,165,122,WHITE,True)
s.text('L’estimation immobilière,\nexposée en services.',74,402,1000,150,57,WHITE,True)
s.text('Du serveur SOAP au modèle de prédiction.',77,585,970,55,29,BLUE)
s.text('Contrat clair. Échanges structurés. Logique réutilisable.',77,655,1030,40,23,BLUE)
# Architectural house drawing, built entirely from editable shapes.
for dx,dy,col in [(0,0,TEAL),(50,40,'365B6B'),(100,80,'557582')]:
    x,y=1165+dx,330+dy
    s.line(x,y,x+100,y-85,col,5); s.line(x+100,y-85,x+200,y,col,5)
    s.line(x+20,y,x+20,y+155,col,5); s.line(x+180,y,x+180,y+155,col,5)
    s.line(x+20,y+155,x+180,y+155,col,5)
    s.rect(x+76,y+63,49,92,NAVY,col,0,3)
s.pill('SOAP',1132,684,112,'294A5D',WHITE)
s.pill('REST',1260,684,112,'294A5D',WHITE)
s.pill('ML',1388,684,92,ORANGE,NAVY)
scenes.append(s.finalize("Bonjour. Nous présentons HouseIQ, un projet d’estimation de prix immobiliers. Pour cette matière SOA, l’enjeu est de rendre un modèle Python accessible sous forme de services, avec un contrat et des échanges structurés.\n\nSource : code du projet, HousePriceService.java et rest-service/main.py.",15))

s=Scene(2,'01 / Contexte','Un modèle utile doit devenir accessible.','Le besoin : transformer les caractéristiques d’une maison en une estimation de prix.')
s.text('01',76,303,110,70,55,TEAL,True)
s.text('Décrire',205,305,660,55,39,INK,True)
s.text('Surface, qualité, quartier, année…',205,367,750,45,26,MUTED)
s.line(207,432,890,432,LINE,1)
s.text('02',76,467,110,70,55,TEAL,True)
s.text('Estimer',205,469,660,55,39,INK,True)
s.text('Un prix prédit, calculé par Random Forest.',205,533,790,50,26,MUTED)
s.rect(1040,297,492,357,NAVY,radius=16)
s.text('1 460',1081,328,401,113,85,WHITE,True)
s.text('maisons d’entraînement',1086,443,400,44,27,BLUE)
s.line(1085,504,1482,504,'365063',1)
s.text('Ames, Iowa · données Kaggle\nPrix en USD · surfaces en ft²',1086,531,416,95,24,WHITE)
s.rect(75,710,1457,72,PALE,radius=10)
s.text('OBJECTIF SOA',101,731,226,30,19,TEAL,True)
s.text('Réutiliser la même logique métier depuis plusieurs clients.',342,727,1160,38,26,INK)
scenes.append(s.finalize("HouseIQ part d’un besoin simple : saisir les caractéristiques d’une maison pour obtenir une estimation. Le modèle est entraîné sur 1 460 maisons du jeu de données Ames, utilisé par Kaggle. Les prix sont en dollars et les surfaces en pieds carrés. Notre objectif SOA est de rendre cette logique réutilisable par différents clients, sans leur demander de connaître scikit-learn. Il s’agit d’un prototype pédagogique sur des données historiques.\n\nSources : data/train.csv ; train_and_save_model.py ; README.md. Le nombre de lignes est vérifié dans le fichier CSV.",30))

s=Scene(3,'02 / Fondements','Un rôle précis pour chaque technologie.','Le contrat décrit. SOAP transporte les messages. REST donne accès au service Python.')
cards=[(72,'01','WSDL + XSD','Décrire le service','Opérations, types, messages,\nprotocole et adresse.',TEAL),(574,'02','SOAP / XML','Échanger avec Java','Le proxy client et JAX-WS\néchangent des enveloppes XML.',ORANGE),(1076,'03','REST / JSON','Appeler Python','FastAPI reçoit les données\net renvoie le résultat en JSON.',TEAL)]
for x,num,title,sub,body,accent in cards:
    s.rect(x,306,452,380,WHITE,LINE,14)
    s.text(num,x+30,332,95,52,38,accent,True)
    s.text(title,x+30,414,403,53,36,INK,True)
    s.text(sub,x+30,482,405,40,26,accent,True)
    s.text(body,x+30,550,405,86,23,MUTED)
s.text('SOAP est un protocole de messages ; REST est un style d’architecture.',80,739,1436,44,26,INK)
scenes.append(s.finalize("Trois notions structurent le projet. Le WSDL décrit le contrat du service et s’appuie sur XSD pour les types. SOAP définit l’enveloppe XML échangée entre le client Java et le service. REST est un style d’architecture ; ici, l’API FastAPI utilise HTTP et JSON. Le service Java joue le rôle d’adaptateur vers Python. On applique ainsi les notions du cours à deux langages différents.\n\nSources : CHapSOAP.pdf, Chap2Jakarta XML Web Services.pdf, RestPart1.pdf, XSD.pdf. Voir SOURCES.md pour les pages précises.",30))


def architecture(s, animated=False):
    """Identical completed diagram on the animation slide and export slide."""
    dark=s.dark
    c=BLUE if dark else MUTED
    line=BLUE if dark else TEAL
    def stage(n):
        s.stage=n if animated else 0
    # Server first, as requested.
    s.node(484,416,277,145,'1 · Fournisseur','Serveur SOAP','Java · Jakarta XML WS\nPort 7000',TEAL,dark)
    stage(1)
    s.node(485,256,276,115,'2 · Contrat publié','WSDL + XSD','Approche code-first',TEAL,dark)
    s.line(622,416,622,373,line,3,True)
    s.text('publication',647,379,175,28,18,c)
    stage(2)
    s.node(74,256,285,115,'3 · Préparation locale','Annuaire simulé','URL préconfigurée côté client',ORANGE,dark)
    stage(3)
    s.node(74,416,285,145,'4 · Consommateur','Client Java','Proxy JAX-WS\nService.create → getPort',TEAL,dark)
    s.line(215,371,215,413,ORANGE,2,True,True)
    s.text('lookup',237,380,130,26,18,c)
    s.line(485,311,398,311,line,2,False,True)
    s.line(398,311,398,393,line,2,False,True)
    s.line(398,393,333,432,line,2,True,True)
    s.text('lit le WSDL',374,274,106,26,16,c)
    stage(4)
    s.line(360,464,480,464,ORANGE,3,True)
    s.text('SOAP',370,422,101,32,22,ORANGE,True,align='center')
    s.text('XML',370,477,101,28,18,c,align='center')
    stage(5)
    s.node(921,416,276,145,'5 · Service métier','API REST','Python · FastAPI\nPort 8000',TEAL,dark)
    s.line(765,464,917,464,ORANGE,3,True)
    s.text('HTTP / JSON',772,422,143,31,19,ORANGE,True,align='center')
    s.text('POST /predict',772,477,143,29,17,c,align='center')
    stage(6)
    s.node(1305,416,227,145,'6 · Inférence locale','Random Forest','Pipeline scikit-learn\n510 arbres',TEAL,dark)
    s.line(1200,464,1300,464,ORANGE,3,True)
    s.text('predict()',1203,425,100,28,18,ORANGE,True,align='center')
    stage(7)
    s.line(1302,537,1202,537,line,2,True)
    s.line(918,537,766,537,line,2,True)
    s.line(481,537,362,537,line,2,True)
    s.text('prix',1203,559,98,27,18,c,align='center')
    s.text('réponse JSON',770,559,150,27,17,c,align='center')
    s.text('réponse XML',363,559,118,27,17,c,align='center')
    stage(8)
    s.rect(74,644,285,100,'213F54' if dark else WHITE,'3B596B' if dark else LINE,12)
    s.text('AUTRE CLIENT EXISTANT',95,655,250,23,15,ORANGE if dark else TEAL,True)
    s.text('Navigateur web',95,688,248,40,28,WHITE if dark else INK,True)
    s.line(363,699,1060,699,line,2,False,True)
    s.line(1060,699,1060,563,line,2,True,True)
    s.text('Accès direct à REST · HTTP / JSON',411,657,584,37,23,c)
    s.text('UDDI : simulation en mémoire, propre à chaque JVM.',76,780,920,30,19,c)
    s.text('→ requête     ← réponse',1150,780,380,30,19,c,align='right')
    s.stage=0


s=Scene(4,'03 / Construction animée','Tout commence par le serveur.','Le schéma se construit du contrat jusqu’au résultat, puis montre le second client.',True)
architecture(s,True)
scenes.append(s.finalize("Au départ, seul le fournisseur apparaît : le serveur SOAP Java.\n\nCLIC 1 — JAX-WS publie ce service avec Endpoint.publish. À partir du code annoté, il expose le WSDL et son schéma XSD : c’est une approche code-first.\nCLIC 2 — Le projet illustre aussi un annuaire UDDI. Il s’agit d’une simulation en mémoire ; le client enregistre lui-même une URL connue. Ce n’est donc pas une découverte distante.\nCLIC 3 — Le client obtient cette URL, lit le WSDL et crée un proxy dynamique avec Service.create et getPort, en utilisant l’interface Java existante.\nCLIC 4 — Il appelle predictPrice. Le proxy transforme l’appel en message SOAP ; le runtime JAX-WS le transmet à l’implémentation.\nCLIC 5 — Le service Java construit une requête JSON et appelle POST /predict sur FastAPI.\nCLIC 6 — FastAPI prépare les données et appelle localement le pipeline Random Forest.\nCLIC 7 — Le prix revient vers Java en JSON, puis vers le client en XML.\nCLIC 8 — Enfin, l’interface web existante emprunte un second chemin : elle appelle REST directement. Le schéma complet reflète ces deux parcours.\n\nSources : HousePriceServer.java, HousePriceClient.java, UDDIRegistry.java, HousePriceServiceImpl.java, rest-service/main.py, web/index.html. Les PDF décrivent publication, découverte et invocation ; la simulation locale est identifiée explicitement.",90,True))

s=Scene(5,'04 / Conception','La conception, en une image.','Deux accès à une même logique d’estimation ; des responsabilités séparées.')
architecture(s)
scenes.append(s.finalize("Voici la conception complète. À gauche, le client Java utilise SOAP ; en bas, le navigateur utilise REST directement. Au centre, Java expose le contrat et adapte les échanges vers Python. À droite, FastAPI prépare les entrées et utilise le modèle chargé en mémoire. Le WSDL sert à préparer le client ; il n’est pas renvoyé à chaque prédiction. Le modèle n’est pas un troisième serveur réseau. L’annuaire reste une simulation pédagogique, propre à chaque processus Java.\n\nLe schéma est fourni séparément dans conception-houseiq.svg et conception-houseiq.png. Sources : mêmes fichiers que la diapositive précédente.",35))
(OUT/'conception-houseiq.svg').write_text(s.svg_doc,encoding='utf-8')

s=Scene(6,'05 / Échange concret','Un appel métier, deux formats.','Extraits simplifiés du contrat publié et du pont Java → Python.')
s.pill('CLIENT → JAVA',74,284,244,TEAL)
s.pill('JAVA → PYTHON',834,284,263,TEAL)
s.rect(74,343,684,325,NAVY,radius=14)
s.text('<soap:Body>\n  <tns:predictPrice>\n    <houseFeatures>\n      <overallQual>7</overallQual>\n      <!-- autres champs -->\n    </houseFeatures>\n  </tns:predictPrice>\n</soap:Body>',98,366,644,284,25,WHITE,font='Consolas')
s.rect(834,343,696,325,NAVY,radius=14)
s.text('POST /predict\nContent-Type: application/json\n\n{\n  "OverallQual": 7,\n  "GrLivArea": 1800,\n  "YearBuilt": 2005, ...\n}',861,366,641,284,25,WHITE,font='Consolas')
s.line(775,498,818,498,ORANGE,4,True)
s.text('RETOUR',87,720,174,32,20,TEAL,True)
s.text('predicted_price (JSON)  →  predictedPrice (SOAP)  →  client',271,715,1206,51,27,INK,True)
scenes.append(s.finalize("Voici les formats échangés. À gauche, le corps SOAP contient l’opération predictPrice, puis le paramètre houseFeatures. C’est la structure du WSDL réellement généré. À droite, Java traduit ces caractéristiques en JSON pour FastAPI. Python renvoie predicted_price ; Java extrait ce nombre et le retourne dans la réponse SOAP sous le nom predictedPrice. Les extraits sont volontairement abrégés : l’enveloppe complète comprend aussi les namespaces et les autres caractéristiques.\n\nSources : analysis/evidence/generated.wsdl et generated.xsd, HousePriceServiceImpl.java. Aucun prix d’exemple n’est présenté comme une mesure exécutée.",40))

s=Scene(7,'06 / Vérification','Une architecture cohérente, des points à fiabiliser.','L’analyse distingue les éléments vérifiés des corrections nécessaires.')
s.rect(74,302,590,420,NAVY,radius=14)
s.text('VÉRIFIÉ',105,331,520,36,20,BLUE,True)
s.text('Le contrat est publié.',105,397,527,105,46,WHITE,True)
s.text('Compilation Java réussie.\nWSDL et XSD accessibles\nsur le serveur lancé.',108,537,519,143,28,WHITE)
for y,num,title,detail in [(306,'01','Aligner les requêtes SOAP','Utiliser la structure du WSDL généré.'),(453,'02','Rendre le lancement reproductible','Recréer l’environnement et figer les versions.'),(600,'03','Valider les résultats honnêtement','Faire échouer les tests sur une SOAP Fault.')]:
    s.circle(762,y+33,28,PALE)
    s.text(num,734,y+14,56,35,22,TEAL,True,align='center')
    s.text(title,817,y,695,48,31,INK,True)
    s.text(detail,820,y+60,695,61,24,MUTED)
scenes.append(s.finalize("L’analyse confirme que le service Java compile et publie bien son WSDL et son XSD. Elle met aussi en évidence des points à fiabiliser. Le fichier WSDL statique et les requêtes de test ne correspondent pas au contrat généré. L’environnement Python a été copié depuis une autre machine et doit être recréé avec des versions cohérentes. Enfin, les tests SOAP actuels affichent un succès même en cas de faute SOAP. Ces limites sont détaillées dans le rapport ; nous ne présentons pas une chaîne de prédiction entièrement validée.\n\nSource : analysis/ANALYSE_CODE_FR.md et analysis/evidence/. Les corrections ne sont pas appliquées au code de l’application.",30))

s=Scene(8,'07 / Conclusion','La valeur du projet : rendre le modèle réutilisable.','HouseIQ relie un contrat Java à une capacité de prédiction en Python.')
for x,num,title,body in [(75,'01','Décrire','Un contrat explicite\navec WSDL et XSD.'),(572,'02','Interconnecter','Des échanges SOAP/XML\net HTTP/JSON.'),(1069,'03','Réutiliser','Une logique Python\naccessible à plusieurs clients.')]:
    s.text(num,x,321,115,90,66,TEAL,True)
    s.line(x,433,x+450,433,LINE,2)
    s.text(title,x,473,454,67,40,INK,True)
    s.text(body,x+3,564,456,106,27,MUTED)
s.rect(75,717,1455,68,NAVY,radius=10)
s.text('Prochaine étape : fiabiliser les tests et le déploiement, puis mesurer la qualité des prédictions.',99,733,1408,45,24,WHITE)
scenes.append(s.finalize("Pour conclure, HouseIQ illustre trois principes : décrire le service par un contrat, interconnecter des composants de langages différents et réutiliser la logique de prédiction. Le choix de SOAP et REST permet de montrer deux façons d’exposer cette capacité. La suite consiste à fiabiliser les tests et le déploiement, puis à évaluer rigoureusement les prédictions du modèle servi.\n\nSources : synthèse de l’architecture et du rapport d’analyse.",25))

s=Scene(9,'Merci',dark=True)
s.circle(1281,390,149,'234559')
s.circle(1281,390,99,'306271')
s.circle(1281,390,47,ORANGE)
s.text('Merci pour\nvotre attention.',75,258,1155,251,91,WHITE,True)
s.text('À votre écoute.',83,597,1060,76,39,BLUE)
s.text('HouseIQ · Architecture SOA et services web',84,724,1320,45,24,BLUE)
scenes.append(s.finalize('Merci pour votre attention. Nous sommes à votre écoute pour les questions.',5))

assert sum(s.duration for s in scenes)==300
prs.save(OUT/'HouseIQ_SOA_5min_FR.pptx')
guide=['# HouseIQ — Notes de présentation (5 minutes)\n', 'F5 : commencer le diaporama. La diapositive 4 comporte huit clics d’animation. Les autres diapositives avancent au clic.\n']
for s in scenes:
    guide.append(f'## Diapositive {s.number} — {s.duration} secondes\n\n{s.notes}\n')
(OUT/'NOTES_ORALES_FR.md').write_text('\n'.join(guide),encoding='utf-8')
(ASSETS/'manifest.json').write_text(json.dumps([{'slide':s.number,'duration':s.duration,'animation_steps':len(s.steps),'svg':f'slide-{s.number:02}.svg'} for s in scenes],indent=2),encoding='utf-8')
print(f'Created {len(scenes)} slides, 300 seconds, {len(scenes[3].steps)} native animation clicks.')
