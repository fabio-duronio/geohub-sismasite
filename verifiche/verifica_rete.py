#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verifica_rete.py — v1.12.1: richieste di rete, integrità delle librerie, CSP, testi di
stampa e CSV. INGV (eventi) e ISPRA ITHACA sono simulati: nessuna richiesta esce.

Uso:  python3 verifiche/verifica_rete.py        (LIBS_DIR come in verifica_interfaccia.py)
"""
import functools, http.server, os, socketserver, sys, threading
from playwright.sync_api import sync_playwright

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIBS = os.environ.get("LIBS_DIR")


class Muto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Muto, directory=RADICE))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{httpd.server_address[1]}/index.html"

falliti, totale = [], 0
richieste = []
GIU = {"ingv": False, "ithaca": False}


def esito(nome, ok):
    global totale
    totale += 1
    print(("  [OK]   " if ok else "  [FAIL] ") + nome)
    if not ok:
        falliti.append(nome)


def prova(nome, js, pg):
    try:
        ok = bool(pg.evaluate(js))
    except Exception as e:
        ok = False
        nome += " — " + str(e).splitlines()[0][:120]
    esito(nome, ok)


def rotta(r):
    u = r.request.url
    if u.startswith("http://127.0.0.1"):
        return r.continue_()
    richieste.append(u)
    cors = {"Access-Control-Allow-Origin": "*"}
    if "webservices.ingv.it" in u:
        return r.abort() if GIU["ingv"] else r.fulfill(body="", headers=cors, content_type="text/plain")
    if "sinacloud.isprambiente.it" in u:
        return r.abort() if GIU["ithaca"] else r.fulfill(body='{"features":[]}', headers=cors, content_type="application/json")
    if LIBS:
        for chiave, f, tipo in (("leaflet.js", "leaflet-1.9.4/package/dist/leaflet.js", "application/javascript"),
                                ("leaflet.css", "leaflet-1.9.4/package/dist/leaflet.css", "text/css"),
                                ("chart.umd", "chart.js-4.4.4/package/dist/chart.umd.js", "application/javascript")):
            if chiave in u:
                return r.fulfill(path=os.path.join(LIBS, f), content_type=tipo, headers=cors)
        return r.abort()
    if "cdn" in u or "unpkg" in u:
        return r.continue_()
    return r.abort()


def quante(chiave):
    return sum(chiave in u for u in richieste)


def calcola(pg, lat="42.0480", lon="13.9260"):
    pg.fill("#lat", lat); pg.fill("#lon", lon)
    pg.click("#btnCalc"); pg.wait_for_timeout(600)


CSV = "(()=>{ const o=window.scaricaCsv; let out=null; window.scaricaCsv=(n,r)=>{out=r}; esportaParametriCsv(); window.scaricaCsv=o; return out; })()"
# integrità attese (sha384 dei file dei pacchetti npm, identici a quelli serviti dalle CDN)
SRI = {
    "leaflet.js": "sha384-cxOPjt7s7Iz04uaHJceBmS+qpjv2JkIHNVcuOrM+YHwZOmJGBXI00mdUXEq65HTH",
    "leaflet.css": "sha384-sHL9NAb7lN7rfvG5lfHpm643Xkcjzp4jFvuavGOndn6pjVqS6ny56CAt3nsEVT4H",
    "chart.umd.js": "sha384-G436+Z2nlA8+PNoeRvWdxKbvOf8E/y+lYxqht2iBwNHTQDV5CJr3+AGVj8fGZi5t",
}

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 1000})
    pg.route("**/*", rotta)
    pg.add_init_script("window.__csp=[]; document.addEventListener('securitypolicyviolation', e=>window.__csp.push(e.violatedDirective+' '+e.blockedURI));")
    errori = []
    pg.on("pageerror", lambda e: errori.append(str(e)))
    pg.goto(BASE, wait_until="load")
    # niente wait_for_function: usa eval, vietato dalla CSP che qui resta attiva
    for _ in range(600):
        if pg.evaluate("typeof lastResults !== 'undefined' && !!lastResults"):
            break
        pg.wait_for_timeout(100)
    calcola(pg)

    print("Rete")
    esito("col calcolo nessuna richiesta a INGV eventi", quante("webservices.ingv.it") == 0)
    esito("col calcolo nessuna richiesta a ISPRA ITHACA", quante("sinacloud.isprambiente.it") == 0)
    pg.click('#tab-inquadramento')
    pg.select_option("#s3Raggio", "50"); pg.select_option("#s5Raggio", "20"); pg.wait_for_timeout(300)
    esito("cambiare i filtri prima del clic non invia nulla", quante("webservices.ingv.it") + quante("sinacloud") == 0)
    prova("i pulsanti dicono che inviano le coordinate",
          "['s3Btn','s5Btn'].every(i=>/invia le coordinate/i.test(document.getElementById(i).textContent))", pg)
    pg.evaluate("entraStampa()")
    prova("in stampa: eventi «non interrogato»", "/non interrogato/i.test(document.getElementById('s3Body').textContent)", pg)
    prova("in stampa: faglie «non interrogato»", "/non interrogato/i.test(document.getElementById('s5Body').textContent)", pg)
    pg.evaluate("esciStampa()")
    pg.click('#tab-inquadramento')
    pg.click("#s3Btn"); pg.click("#s5Btn"); pg.wait_for_timeout(500)
    esito("su clic: INGV interrogato", quante("webservices.ingv.it") == 1)
    esito("su clic: ITHACA interrogato", quante("sinacloud.isprambiente.it") == 1)
    calcola(pg, "45.4642", "9.1900")
    prova("nuovo calcolo: di nuovo «non interrogato»",
          "['s3Body','s5Body'].every(i=>/non interrogato/i.test(document.getElementById(i).textContent))", pg)
    esito("nuovo calcolo: nessuna nuova richiesta", quante("webservices.ingv.it") == 1 and quante("sinacloud") == 1)
    GIU["ingv"] = GIU["ithaca"] = True
    pg.click('#tab-inquadramento')
    pg.click("#s3Btn"); pg.click("#s5Btn"); pg.wait_for_timeout(500)
    prova("servizio non raggiungibile: messaggio in italiano senza testo tecnico",
          "['s3Body','s5Body'].every(i=>{const t=document.getElementById(i).textContent; return /non raggiungibile/.test(t) && !/fetch|TypeError/i.test(t)})", pg)

    print("Privacy, SRI, CSP")
    prova("nota privacy a video: mappa e MPS04 trasmettono le coordinate",
          "(()=>{const e=document.getElementById('notaPrivacy'); return !!e && ['trasmette','OpenStreetMap','Esri','MPS04','indirizzo IP'].every(s=>e.textContent.includes(s))})()", pg)
    for nome, atteso in SRI.items():
        prova(f"SRI su {nome}",
              f"(()=>{{const e=[...document.querySelectorAll('script[src],link[rel=stylesheet]')].find(x=>(x.src||x.href).endsWith('/{nome}')); return !!e && e.integrity==='{atteso}' && e.crossOrigin!==null}})()", pg)
    prova("CSP con elenco dei server",
          "(()=>{const m=document.querySelector('meta[http-equiv=Content-Security-Policy]'); return !!m && ['default-src','connect-src','https://webservices.ingv.it','https://sinacloud.isprambiente.it','https://mps04-ws.pi.ingv.it','https://server.arcgisonline.com'].every(s=>m.content.includes(s))})()", pg)
    prova("nessuna violazione della CSP", "window.__csp.length===0", pg)

    print("k_h, k_v di SLO e SLC")
    for sl in ("SLO", "SLC"):
        pg.click(f"#lsSeg button[data-ls={sl}]")
        prova(f"video {sl}: k_h e k_v non riportati",
              "['kpiKh','kpiKv','outKh2','outKv2'].every(i=>document.getElementById(i).textContent.trim().startsWith('–'))", pg)
    pg.click("#lsSeg button[data-ls=SLV]")
    prova("video SLV: k_h presente", "/\\d/.test(document.getElementById('kpiKh').textContent)", pg)
    prova("CSV: β_s, k_h, k_v vuoti per SLO e SLC, presenti per SLD e SLV",
          f"(()=>{{const r={CSV}; const h=r.find(x=>x.some(c=>/^kh\\b|^k_h/i.test(String(c)))); const col=[/(β|beta)/i,/^k_?h/i,/^k_?v/i].map(re=>h.findIndex(c=>re.test(String(c)))); "
          "const riga=s=>r.find(x=>x[0]===s && x.length===h.length); return col.every(i=>i>=0) && ['SLO','SLC'].every(s=>col.every(i=>riga(s)[i]==='')) && ['SLD','SLV'].every(s=>col.every(i=>riga(s)[i]!==''))})()", pg)

    print("Testi e stampa")
    prova("selettore MPS04: «periodo di ritorno» al posto di T_R",
          "[...document.querySelectorAll('#hzPoe option')].every(o=>!o.textContent.includes('T_R') && /periodo di ritorno/i.test(o.textContent))", pg)
    prova("legenda: S_dv senza virgola", "designChart.data.datasets.every(d=>!d.label.includes('Sd,v')) && !document.body.innerHTML.includes('S<sub>d,v</sub>')", pg)
    pg.evaluate("entraStampa()")
    prova("pag. 1 senza titolo ripetuto", "document.getElementById('stAllegato').textContent.trim()===''", pg)
    prova("stampa: il minimo verticale differisce da Spettri-NTC 1.0.3 ed è escluso dalla verifica",
          "(()=>{const t=document.getElementById('stAvvisi').textContent; return t.includes('differisce') && t.includes('Spettri-NTC 1.0.3') && t.includes('esclus')})()", pg)
    pg.evaluate("esciStampa()")
    pg.fill("#allegatoRif", "Allegato 3"); pg.evaluate("entraStampa()")
    prova("pag. 1: il numero di allegato resta", "document.getElementById('stAllegato').textContent.trim()==='Allegato 3'", pg)
    pg.evaluate("esciStampa()")
    prova("video: stessa nota sul minimo verticale", "NOTA_MINIMO.includes('differisce') && NOTA_MINIMO.includes('Spettri-NTC 1.0.3')", pg)
    prova("il minimo resta applicato alla componente verticale (q = 1)",
          "Math.abs(seDesignVertical(4, lastResults.byLS.SLV, 1, 'SLV') - 0.2*lastResults.byLS.SLV.ag) < 1e-12", pg)
    prova("versione 1.12.1", "APP_VERSION==='1.12.1'", pg)
    prova("nessuna frase «in attesa del controllo» nella pagina", "!document.body.textContent.includes('attesa del controllo')", pg)
    print("Fonte del reticolo e perimetro della verifica")
    FONTE = "reticolo estratto da Spettri-NTC 1.0.3 (CSLP, 10.751 nodi, 6 decimali), in attesa del riscontro incrociato con dataset MIT / PDF Allegato B al D.M. 14/01/2008"
    pg.evaluate("entraStampa()")
    testo = pg.evaluate("document.body.textContent")
    pg.evaluate("esciStampa()")
    esito("stampa e app dichiarano la fonte esatta (nota dati e elenco fonti)", testo.count(FONTE) >= 2)
    esito("il MIT non è indicato come fonte del reticolo", "Open Data, dataset «Parametri" not in testo and "PROVVISORIO" not in testo)
    esito("dicitura: cosa verifica il confronto e cosa no", all(x in testo for x in
          ("escluso il tratto verticale governato da 0,2", "non verifica in modo indipendente la tabella dei nodi")))
    esito("nessun errore JavaScript", not errori)
    b.close()

httpd.shutdown()
print(f"\n{totale - len(falliti)}/{totale} controlli superati")
sys.exit(1 if falliti else 0)
