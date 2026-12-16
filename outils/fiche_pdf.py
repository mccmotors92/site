"""Fiche PDF d'une auto (français) à partir du bloc `donnees` d'index.html.
Usage : python3 outils/fiche_pdf.py <id> <sortie.pdf> [dossier_polices]
Rendu : HTML -> PDF par Google Chrome headless. Polices : @fontsource (npm pack
@fontsource/cormorant-garamond @fontsource/inter), dossier par défaut /root/fiche."""
import re, json, sys, os, subprocess, datetime, html, tempfile
from PIL import Image
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ident, sortie = sys.argv[1], sys.argv[2]
POL = sys.argv[3] if len(sys.argv) > 3 else '/root/fiche'
s = open(os.path.join(RACINE, 'index.html'), encoding='utf-8').read()
d = json.loads(re.search(r'<script id="donnees"[^>]*>(.*?)</script>', s, re.S).group(1))
rub = None
for k in ('vehicules', 'projets'):
    for x in d[k]:
        if x['id'] == ident: e, rub = x, k
c = d['contact']
E_ = html.escape
tmp = tempfile.mkdtemp()
def img(src, w=1100, q=64):
    src = src.split('?')[0]; p = os.path.join(RACINE, src); o = os.path.join(tmp, os.path.basename(src))
    i = Image.open(p).convert('RGB'); i.thumbnail((w, w)); i.save(o, quality=q, optimize=True)
    return 'file://' + o
def font(fam, f, w, st):
    return f"@font-face{{font-family:'{fam}';font-weight:{w};font-style:{st};src:url('file://{f}')}}"
cg = os.path.join(POL, 'fontsource-cormorant-garamond-5.3.0/files/cormorant-garamond-latin-')
it = os.path.join(POL, 'fontsource-inter-5.3.0/files/inter-latin-')
ff = ''.join([font('CG', cg + f'{w}-{st}.woff2', w, st) for w in (400, 500, 600) for st in ('normal', 'italic')]
             + [font('IN', it + f'{w}-normal.woff2', w, 'normal') for w in (300, 400, 500, 600)])
mob = c['whatsapp'][2:]; mob = '0' + ' '.join([mob[0]] + [mob[i:i+2] for i in range(1, 9, 2)])
page = f"mccmotors.fr/v/{ident}.html"
label = 'Autos à restaurer' if rub == 'projets' else 'Nos voitures'
sous = ' · '.join(x for x in [e.get('annee', ''), e.get('couleur', '')] if x)
nom = f"{e['marque']} {e['modele']}"
special = e.get('special') and datetime.date.today().isoformat() <= e['special']
car = ''.join(f"<tr><td>{E_(k)}</td><td>{E_(v)}</td></tr>" for k, v in e.get('caracteristiques', {}).items())
desc = ''.join(f"<p>{E_(p)}</p>" for p in e.get('description', []))
# Bloc propre à la fiche PDF (pas affiché sur le site)
desc += ''.join(f"<h4>{E_(b['titre'])}</h4><ul>" + ''.join(f"<li>{E_(x)}</li>" for x in b['points']) + '</ul>' for b in e.get('fiche_pdf', []))
def trav(t):
    out = ''
    for x in t:
        if isinstance(x, dict):
            out += f"<h4>{E_(x['titre'])}</h4><ul>" + ''.join(f"<li>{E_(p)}</li>" for p in x['points']) + '</ul>'
        else: out += f"<ul><li>{E_(x)}</li></ul>"
    return out
titre_tr = 'Travaux à prévoir' if rub == 'projets' else 'Travaux réalisés'
photos = ''.join(f"<div class='ph'><img src='{img(p)}'></div>" for p in e.get('photos', []))
atel = ''.join(f"<figure><img src='{img(a['src'], 1100)}'><figcaption>{E_(a.get('legende',''))}</figcaption></figure>" for a in e.get('atelier', []))
nv = len(e.get('videos', []))
pr = e.get('pieces_rempl', [])
pieces = ''
if pr:
    hp_ = any(x.get('prix') is not None for x in pr)
    lignes = ''.join(f"<tr><td class='d'>{E_(x['designation'])}</td><td class='r'>{E_(str(x['ref']))}</td><td class='n'>{E_(str(x['qte']))}</td>" + (f"<td class='n'>{x['prix']:.2f} €</td>" if hp_ else '') + "</tr>" for x in pr)
    pieces = ("<div class='np pr'><h2>Pièces remplacées</h2><table><tr><th>Désignation</th><th>Réf.</th><th class='n'>Qté</th>" + ("<th class='n'>Prix public TTC</th>" if hp_ else '') + "</tr>" + lignes + "</table>"
              + (f"<p class='fin'><b>{E_(e['pieces_rempl_bilan'])}</b></p>" if e.get('pieces_rempl_bilan') else '') + "</div>")
services = ["Achat et vente de voitures classiques, anglaises en particulier : des voitures qui roulent, contrôlées et documentées.",
 "Autos à restaurer : des bases saines, en l'état ou restaurées selon votre cahier des charges, sous notre supervision.",
 "Supervision de restauration : un interlocuteur unique, un réseau d'ateliers partenaires en France et en Europe, un suivi photographié à chaque étape.",
 "Recherche sur mesure de l'auto que vous cherchez.",
 "Sourcing de pièces, en France, en Europe et au-delà, réservé à nos clients.",
 "Démarches d'immatriculation des véhicules de collection.",
 "Livraison à tarif préférentiel, logistique dans le monde entier en porte-à-porte.",
 "Vente à distance : vidéos et visite en visio, solde réglé à la livraison (acompte non remboursable, transport payé d'avance)."]
pied = f"MCC Motors · {c['telephone']} · {c['email']} · mccmotors.fr"
H = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>{E_(nom)} — MCC Motors</title><style>{ff}
@page{{size:A4;margin:16mm 15mm 18mm;@bottom-left{{content:"{pied}";font:300 7.5pt IN;color:#6b6656}}@bottom-right{{content:counter(page) " / " counter(pages);font:300 7.5pt IN;color:#6b6656}}}}
body{{font:400 9.6pt/1.5 IN;color:#1d1d1b;hyphens:auto;margin:0}}
.lab{{font:500 7.5pt IN;letter-spacing:.32em;text-transform:uppercase;color:#a87b4f}}
.tete{{background:#0f241b;color:#ede3cc;padding:9mm 9mm 8mm;display:flex;justify-content:space-between;align-items:flex-start}}
.tete img{{height:13mm}} h1{{font:500 30pt/1.05 CG;margin:3mm 0 2mm;color:#ede3cc}}
.acc{{font:italic 400 13pt/1.35 CG;color:#d8ccb0;margin:0;max-width:120mm}}
.vig{{width:100%;height:96mm;object-fit:cover;object-position:center 60%;display:block;margin:0}}
.coord{{display:grid;grid-template-columns:1fr 1fr;gap:1.5mm 8mm;font-size:8.4pt;margin:5mm 0}} .coord b{{font:500 7pt IN;letter-spacing:.2em;color:#a87b4f;margin-right:2mm}}
.bas{{display:grid;grid-template-columns:62mm 1fr;gap:9mm}}
.prix{{font:500 26pt CG;color:#0f241b;margin:1mm 0 2mm}} .sp{{color:#a87b4f;font-weight:500;margin:0 0 1.5mm}} .pn{{color:#555;font-size:8.6pt;margin:0 0 1.5mm}}
table{{width:100%;border-collapse:collapse;font-size:8.6pt}} td{{border-top:.3mm solid #d9d2c0;padding:1.2mm 0;vertical-align:top}} td:first-child{{color:#6b6656;width:30mm;font-size:7.4pt;letter-spacing:.14em;text-transform:uppercase;padding-top:2mm}}
h2{{font:500 19pt CG;color:#0f241b;margin:0 0 4mm;border-bottom:.3mm solid #a87b4f;padding-bottom:2mm}}
h4{{font:500 7.5pt IN;letter-spacing:.25em;text-transform:uppercase;color:#a87b4f;margin:4mm 0 1.5mm}}
ul{{margin:0;padding-left:5mm}} li{{margin:.8mm 0}} p{{margin:0 0 2.6mm}}
.np{{break-before:page}}
.grille{{display:grid;grid-template-columns:1fr 1fr;gap:4mm}} .ph img{{width:100%;height:62mm;object-fit:cover;display:block}}
figure{{margin:0;break-inside:avoid}} figure img{{width:100%;height:66mm;object-fit:cover;display:block}} figcaption{{font-size:8pt;color:#555;margin-top:1.5mm}}
.fin{{font-size:8.4pt;color:#555;margin-top:5mm}}
.pr table{{font-size:8.2pt}} .pr th{{font:500 6.8pt IN;letter-spacing:.18em;text-transform:uppercase;color:#6b6656;text-align:left;padding:0 0 1.5mm}} .pr td{{padding:1mm 2mm 1mm 0}} .pr td.d{{width:auto;font-size:8.2pt;letter-spacing:0;text-transform:none;color:#1d1d1b;padding-top:1mm}} .pr .r{{color:#6b6656;font-size:7.6pt}} .pr .n{{text-align:right;white-space:nowrap}}
</style></head><body>
<div class="tete"><div><div class="lab">{label}</div><div class="lab" style="color:#d8ccb0;margin-top:5mm">{E_(sous)}</div><h1>{E_(nom)}</h1><p class="acc">{E_(e.get('accroche',''))}</p></div><img src="file://{os.path.join(RACINE,'img/logo-mcc.png')}"></div>
<img class="vig" src="{img(e['vignette'],1800,80)}">
<div class="coord"><div><b>SITE</b>{page}</div><div><b>FIXE</b>{c['telephone']}</div><div><b>PORTABLE</b>{mob} (SMS et WhatsApp)</div><div><b>E-MAIL</b>{c['email']}</div></div>
<div class="bas"><div><div class="lab">Prix</div><div class="prix">{E_(e.get('prix') or 'Nous consulter')}</div>
{"<p class='sp'>Prix spécial déstockage jusqu'au 31 décembre.</p>" if special else ""}
<p class="pn">Prix toutes taxes comprises, hors frais d'immatriculation.</p><p class="pn">{E_(e.get('prix_note',''))}</p></div>
<table>{car}</table></div>
<div class="np"><h2>Présentation</h2>{desc}{('<h2 style="margin-top:6mm">Travaux réalisés</h2>'+trav(e['travaux_realises'])) if e.get('travaux_realises') else ''}{('<h2 style="margin-top:6mm">'+titre_tr+'</h2>'+trav(e['travaux'])) if e.get('travaux') else ''}</div>
{pieces}
{('<div class="np"><h2>Photos</h2><div class="grille">'+photos+'</div></div>') if photos else ''}
{('<div class="np"><h2>À l\'atelier</h2><div class="grille">'+atel+'</div></div>') if atel else ''}
<div class="np"><h2>MCC Motors, nos services</h2><p>MCC Motors est un garage spécialisé en véhicules anciens, qui propose une palette complète de services automobiles pour les particuliers et professionnels. Tous nos véhicules sont en stock dans nos locaux, à jour administrativement et en notre pleine propriété.</p>
<ul>{''.join(f'<li>{x}</li>' for x in services)}</ul>
<h2 style="margin-top:8mm">Nous contacter</h2><table>
<tr><td>Téléphone</td><td>{c['telephone']}</td></tr><tr><td>Portable, SMS et WhatsApp</td><td>{mob}</td></tr><tr><td>E-mail</td><td>{c['email']}</td></tr><tr><td>Site</td><td>mccmotors.fr — page de l'auto : {page}</td></tr></table>
<p class="fin">MCC Motors — voitures classiques, restauration et recherche sur mesure. Auto vendue en l'état. Présentation sur pont sur rendez-vous. Livraison à tarif préférentiel, logistique dans le monde entier en porte-à-porte. Vente à distance : vidéos et visite en visio, solde réglé à la livraison (acompte non remboursable, transport payé d'avance).{f' Vidéos de l’auto sur sa page du site ({nv}).' if nv else ''}</p>
<p class="fin">Réf. MCC-{ident}</p></div>
</body></html>"""
hp = os.path.join(tmp, 'f.html'); open(hp, 'w', encoding='utf-8').write(H)
subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--allow-file-access-from-files',
                '--no-pdf-header-footer', f'--print-to-pdf={os.path.abspath(sortie)}', 'file://' + hp], check=True,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(sortie, os.path.getsize(sortie))
