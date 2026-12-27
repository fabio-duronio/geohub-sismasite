#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verifica_interfaccia.py — verifiche di interfaccia, stampa e CSV di SismaSite.

Controlla: blocco di CSV e stampa con input modificati dopo «Calcola», β_s allo SLD,
q effettivo, minimo 0,2·a_g, avvisi (§7.11.4, S_T), limite di V_N, grafici.

Uso:  python3 verifiche/verifica_interfaccia.py
LIBS_DIR (facoltativa): cartella con i pacchetti npm estratti di Leaflet e Chart.js, per
eseguire le prove senza accesso alle CDN.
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


def prova(nome, js, pg):
    global totale
    totale += 1
    try:
        ok = bool(pg.evaluate(js))
    except Exception as e:
        ok = False
        nome += " — " + str(e).splitlines()[0][:120]
    print(("  [OK]   " if ok else "  [FAIL] ") + nome)
    if not ok:
        falliti.append(nome)


def rotta(r):
    u = r.request.url
    if u.startswith("http://127.0.0.1"):
        return r.continue_()
    if LIBS:
        for chiave, f, tipo in (("leaflet.js", "leaflet-1.9.4/package/dist/leaflet.js", "application/javascript"),
                                ("leaflet.css", "leaflet-1.9.4/package/dist/leaflet.css", "text/css"),
                                ("chart.umd", "chart.js-4.4.4/package/dist/chart.umd.js", "application/javascript")):
            if chiave in u:
                return r.fulfill(path=os.path.join(LIBS, f), content_type=tipo,
                                 headers={"Access-Control-Allow-Origin": "*"})
        return r.abort()
    if "cdn" in u or "unpkg" in u:
        return r.continue_()
    return r.abort()


def calcola(pg, lat="42.0480", lon="13.9260", cat="C", topo="T2", vn="50", cu="1.0", q="1.5"):
    pg.fill("#lat", lat); pg.fill("#lon", lon)
    pg.select_option("#soilCat", cat); pg.select_option("#topoCat", topo)
    pg.fill("#vn", vn); pg.select_option("#cu", cu); pg.fill("#qFactor", q)
    pg.click("#btnCalc"); pg.wait_for_timeout(400)


# intercetta il contenuto del CSV senza scaricarlo
CSV = "(()=>{ const o=window.scaricaCsv; let out=null; window.scaricaCsv=(n,r)=>{out=r.map(x=>x.join(';')).join('\\n')}; %s(); window.scaricaCsv=o; return out; })()"
P, S = CSV % "esportaParametriCsv", CSV % "esportaSpettriCsv"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(bypass_csp=True, viewport={"width": 1500, "height": 1000})
    pg.route("**/*", rotta)
    errori = []
    pg.on("pageerror", lambda e: errori.append(str(e)))
    pg.goto(BASE, wait_until="load")
    pg.wait_for_function("typeof lastResults !== 'undefined' && lastResults", timeout=60000)

    calcola(pg)
    prova("β_s SLD = β_s SLV", "lastResults.byLS.SLD.betaS === lastResults.byLS.SLV.betaS", pg)
    prova("k_h SLD = β_s SLV · a_max SLD", "Math.abs(lastResults.byLS.SLD.kh - lastResults.byLS.SLV.betaS*lastResults.byLS.SLD.amax) < 1e-12", pg)
    prova("minimo 0,2·a_g allo SLC (q=1), verticale a 4 s", "(()=>{const r=lastResults.byLS.SLC; return Math.abs(seDesignVertical(4,r,1,'SLC')-0.2*r.ag)<1e-12})()", pg)
    prova("nessun minimo allo SLO", "(()=>{const r=lastResults.byLS.SLO; return seDesignVertical(4,r,1,'SLO') < 0.2*r.ag})()", pg)
    pg.click("#tab-spettri"); pg.click('#lsSeg button[data-ls="SLC"]'); pg.wait_for_timeout(300)
    prova("SLC: minimo dichiarato con §3.2.3.5 e Spettri-NTC", "(()=>{const t=document.getElementById('designNote').textContent+document.getElementById('designTableBody').textContent; return t.includes('§3.2.3.5') && !t.includes('§3.2.3.4') && t.includes('Spettri-NTC') && t.includes('può superare')})()", pg)
    pg.click("#tab-parametri"); pg.click('#lsSeg button[data-ls="SLV"]')
    prova("avviso §7.11.4 e β_s SLD a video", "(()=>{const t=document.getElementById('panel-parametri').textContent; return t.includes('0,38') && t.includes('0,47') && t.includes('NON il più cautelativo')})()", pg)
    prova("avviso S_T con H > 30 m", "(()=>{const t=document.getElementById('warnBox').textContent; return t.includes('30 m') && t.includes('decremento lineare') && t.includes('§7.11.3.5.1')})()", pg)
    prova("CSV parametri: avvisi inclusi", f"(()=>{{const t={P}; return ['§7.11.4','NON il più cautelativo','Spettri-NTC','§7.11.3.5.1'].every(x=>t.includes(x))}})()", pg)
    prova("CSV spettri: indicatore del minimo attivo", f"(()=>{{const t={S}; return t.split('\\n')[0].includes('minimo') && t.includes('Spettri-NTC')}})()", pg)
    pg.evaluate("entraStampa()")
    prova("stampa: avvisi in testata", "(()=>{const e=document.getElementById('stAvvisi'); return !!e && e.textContent.includes('§7.11.4') && e.textContent.includes('NON il più cautelativo')})()", pg)
    prova("stampa: β_s, a_max, k_h, k_v per SLD e SLV", "(()=>{const e=document.getElementById('stCoeff'); return !!e && ['SLD','SLV','β','0,28'].every(x=>e.textContent.includes(x))})()", pg)
    prova("stampa: tratti con minimo attivo", "(()=>{const e=document.getElementById('stMinimo'); return !!e && e.textContent.includes('SLC') && e.textContent.includes('T ≥')})()", pg)
    pg.evaluate("esciStampa()")

    calcola(pg, q="10")
    prova("q fuori intervallo: avviso a video", "document.getElementById('warnBox').textContent.includes('6,0')", pg)
    prova("q effettivo nel CSV", f"{P}.includes('Fattore q (SLV) usato;6,00')", pg)

    calcola(pg)
    pg.fill("#vn", "100")
    prova("input modificati: avviso e pulsanti disattivati", "(()=>{const s=document.getElementById('staleBox'); return !!s && !s.hidden && ['btnCsvParametri','btnCsvSpettri','btnPrint'].every(i=>document.getElementById(i).disabled)})()", pg)
    prova("input modificati: nessun CSV", f"{P} === null && {S} === null", pg)
    pg.evaluate("entraStampa()")
    prova("input modificati: stampa bloccata", "document.body.classList.contains('stampa-bloccata')", pg)
    pg.evaluate("esciStampa()")
    pg.fill("#vn", "50")
    prova("input ripristinati: sblocco", "!document.getElementById('btnPrint').disabled && !document.body.classList.contains('stampa-bloccata')", pg)

    calcola(pg, lat="37.1245", lon="14.9267", cat="B", topo="T1", vn="100", cu="2.0")
    prova("a_g SLV > 0,4 g: k_h non calcolato a SLV e SLD", "!isFinite(lastResults.byLS.SLV.kh) && !isFinite(lastResults.byLS.SLD.kh)", pg)
    calcola(pg, vn="201")
    prova("V_N > 200 anni rifiutata", "lastResults === null && document.getElementById('warnBox').textContent.includes('non di norma')", pg)

    calcola(pg)
    prova("assi senza trattino basso", "[spectrumChart,famChart,sl4ChartH,sl4ChartV,designChart].every(c=>c && !c.options.scales.y.title.text.includes('_'))", pg)
    prova("curve dei 4 stati limite distinguibili senza colore", "!!sl4ChartH && new Set(sl4ChartH.data.datasets.map(d=>String(d.borderDash)+'|'+d.pointStyle)).size === 4", pg)
    prova("«Aggiorna» escluso dalla stampa", "/class=\"no-print\">\\s*Riprovare/.test(String(s3Aggiorna)) && /class=\"no-print\">\\s*Riprovare/.test(String(s5Aggiorna))", pg)
    prova("data della versione 1.12.1", "APP_VERSION==='1.12.1' && APP_VERSION_DATE==='2026-12-27'", pg)
    calcola(pg)
    pg.fill("#qFactor", "2.0")
    prova("q modificato: avviso sopra il grafico di progetto", "(()=>{const a=document.getElementById('staleDesign'); return !!a && !a.hidden && a.textContent.includes('Anteprima non consolidata') && !!(a.compareDocumentPosition(document.getElementById('designChart')) & Node.DOCUMENT_POSITION_FOLLOWING);})()", pg)
    pg.fill("#qFactor", "1.5")
    prova("q ripristinato: avviso nascosto", "document.getElementById('staleDesign')?.hidden === true", pg)
    pg.evaluate("entraStampa()"); pg.wait_for_timeout(600)
    prova("stampa: SLO e SLC esclusi e motivati", "(()=>{const t=document.getElementById('stCoeff').textContent; return t.includes('§C7.11.3.5') && t.includes('lo SLC è uno SLU');})()", pg)
    prova("titolo «Coefficienti sismici per i pendii»", "[...document.querySelectorAll('h3')].some(h=>h.textContent.trim()==='Coefficienti sismici per i pendii')", pg)
    prova("tabella dei 9 periodi di ritorno non spezzabile in stampa", "[...document.styleSheets].flatMap(x=>{try{return [...x.cssRules]}catch(e){return []}}).some(r=>r.cssText.includes('.blocco-unito') && r.cssText.includes('break-inside: avoid'))", pg)
    prova("legenda MPS04 non caricata: nota testuale, nessuna immagine", "(()=>{const i=document.getElementById('stLegendaImg'), n=document.getElementById('stLegendaNota'); return !!n && getComputedStyle(i).display==='none' && !n.hidden && n.textContent.includes('non disponibile');})()", pg)
    pg.evaluate("esciStampa()")
    totale += 1
    if errori:
        falliti.append("errori JavaScript: " + "; ".join(errori[:3]))
    print(("  [OK]   " if not errori else "  [FAIL] ") + "nessun errore JavaScript")
    b.close()
httpd.shutdown()
print(f"\n{totale - len(falliti)} superate, {len(falliti)} fallite su {totale}")
sys.exit(1 if falliti else 0)
