# Validazione

Come sono controllati i dati e i calcoli di SismaSite.

[← Torna al README](../README.md)

La validazione si articola su tre livelli, distinti:

- **Dati**: reticolo estratto da Spettri-NTC 1.0.3 (CSLP, 10.751 nodi, 6 decimali), in attesa del riscontro incrociato con dataset MIT / PDF Allegato B al D.M. 14/01/2008. `dati/grid-data.json` è generato da `strumenti/estrai_reticolo_spettri_ntc.py` e `strumenti/convert_grid.py`, con controllo di cardinalità (10.751 nodi), ID, coordinate, unità di `a_g` (g/10 → g) e valori estremi (`a_g` 0,009–0,625 g; `F_0` 2,20–3,25; `T*_C` 0,095–0,601 s).
- **Testo ufficiale** (`verifiche/verifica_allegato_b.py`): **eseguito sul reticolo precedente (file MIT, 3 decimali), non ripetuto su quello attuale**; confronto con le Tabelle 1 e 2 dell'Allegato B lette dal PDF del D.M. 14/01/2008 (G.U. 4/2/2008, S.O. n. 30). Esito: 10.751 nodi su 10.751 con ID identici, scarti entro l'arrotondamento della stampa (≤ 0,005 su `a_g` in g/10, `F_0`, `T*_C`; ≤ 0,0005° sulle coordinate); Tabella 2 delle isole identica nei 5 gruppi.
- **Verifica indipendente** (`verifiche/verifica_indipendente.py`): ricalcola in Python puro, senza riusare codice dell'app, l'intera catena (datum, maglia, interpolazione, `S_S`, `C_C`, `S_T`, `T_B`, `T_C`, `T_D`, `a_max`, `β_s`, `k_h`, con `β_s` SLD pari al valore SLV) su 20 città e 40 siti casuali con categorie di sottosuolo, topografia e `V_R` diversi, e la confronta con l'app nel browser (tolleranza 0,01 %). Controlla inoltre lo spettro SLO, lo spettro elastico verticale [3.2.8] su più periodi, il `T*_C` minimo del reticolo, l'avviso per i punti in mare e l'assenza di overflow su mobile.
- **Magnitudo di riferimento ZS9** (`verifiche/verifica_zs9.mjs`, `verifiche/verifica_zs9.py`): 57 test del modulo `moduli/zs9.js` (casi A–G, Tab. A1.1, fasce di incertezza dei confini della Fig. 19 di App. 2 e relativo avviso, 13 località di controllo, sito su vertice e lato di zona, bordo comune, latitudine e longitudine invertite, punti fuori dall'Italia, dati non validi, distanze di Vincenty) e una verifica indipendente in Python (shapely, GeographicLib tramite `pyproj`) sulle stesse località e su 150 punti casuali, con confronto delle distanze entro 5 m e dell'avviso sui bordi e, se si passa `ZS9.ZIP`, dei vertici con lo shapefile originale. Impronta SHA-256 di `dati/zs9-data.json` controllata da entrambi.

  | Località | Esito | M_w |
  |---|---|---|
  | L'Aquila, Sulmona, Avezzano, Norcia | zona 923 | 7,06 |
  | Teramo, Chieti | zona 918 | 6,37 |
  | Mirandola, Vigarano Mainarda | zona 912 | 6,14 |
  | Pescara (918 a 2,07 km), Francavilla al Mare (5,60), Ortona (11,43), Lanciano (4,94), Vasto (28,06) | fuori zona | 7,06 (zone 923, 927) |
- **Interfaccia** (`verifiche/verifica_interfaccia.py`): 31 controlli nel browser su `β_s` allo SLD, minimo `0,2·a_g`, avvisi (§7.11.4, `S_T`, `q`), blocco di CSV e stampa dopo modifiche ai dati, limite di `V_N`, grafici distinguibili senza colore.
- **Rete e testi** (`verifiche/verifica_rete.py`): 34 controlli su richieste a INGV e ISPRA solo su clic, nota privacy, SRI, CSP, `k_h`/`k_v` di SLO e SLC, fonte del reticolo e testi di stampa.
- **Non regressione** (`verifiche/verifica_numeri.py`): confronta l'app con la tabella di riferimento qui sotto (comprese le isole, Tabella 2).

Valori di riferimento per il collaudo (**SLV**, categoria **B**, topografia **T1**, `V_N` = 50 anni, `C_U` = 1,0; `T_R` = 475 anni):

| Località | a_g (g) | F_0 | T*_C (s) | S_S | a_max (g) | k_h |
|---|---|---|---|---|---|---|
| L'Aquila | 0,261 | 2,36 | 0,347 | 1,154 | 0,301 | 0,0842 |
| Milano | 0,050 | 2,66 | 0,280 | 1,200 | 0,060 | 0,0120 |
| Roma | 0,120 | 2,62 | 0,297 | 1,200 | 0,144 | 0,0346 |
| Napoli | 0,168 | 2,37 | 0,338 | 1,200 | 0,201 | 0,0483 |
| Catania | 0,206 | 2,46 | 0,357 | 1,197 | 0,247 | 0,0691 |
| Cosenza | 0,271 | 2,43 | 0,372 | 1,137 | 0,308 | 0,0861 |
| Cagliari (Tab. 2, isole) | 0,050 | 2,88 | 0,340 | 1,200 | 0,060 | 0,0120 |

Spettro di progetto di riferimento (**L'Aquila, SLV, cat. B, T1, q = 1,5**): `S_d(0)` = 0,3007 g · plateau `S_d` = 0,4738 g · `S_d(1,0 s)` = 0,2233 g · `S_dv` plateau = 0,2831 g · `S_dv(0)` = 0,1797 g · minimo `0,2·a_g` = 0,0521 g. Con SLO e SLC il fattore `q` è forzato a 1,0 per entrambe le componenti.

## Perimetro della verifica

Formule di interpolazione e spettri di risposta confrontati con Spettri-NTC 1.0.3 (Sulmona e Milano, SLV, suolo A, T1, q = 1; escluso il tratto verticale governato da 0,2·a_g) e con ricalcolo indipendente. Il confronto non verifica in modo indipendente la tabella dei nodi, finché non sarà confrontata con il file MIT o con il PDF dell'Allegato B.

**Escluso dal confronto esterno**: tabella dei nodi; isole (Tabella 2 dell'Allegato B); `k_h`, `k_v`, `a_max`, `β_s` (solo ricalcolo interno); SLO, SLD, SLC, altre categorie di sottosuolo e topografiche, `q` diverso da 1; ordinate verticali dove governa il minimo `0,2·a_g`; moduli informativi (M_w ZS9, eventi INGV, storia sismica, faglie ITHACA, classificazione, carta MPS04); screening di liquefazione.

## Scelte interpretative

- **`β_s` allo SLD = `β_s` allo SLV**: è il valore minimo ammesso dalla Circolare 7/2019, §C7.11.3.5 (intervallo `[β_s(SLV); 1,0]`), quindi **non il più cautelativo**; il professionista può adottare valori fino a 1,0.
- **Minimo `S_d ≥ 0,2·a_g` anche con `q = 1`, su entrambe le componenti** (NTC 2018, §3.2.3.5, lettura letterale e cautelativa: la frase di chiusura non distingue la componente). Nella Circolare 7/2019 non è presente un §C3.2.3.5; nei paragrafi vicini non si è trovata un'indicazione contraria. Può superare l'ordinata elastica. **Sulla componente verticale l'app differisce volutamente da Spettri-NTC 1.0.3**, che non vi applica il minimo: il tratto in cui il minimo governa la verticale è **escluso dalla verifica per confronto con il foglio**. A `T` = 4 s, SLV, suolo A, `q` = 1: Sulmona 0,0512 g (foglio 0,0039), Milano 0,0100 g (foglio 0,0004).

## Confronto con Spettri-NTC 1.0.3 del 27/12/2026

Casi Sulmona e Milano, SLV, suolo A, T1, ξ 5 %, `q` = 1, `V_R` 50 anni; interpolazione «media ponderata».

- Parametri `a_g`, `F_0`, `T*_C`: entro ±0,0005 (scarto massimo 0,00027 g su `a_g` a Milano).
- Ordinate orizzontali: il plateau di Milano è fuori dalla tolleranza di ±0,0006 g (0,1329 contro 0,1321 g).
- **Causa**: il `dati/grid-data.json` della v1.12.0 aveva `a_g`, `F_0`, `T*_C` arrotondati a 3 decimali (coordinate a 4).

### Ripetizione con il reticolo a 6 decimali (27/12/2026)

- **Fonte**: reticolo estratto da Spettri-NTC 1.0.3 (CSLP, 10.751 nodi, 6 decimali), in attesa del riscontro incrociato con dataset MIT / PDF Allegato B al D.M. 14/01/2008 (il portale MIT era in manutenzione). Stessi 10.751 ID di prima; scarto dal reticolo precedente entro 0,0005.
- Sulmona e Milano coincidono con il foglio («media ponderata») alla quinta cifra decimale per parametri, periodi e ordinate, salvo la verticale di progetto dove governa il minimo (differenza voluta).
- **Cosa dimostra**: interpolazioni, pesi e formule dello spettro danno gli stessi risultati del foglio a parità di dati.
- **Cosa non dimostra**: la correttezza della tabella dei nodi, che viene dal foglio stesso.

## Verifiche future (non bloccanti)

- Confronto di tutti i 10.751 nodi con il file ufficiale MIT `spettri2008` o con il PDF dell'Allegato B.
- Prova rapida su Firefox ed Edge.

## Prova completa del 25/12/2026 (v1.11.1)

- 11 scenari dall'interfaccia, nessun errore JavaScript.
- Ricalcolo indipendente: scarto massimo sui parametri 0,0000139 %, sugli spettri ≤ 0,0003 g; 953 valori dei CSV confrontati, nessuna differenza.
- Confronto con Spettri-NTC: 40 valori su 40 per `a_g`, `F_0`, `T*_C` (Cagliari non compreso); il dato non riguarda le ordinate spettrali di Milano.
- **Scarto residuo, Milano, punti B06–B10 degli spettri**: scarti massimi per riga 0,00076 · 0,00083 · 0,00108 · 0,00134 · 0,00117 g, oltre la tolleranza di 0,0006 g. L'app dà `a_g` = 0,05005 g, Spettri-NTC 0,04977 g; il ricalcolo indipendente conferma il valore dell'app. **Da verificare** contro l'Allegato B e Spettri-NTC nativo.

## Limiti non ancora verificati

- Comportamento senza rete. SRI e Content Security Policy controllate da `verifiche/verifica_rete.py` con servizi simulati, non sul sito pubblicato.
- Firefox ed Edge (prove automatiche solo su Chromium).
- Confronto con l'Allegato B del D.M. 14/01/2008 (`verifica_allegato_b.py`): non ripetuto in questa prova.
- Versione pubblicata online dopo il rilascio.

`T_R` attesi: SLO 30 · SLD 50 · SLV 475 · SLC 975 anni (con `V_R` = 50 anni).

## Eseguire le verifiche

Richiedono Python 3 e Playwright (facoltativo per l'uso dell'app):

```bash
pip install playwright && python3 -m playwright install chromium
python3 verifiche/verifica_dati.py            # file dati (classificazione, storia sismica)
python3 verifiche/verifica_numeri.py          # non regressione
python3 verifiche/verifica_indipendente.py    # calcolo indipendente
python3 verifiche/verifica_interfaccia.py     # interfaccia, avvisi, CSV, stampa
python3 verifiche/verifica_allegato_b.py Decreto_14-01-2008.pdf   # confronto con il PDF ufficiale
node verifiche/verifica_zs9.mjs               # modulo ZS9 (Node.js)
pip install pyproj shapely numpy pyshp
python3 verifiche/verifica_zs9.py [ZS9.ZIP]   # verifica indipendente del modulo ZS9
```

`verifiche/verifica_numeri.py` controlla i parametri di pericolosità per 7 località (compresa un'isola), il criterio di selezione dei nodi (vertici della maglia), lo spettro di progetto `S_d`, il comportamento di SLO, SLD (limite `q ≤ 1,5`) e SLC (`q = 1`), il `q` verticale con `q = 1,0`, il `T_R` limitato mostrato in tabella e l'assenza del minimo di `V_R`, ed esce con codice diverso da zero se qualcosa non torna: è utilizzabile come test di non regressione in CI.
