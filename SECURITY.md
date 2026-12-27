# Sicurezza

SismaSite è un'applicazione statica: funziona interamente nel browser, non ha server propri, non richiede registrazione e non raccoglie dati. Il calcolo avviene nel browser. Il caricamento della mappa (OpenStreetMap, Esri) e della carta MPS04 (WMS INGV) trasmette a quei server le coordinate dell'area visualizzata, centrata sul sito, e l'indirizzo IP. Librerie (Leaflet, Chart.js) e caratteri arrivano da server esterni, che ricevono l'indirizzo IP. Le coordinate del sito vanno a INGV (eventi) e ISPRA (faglie) solo premendo il pulsante. Le librerie sono controllate con SRI (non applicabile a Google Fonts) e una Content Security Policy limita i server ammessi; gli script interni alla pagina restano consentiti (`unsafe-inline`).

## Segnalare una vulnerabilità

Se trovi un problema di sicurezza (per esempio la possibilità di inserire codice nella pagina attraverso dati esterni), **non aprire una issue pubblica**. Usa la segnalazione privata di GitHub:

1. apri la scheda **Security** del repository;
2. scegli **Report a vulnerability** e descrivi il problema, con i passi per riprodurlo.

Riceverai una risposta appena possibile; la correzione sarà pubblicata in una nuova versione e indicata nel CHANGELOG.

## Versioni

Viene corretta solo l'ultima versione pubblicata (vedi [Releases](https://github.com/fabio-duronio/geohub-sismasite/releases)).
