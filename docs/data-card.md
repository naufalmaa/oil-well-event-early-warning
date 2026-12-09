# Data card: 3M DDataset 2.0.0 (Petrobras)

Format inspired by *Datasheets for Datasets* (Gebru et al.): https://arxiv.org/abs/1803.09010

| Field | Value |
|---|---|
| Source | https://github.com/petrobras/3W |
| Licence | CC BY 4.0 (data), Apache 2.0 (toolkit) |
| Owner / attribution text | Petrobras, 3W Dataset 2.0.0 (Vargas et al.) |
| Version / download date | 2.0.0 (dataset.ini), downloaded 23 Nov 2026 |
| SHA-256 of raw files | see `configs/default.yaml` |
| Rows × columns | |
| Time span | |
| Sampling frequency | 1 Hz |
| Units (assets, wells, machines) | 	27 sensors: pressures [Pa], temperatures [°C], flows [m³/s], choke openings [%], valve states [0/0.5/1] |
| Labels: what, by whom, how | class: 0 normal, 1–9 event steady state, 101–109 transient (offset 100; events 3 and 4 have none). state: well operating status (0 open, 1 shut-in, …) |

## Known quality issues (from EDA)

| # | Issue | Columns & Size | Handling |
|---|---|---|---|
| 1 | **Event sangat tidak seimbang.** Event 4 mendominasi. | Event 0: 594 · 4: 343 · 9: 57 · 7: 36 · 3: 32 · 2: 22 · 8: 14 · 5: 11 · 6: 6 · 1: 4 | Recall gabungan (pooled) akan didominasi event 4. Laporkan juga **macro recall** (rata-rata per event). |
| 2 | **Banyak sensor "ada" tapi mati (konstan).** | P-PDG: ada 73 %, hidup 16 % · QGL: ada 40 %, hidup 13 % · T-PDG: 50 % vs 21 % · semua ESTADO-*: hidup < 1 % | Definisikan **alive = missing < 20 % dan frozen < 99 %**. Ganti P-PDG di baseline. |
| 3 | **Ketersediaan sensor berbeda per event.** | P-PDG hidup 97 % di event 3, tapi 8 % di event 0 · QGL hidup 100 % di event 8, 1 % di event 0 · T-JUS-CKP hidup 0 % di event 8 | **Risiko shortcut**: model bisa belajar "sensor X ada → event Y", bukan fisika. Hati-hati dengan fitur missing-indicator. |
| 4 | **Data normal hanya dari 9 well.** | Event 0 dari WELL-00001 s/d 00008 dan 00019; di test hanya 4 well | False alarm per well-day diukur dari 4 well saja. CI-nya akan lebar. |
| 5 | **Event 9: 75 % instance tidak punya label event sama sekali** (hanya 0/NaN). | 43 dari 57 | `per_event_table` melewati instance ini tanpa memberi tahu. Harus dihitung dan dilaporkan. |
| 6 | **Banyak instance tidak pernah sampai steady state.** | Tanpa steady: event 9 = 95 %, 7 = 86 %, 2 = 50 %, 5 = 36 %, 8 = 14 % | Lead time = steady − alert jadi **tidak terdefinisi** untuk instance ini. Sekarang mereka dihitung "gagal" di recall@lead. Definisi perlu diperbaiki (lihat bagian 4). |
| 7 | **Sekitar 17–34 % label `class` NaN, termasuk di data normal.** | Median `unknown_label_share`: event 0 ≈ 0,2; event 4 ≈ 0,3; event 6 ≈ 0,4 | Cari tahu posisinya (awal, akhir, atau tersebar). Minute tanpa label tidak dinilai. |
| 8 | **Event 3 dan 4 punya panjang yang hampir tetap.** | Steady event 3 ≈ 297–300 menit; event 4 ≈ 116–120 menit | Window ini hasil kurasi manusia, bukan kejadian alami. Jangan menyimpulkan "event 4 berlangsung 2 jam". |
| 9 | **Satu well mendominasi.** | WELL-00002 = 326 instance (29 %), 112 di antaranya event 4 | Bootstrap per well itu wajib. Pertimbangkan juga metrik per well. |
| 10 | **Test sangat tipis untuk beberapa event.** | Instance test: event 1 = 1, 3 = 1, 7 = 1, 8 = 2, 2 = 3, 6 = 3. Event 4 = 172 dari 370 instance test | Recall event 1/3/7 di test hanya bisa 0 % atau 100 %. Tandai "low confidence (n < 5)". |
| 11 | **Sensor hidup paling stabil**: T-TPT (90 %), P-TPT (82 %), P-ANULAR (82 %), P-MON-CKP (64 %), P-JUS-CKGL (59 %), T-JUS-CKP (50 %). | | Kandidat variabel baseline dan fitur. |
| 12 | **Empat sensor kosong di semua instance real**: P-MON-SDV-P, P-JUS-BS, QBS, PT-P. Dua hampir kosong: P-MON-CKGL, P-JUS-CKP, T-MON-CKP (≤ 1,3 %). | | Buang dari fitur. Catat di data card. |

> Catatan cara membaca `frozen_*`: kalau sensor 100 % NaN, `diff() == 0` bernilai False, jadi frozen = 0. Karena itu **frozen harus selalu dibaca bersama missing**. Itulah alasan definisi *alive* di atas.

## What this data cannot support

Ada keterbatasan variable dimana berdasarkan data:
1. Empat sensor kosong di semua instance real: P-MON-SDV-P, P-JUS-BS, QBS, PT-P.
2. Dua hampir kosong: P-MON-CKGL, P-JUS-CKP, T-MON-CKP (di bawah 1,3%).
-
