"""Generate standalone narrated HTML presentations, with embedded SVG and JS."""
from pathlib import Path
from html import escape
import json
import re

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'web' / 'assets'
TEAL, NAVY, ORANGE, MUTED = '#127d82', '#172f43', '#e8784f', '#657582'

def text(value,x,y,size=28,color=NAVY,bold=False):
    return ''.join(f'<text x="{x}" y="{y+i*size*1.25}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}">{escape(line)}</text>' for i,line in enumerate(value.split('\n')))

def rect(x,y,w,h,fill='#fff',stroke='#d6dedd'):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}"/>'

def base(title,subtitle,content,chapter='SOA / CALCÉO',dark=False):
    fg='#fff' if dark else NAVY
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" role="img" aria-label="{escape(title)}" font-family="Segoe UI, sans-serif">
    <defs><marker id="a" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill="{ORANGE}"/></marker><marker id="b" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill="{TEAL}"/></marker></defs>
    <rect width="1600" height="900" fill="{'#172f43' if dark else '#f5f4ef'}"/>
    {text('calcéo /',65,57,29,ORANGE,True)}{text(chapter,1110,55,17,'#bdd8e4' if dark else MUTED)}
    <path d="M65 92H1535M65 833H1535" stroke="{'#365063' if dark else '#d6dedd'}"/>
    {text(title,66,169,51,fg,True)}{text(subtitle,69,221,24,'#bdd8e4' if dark else MUTED)}
    {content}{text('ARCHITECTURE SOA & SERVICES WEB',67,870,17,'#bdd8e4' if dark else MUTED)}
    </svg>'''

def node(x,y,w,title,kicker,detail):
    return rect(x,y,w,140)+f'<rect x="{x}" y="{y}" width="5" height="140" rx="2" fill="{TEAL}"/>'+text(kicker,x+19,y+26,16,TEAL,True)+text(title,x+19,y+66,28,NAVY,True)+text(detail,x+19,y+102,18,MUTED)

def path(d,label='',x=0,y=0,back=False,dash=False):
    color=TEAL if back else ORANGE
    pattern='stroke-dasharray="7 5"' if dash else ''
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="3" marker-end="url(#{"b" if back else "a"})" {pattern}/>'+text(label,x,y,19,color)

def architecture():
    parts=[]
    def step(n,body): parts.append(f'<g data-stage="{n}">{body}</g>')
    step(0,node(484,417,277,'Serveur SOAP','01 · FOURNISSEUR','Java · JAX-WS\nPort 7100'))
    step(1,rect(484,260,277,110)+text('02 · CONTRAT',503,287,16,TEAL,True)+text('WSDL + XSD',503,326,29,NAVY,True)+text('Générés depuis Java',503,353,18,MUTED)+path('M622 416V375','publier',649,394,True))
    step(2,rect(74,260,278,110)+text('03 · ANNUAIRE PÉDAGOGIQUE',92,287,15,TEAL,True)+text('Annuaire HTTP',92,326,28,NAVY,True)+text('Hébergé par FastAPI',92,353,18,MUTED)+path('M480 311H356','référence',375,289,True,True))
    step(3,node(74,417,278,'Clients SOAP','04 · CONSOMMATEURS','Web : message XML\nJava : proxy JAX-WS')+path('M213 373V412','découvrir',235,397,True,True))
    step(4,path('M356 467H480','SOAP / XML',365,444)+text('calculate(a, b, operation)',366,618,23,MUTED))
    step(5,node(921,417,276,'API REST','05 · SERVICE MÉTIER','Python · FastAPI\nPort 8100')+path('M765 467H916','HTTP / JSON',772,444)+text('POST /calculate',774,495,18,MUTED))
    step(6,node(1305,417,229,'Calcul décimal','06 · LOGIQUE LOCALE','+    −    ×    ÷\nDecimal · Python')+path('M1202 467H1300','calculer',1220,445))
    step(7,path('M1302 537H1202','résultat',1214,580,True)+path('M918 537H765','JSON',808,580,True)+path('M480 537H357','XML',394,580,True))
    step(8,rect(74,655,278,96)+text('PARCOURS ALTERNATIF',92,681,15,TEAL,True)+text('Client REST',92,722,28,NAVY,True)+path('M356 710H1060V561','Même interface, accès direct à REST',438,679,True,True)+text('Annuaire partagé en mémoire ; protocole HTTP pédagogique, pas UDDI.',75,801,20,MUTED))
    return base('Du serveur à votre résultat.','L’architecture se construit au rythme de la narration.',''.join(parts),'LE VOYAGE D’UN CALCUL')

def build_html(title,brand,scenes,return_link,diagram_link,target):
    css=(ASSETS/'presentation.css').read_text(encoding='utf-8')
    speech=(ASSETS/'speech.js').read_text(encoding='utf-8')
    engine=(ASSETS/'presentation.js').read_text(encoding='utf-8')
    data=json.dumps({'title':title,'scenes':scenes},ensure_ascii=False).replace('</','<\/')
    document=f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title><style>{css}</style></head>
    <body><header class="present-header"><a class="brand" href="{return_link}">{brand} <span>/</span></a><div class="header-links"><a href="{diagram_link}" download>Télécharger le schéma</a><button class="quiet" id="fullscreen" type="button">Plein écran</button></div></header>
    <main><div class="stage-wrap"><div class="stage" id="stage" aria-label="Diapositive"></div></div>
    <section class="narration" aria-label="Texte de la narration"><div class="caption-label">LA VOIX DU PROJET</div><p class="caption" id="caption" aria-live="polite"></p></section>
    <nav class="toolbar" aria-label="Contrôles de présentation"><div class="actions"><button id="previous" aria-label="Étape précédente">←</button><span class="counter" id="counter"></span><button id="next" aria-label="Étape suivante">→</button><button id="play" class="primary">Écouter</button><button id="replay" aria-label="Relire cette étape">Relire</button><button id="stop">Arrêter</button></div>
    <label class="auto-label"><input id="auto" type="checkbox" checked>Enchaîner les étapes</label><span class="hint">← → pour naviguer · Espace pour la voix</span><div class="progress"><span id="progress"></span></div></nav>
    <details class="preferences"><summary>Choisir la voix et la vitesse</summary><div class="voice-fields"><label>Voix française <select data-voice aria-label="Voix française"></select></label><label>Vitesse <input data-rate type="range" min="0.8" max="1.2" step="0.05" value="1" aria-label="Vitesse de narration"><span data-rate-label>1,00 ×</span></label></div><p class="voice-status" data-voice-status></p></details>
    </main><script>{speech}</script><script>window.PRESENTATION={data};</script><script>{engine}</script></body></html>'''
    target.write_text(document,encoding='utf-8')

def calc():
    scenes=[]
    def add(title,speech,svg,**kwargs): scenes.append(dict(title=title,speech=speech,svg=svg,**kwargs))
    hero=text('8 × 7',989,494,137,'#fff',True)+text('= 56',1091,649,108,ORANGE,True)+text('Un calcul simple.\nUne architecture complète.',77,412,67,'#fff',True)+text('SOAP Java · REST Python · interface web',83,647,27,'#bdd8e4')
    add('Calcéo — une calculatrice orientée services','Bienvenue dans Calcéo. Un calcul comme huit fois sept paraît simple. Nous allons suivre son parcours pour comprendre une architecture orientée services : un contrat SOAP en Java, une API REST en Python et une interface web. La voix et les schémas avancent ensemble.',base('Calcéo','Comprendre les services, un calcul à la fois.',hero,dark=True))
    body=''
    for i,(symbol,name) in enumerate([('+','Addition'),('−','Soustraction'),('×','Multiplication'),('÷','Division')]):
        x=75+i*380
        body+=rect(x,320,310,310)+text(symbol,x+99,461,101,TEAL,True)+text(name,x+29,579,31,NAVY,True)
    body+=text('Une même règle de calcul, quel que soit le client.',80,750,33,NAVY,True)
    add('Le contexte','Le besoin est de proposer quatre opérations, avec des résultats cohérents pour tous les clients. Les règles sont écrites une seule fois dans le service Python. L’interface saisit les nombres, et le service Java rend ce calcul accessible aux consommateurs SOAP.',base('Quatre opérations. Une seule logique métier.','L’interface demande ; le service calcule.',body))
    diagram=architecture()
    speeches=[
        ('Le serveur SOAP','Commençons par le serveur. La classe Java implémente l’opération calculate. Jakarta XML Web Services publie cette implémentation avec Endpoint point publish. C’est notre fournisseur de service.'),
        ('Le contrat WSDL','À partir de l’interface Java annotée, le runtime produit le WSDL et son schéma XSD. Ils décrivent les opérations, les paramètres, les types et l’adresse du service. Le contrat est accessible en ajoutant point d’interrogation WSDL à son adresse.'),
        ('La publication dans l’annuaire','Le serveur publie ensuite la référence de ce contrat dans un annuaire partagé, hébergé par FastAPI. Les processus peuvent consulter cet annuaire par HTTP. Il illustre la découverte de services, mais ne prétend pas implémenter le standard UDDI.'),
        ('Les clients','Le client retrouve l’adresse du service dans l’annuaire. Le client Java lit le WSDL et crée un proxy dynamique. Le client web fourni construit directement son message XML conformément au même contrat. Dans les deux cas, le calcul reste distant.'),
        ('La requête SOAP','Le client demande une opération, par exemple huit multiplié par sept. Le message SOAP contient une enveloppe et un corps avec l’opération calculate. Le runtime du serveur désérialise ces paramètres et appelle la méthode Java.'),
        ('Le pont vers REST','Java transforme les paramètres en JSON avec la bibliothèque Gson. Il envoie une requête HTTP POST vers le service Python, sur la ressource calculate. Le service Java est un adaptateur : il ne réécrit pas les règles arithmétiques.'),
        ('Le calcul Python','FastAPI valide les entrées, puis la logique Python utilise Decimal pour le calcul. Cela permet notamment d’obtenir exactement zéro virgule trois pour zéro virgule un plus zéro virgule deux. La division par zéro produit une erreur explicite.'),
        ('Le retour du résultat','Le moteur renvoie cinquante-six. FastAPI sérialise le résultat en JSON. Java lit cette réponse puis son runtime la sérialise dans une réponse SOAP. Le client affiche le résultat. La voix du navigateur peut également le lire.'),
        ('La conception complète','Voici la conception complète. La même interface propose aussi un parcours REST direct, qui évite le pont SOAP. Le choix du protocole ne change pas la logique de calcul. Le contrat prépare l’appel ; il n’est pas régénéré par le client à chaque opération.')
    ]
    for step,(title,speech) in enumerate(speeches): add(title,speech,diagram,group='architecture',step=step)
    (ASSETS/'conception.svg').write_text(diagram,encoding='utf-8')
    (ROOT/'docs'/'conception.svg').write_text(diagram,encoding='utf-8')
    body=rect(75,313,704,375,NAVY,NAVY)+text('SOAP / XML',107,363,23,'#bdd8e4',True)+text('<tns:calculate>\n  <a>8</a>\n  <b>7</b>\n  <operation>multiply</operation>\n</tns:calculate>',106,427,28,'#fff')+rect(830,313,700,375,NAVY,NAVY)+text('REST / JSON',861,363,23,'#bdd8e4',True)+text('{\n  "a": "8", "b": "7",\n  "operation": "multiply"\n}\n→ "value": "56"',861,427,31,'#fff')+text('Une erreur métier reste une erreur dans les deux parcours.',80,762,29,NAVY,True)
    add('Des échanges lisibles','Cet exemple montre le même appel dans deux formats. SOAP utilise des balises XML et REST échange ici du JSON. Les données décimales sont transportées sans conversion inutile en nombres flottants. Si le diviseur vaut zéro, REST répond par une erreur HTTP et Java transmet une faute SOAP ; aucun résultat fictif n’est affiché.',base('Deux formats, le même calcul.','Extraits simplifiés des messages échangés.',body))
    body=text('01',80,396,76,TEAL,True)+text('Décrire',80,499,45,NAVY,True)+text('Un contrat explicite.',80,568,27,MUTED)+text('02',580,396,76,TEAL,True)+text('Interconnecter',580,499,45,NAVY,True)+text('Java et Python.',580,568,27,MUTED)+text('03',1080,396,76,TEAL,True)+text('Réutiliser',1080,499,45,NAVY,True)+text('Plusieurs clients.',1080,568,27,MUTED)+rect(78,708,1450,72,NAVY,NAVY)+text('Le calcul est simple ; la séparation des responsabilités fait la valeur du projet.',103,753,28,'#fff')
    add('Conclusion','Calcéo montre que la valeur d’une architecture orientée services ne vient pas de la complexité du calcul. Elle vient du contrat, de la séparation des responsabilités et de la réutilisation de la logique métier. Nous pouvons faire évoluer l’interface ou ajouter un client sans dupliquer les règles arithmétiques.',base('La simplicité du calcul révèle l’architecture.','Contrat, interopérabilité, réutilisation.',body))
    add('Merci pour votre attention','Merci pour votre attention. Vous pouvez maintenant revenir à la calculatrice et comparer les parcours SOAP et REST.',base('Merci pour votre attention.','',text('À vous de calculer.',82,473,87,'#fff',True)+text('8 × 7 = 56',85,655,69,ORANGE,True),dark=True))
    build_html('Calcéo — présentation narrée','calcéo',scenes,'index.html','assets/conception.svg',ROOT/'web'/'presentation.html')
    print(f'Calculator: {len(scenes)} narrated scenes.')

def houseiq():
    folder=ROOT.parent/'presentation'
    if not (folder/'NOTES_ORALES_FR.md').exists(): return
    notes=(folder/'NOTES_ORALES_FR.md').read_text(encoding='utf-8')
    blocks=re.split(r'## Diapositive \d+[^\n]*\n',notes)[1:]
    scenes=[]
    for i,block in enumerate(blocks,1):
        svg=(folder/'assets'/f'slide-{i:02}.svg').read_text(encoding='utf-8')
        if i==4:
            content=block.split('\nSources :')[0]
            paragraphs=[part.strip() for part in re.split(r'CLIC \d+ — ',content) if part.strip()]
            for step,paragraph in enumerate(paragraphs):
                scenes.append({'title':f'HouseIQ — architecture, étape {step+1}','speech':paragraph,'svg':svg,'group':'architecture','step':step})
        else:
            content=re.split(r'\n(?:Sources? :|Le schéma est fourni)',block)[0].strip()
            scenes.append({'title':f'HouseIQ — diapositive {i}','speech':content,'svg':svg})
    build_html('HouseIQ — présentation narrée','HouseIQ',scenes,'../calculatrice-soa/web/index.html','conception-houseiq.svg',folder/'HouseIQ_narre.html')
    print(f'HouseIQ: {len(scenes)} narrated scenes.')

if __name__=='__main__':
    calc()
    houseiq()
