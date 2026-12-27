#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Estrae il reticolo (10.751 nodi) dal foglio D1a di Spettri-NTC 1.0.3 (CS.LL.PP.,
file Spettri-NTCver.1.0.3.xls, SHA-256
71e424ad45454d873bf4b2be6b1d21f0da2ffbc0204eda087d59ea639e4ce894; non è nel
repository) e lo scrive in CSV nel formato letto da convert_grid.py.
Righe 3-10753, colonne A-AD: ID, LON, LAT e 9 terne a_g (g/10), F0, T*C.

Uso:
    python3 strumenti/estrai_reticolo_spettri_ntc.py Spettri-NTCver.1.0.3.xls reticolo.csv
Il file .xls ha il formato protetto di Excel: viene prima convertito in .xlsx con
LibreOffice (comando soffice), poi letto con openpyxl.
"""
import csv
import os
import subprocess
import sys
import tempfile

import openpyxl

TR = (30, 50, 72, 101, 140, 201, 475, 975, 2475)


def main(sorgente, destinazione):
    with tempfile.TemporaryDirectory() as cartella:
        subprocess.run(['soffice', '--headless', '--convert-to', 'xlsx', '--outdir', cartella,
                        os.path.abspath(sorgente)], check=True, stdout=subprocess.DEVNULL)
        nome = os.path.splitext(os.path.basename(sorgente))[0] + '.xlsx'
        libro = openpyxl.load_workbook(os.path.join(cartella, nome), read_only=True, data_only=True)
        righe = [list(r) for r in libro['D1a'].iter_rows(min_row=3, max_row=10753, max_col=30, values_only=True)]
    with open(destinazione, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['ID', 'LON', 'LAT'] + [f'T{t}{x}' for t in TR for x in ('ag', 'Fo', 'Tc')])
        for r in righe:
            w.writerow([int(r[0])] + [repr(round(v, 6)) for v in r[1:]])
    print(f'{len(righe)} nodi -> {destinazione}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
