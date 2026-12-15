# Tahap 2 — Klasifikasi Literatur, Research Gap, dan Positioning

> RENCANA langkah 2.5. Disusun 15 Desember 2026 sebagai bahan naskah §4.2 D (*Existing Approaches and Research Gap*), §4.2 E (*Research Motivation*), §4.3 A (*Classification of Existing Approaches*), dan §4.3 C (*Comparative Analysis and Research Positioning*).
> Sumber: hanya `catatan-riset.md` (35 referensi; 7 paper dibaca mendalam ✅; 24 lainnya hanya metadata/abstrak ◐). Untuk sumber ◐, hanya isi abstrak yang dipakai. Angka fenomena berasal dari `hasil/observasi-awal/TEMUAN-AWAL.md` dan bersifat **eksploratif** (lihat `TAHAP1-observasi-awal.md`).
> **Batas klaim.** Penelusuran literatur **bukan** telaah sistematis: hanya Crossref, Semantic Scholar, halaman USENIX, arXiv, dan ±6 kueri web. Scopus, IEEE Xplore, ACM DL, dan daftar karya yang mengutip FIRM belum diperiksa. Karena itu, semua pernyataan "belum ditemukan" berarti **belum ditemukan pada literatur yang dikaji**.
> Sitasi memakai APA 7. Bila jurnal tujuan memakai IEEE (kemungkinan JUTI atau JNTETI, lihat `CALON-JURNAL.md`), sitasi dikonversi saat penulisan naskah.

---

## 1. Lingkup literatur (bahan §4.3 A, P1)

Kajian dibatasi pada penelitian yang **memilih service mana yang perlu diberi resource atau dicurigai sebagai penyebab** ketika *latency* ujung-ke-ujung aplikasi microservices melanggar SLO. Aspek yang dibandingkan ada lima:

1. sinyal yang dipakai (*trace*, metrik, atau *counter* kernel);
2. ada tidaknya gangguan terinjeksi dan jenisnya;
3. ada tidaknya rincian hasil per posisi service pada graf panggilan;
4. ada tidaknya aksi *autoscaling* beserta biayanya;
5. cara melaporkan ketidakpastian (jumlah repetisi, IK).

Penelitian *autoscaling* murni berbasis beban, misalnya prediksi RPS, berada di luar lingkup kecuali dipakai sebagai konteks.

## 2. Klasifikasi pendekatan (bahan §4.3 A, P2)

Pengelompokan ini dipakai untuk membandingkan tujuan dan asumsi tiap kelompok, **bukan** untuk menilai satu kelompok lebih baik daripada kelompok lain. Satu paper dapat masuk ke lebih dari satu kelompok.

| Kelompok | Ciri | Sumber (✅ dibaca mendalam; ◐ abstrak/metadata) |
|---|---|---|
| **K1. *Autoscaling*/manajemen resource SLO-aware berbasis *trace* atau ML** | Menentukan alokasi resource per service agar SLO ujung-ke-ujung terpenuhi. Sebagian melokalisasi service kritis lebih dulu | FIRM ✅ (Qiu dkk., 2020); Sinan ✅ (Y. Zhang dkk., 2021); PBScaler ✅ (Xie dkk., 2024; berbasis metrik); GRAF ◐ (Park dkk., 2021); Erms ◐ (Luo dkk., 2022); Derm ◐ (Chen dkk., 2024); Ursa ◐ (Y. Zhang dkk., 2024); Erlang ◐ (Sachidananda & Sivaraman, 2024); Autopilot ◐ (Rzadca dkk., 2020) |
| **K2. Lokalisasi akar masalah (RCA) berbasis *trace* atau metrik** | Menunjuk service penyebab anomali, biasanya secara luring, tanpa aksi resource | Sage ✅ (Gan dkk., 2021); CRISP ✅ (Z. Zhang dkk., 2022; analisis *critical path*); TraceRCA ◐ (Li dkk., 2021); MicroRank ◐ (Yu dkk., 2021); MicroRCA ◐ (Wu dkk., 2020); Eadro ◐ (Lee dkk., 2023); Nezha ◐ (Yu dkk., 2023); Seer ◐ (Gan dkk., 2019b); survei ◐ (Soldani & Brogi, 2022; Fu dkk., 2025) |
| **K3. Sinyal resource tingkat kernel/cgroup** | Memakai *throttling* CFS atau metrik kernel sebagai penanda kekurangan CPU, tanpa *tracing* | Autothrottle ✅ (Wang dkk., 2024); PEMA ◐ (Hossen dkk., 2022); SHOWAR ◐ (Baarzi & Kesidis, 2021); Shetty dkk. ✅ sebagian (2025); dokumentasi CFS (Linux Kernel Documentation, t.t.) |
| **K4. Studi empiris, evaluasi, dan *benchmark*** | Mengukur atau mengevaluasi ulang perilaku sistem atau metode tanpa mengusulkan metode baru | Fang dkk. ✅ (2026); Pham dkk. ◐ (2024); DeathStarBench ◐ (Gan dkk., 2019a); *trace* Alibaba ◐ (Luo dkk., 2021); topologi Meta ◐ (Huye dkk., 2023); tantangan *autoscaling* produksi ◐ (Straesser dkk., 2022); HPA di Kubernetes ✅ (Nguyen dkk., 2020) |
| *Landasan konsep* | Konsep yang dipakai, bukan pendekatan pesaing | *Tail latency* (Dean & Barroso, 2013); *critical path* (Yang & Miller, 1988); *tracing* terdistribusi (Sigelman dkk., 2010) |

**Draf paragraf §4.3 A.** Penelitian terdahulu yang relevan dikelompokkan menjadi empat. Kelompok pertama adalah manajemen resource yang sadar SLO. Sebagian memakai *trace* dan *critical path* untuk melokalisasi service kritis sebelum mengubah alokasi (Qiu dkk., 2020), dan sebagian lain memakai model ML atas metrik tanpa *trace* (Y. Zhang dkk., 2021; Xie dkk., 2024). Kelompok kedua adalah lokalisasi akar masalah, yang menunjuk service penyebab secara luring tanpa mengambil aksi resource (Gan dkk., 2021; Z. Zhang dkk., 2022). Kelompok ketiga memakai *counter* kernel, khususnya *throttling* CFS, sebagai penanda kekurangan CPU tanpa *tracing* (Wang dkk., 2024). Kelompok keempat adalah studi empiris dan *benchmark* yang mengevaluasi ulang metode yang ada (Fang dkk., 2026). Penelitian ini berada di persimpangan kelompok pertama, ketiga, dan keempat: sinyal dari kelompok pertama dan ketiga diperlakukan sebagai objek ukur dengan cara kelompok keempat.

---

## 3. Tabel perbandingan (bahan §4.3 C, P1)

Isi tabel diringkas dari `catatan-riset.md` §C–D. Semua angka "Findings" berasal dari paper dan disertai rujukan halaman atau bagian di catatan riset.

| Paper | *Problem* | *Method* | *Observable attributes* | *Experiment* | *Metrics* | *Findings* | *Limitations* (terbukti dari isi paper) |
|---|---|---|---|---|---|---|---|
| **FIRM** (Qiu dkk., 2020) ✅ | Lonjakan *latency* akibat kontensi resource; *autoscaler* berbasis CPU tidak melihatnya | *Critical path* dari *trace* Jaeger → SVM atas RI (PCC) dan CI (p99/p50) → RL DDPG multi-resource | *Span latency*, T_CP, RI, CI, utilisasi resource | DeathStarBench Social Network/Media/Hotel + Train-Ticket; 15 node; injeksi CPU, *delay* dan *bandwidth* jaringan, LLC, *memory bandwidth*, I/O; waktu injeksi acak | AUC, akurasi lokalisasi, jumlah pelanggaran SLO, p99, limit CPU | AUC rata-rata 0,978; akurasi multi-anomali ±93%; pelanggaran SLO hingga 16× lebih sedikit; limit CPU −29–62% (hlm. 815–817) | Akurasi tidak dirinci per posisi graf maupun per jenis gangguan; tidak ada jumlah repetisi atau IK; kasus CI kecil karena p50 ikut naik tidak dibahas |
| **Autothrottle** (Wang dkk., 2024) ✅ | *Over-provisioning* demi SLO; pandangan dependensi global sulit dipelihara | *Captain* per service mengejar target *throttle ratio*; *Tower* (*contextual bandit*) menetapkan target; vertikal, sengaja tanpa *tracing* | `nr_throttled`/periode CFS, pemakaian CPU, RPS, p99, *core* teralokasi | Train-Ticket, Hotel, Social Network; 160 dan 512 *core*; beban diurnal/konstan/*noisy*/*bursty*; **tanpa injeksi gangguan** | *Core* teralokasi, pelanggaran SLO per jam | Hemat CPU hingga 25,93% (Social Network) dan 26,21% (Train-Ticket); korelasi *latency*–*throttle* lebih tinggi daripada *latency*–utilisasi pada 40 setelan kuota (§5.3) | Hanya CPU dan vertikal; perilaku sinyal saat *bottleneck* non-CPU tidak dievaluasi; repetisi tidak dinyatakan |
| **Sinan** (Y. Zhang dkk., 2021) ✅ | Pelanggaran QoS berantai antar-*tier*; alokasi sulit | CNN (prediksi *latency*) + *Boosted Trees* (peluang pelanggaran); limit CPU per *tier*; tanpa *trace* per permintaan | CPU, memori, paket jaringan, riwayat *latency* | Hotel Reservation dan Social Network; cluster lokal + GCE; beban Locust; **tanpa injeksi gangguan** | Peluang memenuhi QoS, alokasi CPU, RMSE, akurasi BT | Hemat CPU rata-rata 25,9% (Hotel) dan 59,0% (Social Network); *tier* terpenting menurut LIME adalah Redis social-graph, bukan *tier* paling sibuk CPU (§5.6) | Hanya CPU; tanpa gangguan terinjeksi; tanpa repetisi/IK; perlu *fine-tuning* saat pindah platform |
| **Sage** (Gan dkk., 2021) ✅ | Menemukan akar pelanggaran QoS berantai | *Causal Bayesian Network* + *Graphical VAE* kontrafaktual; *unsupervised* | CPU, *memory bandwidth*, *context switch*, RTT, *packet loss*, *latency* RPC klien/server | Topologi sintetis Chain dan Fanout + Social Network/Media/Hotel; GCE 84 node; injeksi CPU, memori, disk, jaringan, *bug* | Akurasi, FP, FN | Akurasi > 93%; FP 3–5%; FN 3–4% (§6.1) | *Fan-out* hanya diuji pada topologi sintetis; akurasi tidak per posisi panggilan; tanpa repetisi/IK |
| **CRISP** (Z. Zhang dkk., 2022) ✅ | *Trace* melimpah tetapi minim wawasan tentang kontributor *latency* | Analisis *critical path* (anak yang selesai terakhir, LFC); *exclusive time*; CCCT | *Span start/end*, *exclusive*/*inclusive time*, P50/P95/P99 | Produksi Uber (±4.000 service, ±40.000 *endpoint*); anomali dibuat secara sintetis | Atribusi % *latency*, *recall*/presisi anomali, waktu proses | Satu API menyumbang ±68% P50 ujung-ke-ujung; *recall* deteksi anomali 0,5 → 0,982 (Tabel 2) | Tidak ada akurasi lokalisasi terhadap *ground truth*; tanpa *autoscaling*; anak paralel di luar LFC diabaikan; satu run |
| **PBScaler** (Xie dkk., 2024) ✅ | *Scaling* service yang abnormal tetapi bukan *bottleneck* tidak menurunkan pelanggaran SLO | TopoRank (PageRank + korelasi metrik) → optimasi replika dengan GA + Random Forest | P90 per *edge*, CPU, memori, beban (tanpa *trace*) | Online Boutique, Train Ticket; 44 *core*; Chaos Mesh (CPU, memori, jaringan) **hanya untuk evaluasi lokalisasi**; *autoscaling* dievaluasi pada perubahan beban | Laju pelanggaran SLO, biaya resource, AC@k | Laju pelanggaran ±4,96 poin lebih rendah daripada baseline pada Train Ticket; KHPA lebih baik pada beban Wiki | Tanpa repetisi/variansi; biaya aksi saat *bottleneck* non-CPU tidak diukur; posisi graf tidak dianalisis |
| **Fang dkk.** (2026) ✅ | Apakah kemajuan RCA mencerminkan algoritma yang lebih baik atau *benchmark* yang terlalu mudah? | Analisis empat *benchmark*; SimpleRCA (aturan ambang per modalitas); *benchmark* baru yang sadar propagasi | Metrik, *trace*, log | TrainTicket 50 service; 9.152 injeksi → 1.430 kasus tervalidasi; 25 jenis gangguan; 11 model | Top@k, MRR, waktu | 86% kasus lama bertipe gejala lokal atau lemah; SimpleRCA menyamai atau melampaui model mutakhir pada sebagian besar *dataset*; Top@1 rata-rata 0,21 (maks. 0,37) pada *benchmark* baru | Tanpa analisis posisi graf (hanya kedalaman dan cakupan sebagai proksi); tanpa *autoscaling*; satu sistem; repetisi tidak dilaporkan |
| *Penelitian ini* | Kapan sinyal lokalisasi menunjuk service yang benar sebagai pemicu *autoscaling* CPU | Observasi pasif + evaluasi kontrafaktual semua aturan dari log yang sama; eksperimen satu faktor (intensitas, laju *sampling*) | RI, CI beserta komponennya, p99 *self-time*, porsi_cp, *throttle ratio*, p99 CP, core·s, jeda temporal | DeathStarBench Social Network di kind (emulasi satu host); gangguan CPU vs *delay* jaringan pada service dengan porsi_cp berbeda; repetisi independen | Akurasi pemilihan per sel + IK 95% bootstrap tingkat run, titik potong *boundary*, jeda | (diisi setelah eksperimen konfirmatori) | Satu aplikasi, satu *endpoint*, emulasi satu host, aksi CPU saja |

---

## 4. Sintesis: kesamaan, perbedaan, dan pola keterbatasan (bahan §4.3 C, P2)

**Kesamaan.** Semua paper K1 dan K2 yang dikaji berangkat dari pengamatan yang sama: pada microservices, service yang tampak bermasalah belum tentu penyebab. Contohnya *tier* Redis pada Sinan (Y. Zhang dkk., 2021), Frontend pada PBScaler (Xie dkk., 2024), dan propagasi gejala pada Fang dkk. (2026). Perbedaannya ada pada sinyal untuk memisahkan penyebab dari korban. FIRM memakai korelasi dan rasio ekor dari *critical path* (Qiu dkk., 2020). Autothrottle sengaja menghindari *trace* dan memakai *throttling* (Wang dkk., 2024). PBScaler memakai korelasi metrik pada graf (Xie dkk., 2024).

**Pola keterbatasan.** Dari tabel di §3 terlihat lima pola. Kelimanya dibatasi pada tujuh paper yang dibaca mendalam.

1. **Akurasi lokalisasi dilaporkan secara agregat.** FIRM melaporkan AUC 0,978 dan akurasi ±93% tanpa rincian per posisi graf atau per jenis gangguan (Qiu dkk., 2020). Sage menguji *fan-out* hanya pada topologi sintetis dan melaporkan hasil agregat (Gan dkk., 2021). Fang dkk. (2026) secara eksplisit tidak menganalisis posisi graf. CRISP tidak mengukur akurasi terhadap *ground truth* (Z. Zhang dkk., 2022).
2. **Sinyal *throttle* belum dievaluasi pada *bottleneck* non-CPU yang diinjeksikan.** Autothrottle dan Sinan tidak menyuntikkan gangguan (Wang dkk., 2024; Y. Zhang dkk., 2021). PBScaler menyuntikkan gangguan non-CPU hanya untuk mengevaluasi lokalisasi (Xie dkk., 2024). Untuk PEMA hanya abstrak yang dibaca, sehingga tidak dapat disimpulkan (Hossen dkk., 2022).
3. **Biaya aksi CPU yang tidak memperbaiki SLO tidak dipisahkan per jenis gangguan.** FIRM memiliki aksi jaringan, sehingga pertanyaan ini tidak muncul di sana. Sinan dan PBScaler mengukur biaya total.
4. **Ketidakpastian statistik jarang dilaporkan.** Tidak satu pun dari tujuh paper menyatakan jumlah repetisi independen dan IK untuk metrik utamanya. Autothrottle hanya memberi *boxplot* antarjendela dalam satu run.
5. **Perilaku CI (p99/p50) tidak dikarakterisasi.** FIRM memakai CI sebagai fitur, tetapi tidak membahas kondisi ketika CI tetap kecil walaupun service melambat. Pada literatur yang dikaji, belum ditemukan sumber telaah-sejawat yang mengukur perilaku CI secara khusus (`catatan-riset.md` §E.5 butir 3).

**Catatan perbandingan.** Angka antarpaper tidak setara. Lingkungannya berbeda (cluster fisik 15 node, produksi Uber, emulasi satu host), demikian pula aplikasinya dan definisi akurasinya (AUC, Top@1, akurasi per jendela). Penelitian ini tidak membandingkan angka mentah dengan paper lain. Yang dibandingkan adalah **apa yang diukur dan dilaporkan**.

---

## 5. Research gap (bahan §4.2 D, P3–P4 dan §4.3 C, P3)

**Draf rumusan gap.** Pada literatur yang dikaji, sinyal lokalisasi *bottleneck* untuk pengelolaan resource microservices dievaluasi dengan tiga cara: secara agregat, yaitu akurasi rata-rata lintas service dan jenis gangguan (Qiu dkk., 2020; Gan dkk., 2021); tanpa gangguan terinjeksi (Y. Zhang dkk., 2021; Wang dkk., 2024); atau tanpa aksi *autoscaling* (Z. Zhang dkk., 2022; Fang dkk., 2026). Belum ditemukan karakterisasi yang sekaligus memenuhi tiga syarat:
- (i) memperlakukan **posisi service pada graf panggilan**, yang dioperasionalkan sebagai porsi *trace* ketika service berada di *critical path*, dan **jenis gangguan** (CPU vs *delay* jaringan) sebagai faktor terkontrol;
- (ii) mengukur ketepatan **masing-masing sinyal** (RI, CI, p99 *self-time*, *throttle ratio*) sebagai pemicu aksi CPU pada kondisi sistem yang sama;
- (iii) melaporkan ketidakpastian berdasarkan repetisi independen.

**Konsekuensi.** Kondisi batas ketika kriteria seperti CI ≥ ambang berhenti menunjuk penyebab tidak diketahui, padahal kriteria itu dipakai sebagai bagian dari kerangka lokalisasi. Observasi awal menunjukkan bahwa batas ini bisa tajam. Pada gangguan CPU, aturan RI+CI memilih media dengan benar hanya pada 0,18 [0,08; 0,26] jendela pemicu, sedangkan pada text 1,00 [1,00; 1,00] (eksploratif; TAHAP1 FA1). Selain itu, belum diketahui apakah kegagalan itu mencerminkan sifat sistem (p50 ikut naik) atau artefak estimasi (sampel CI yang kecil dan terseleksi). Kedua penjelasan membawa implikasi rancangan yang berbeda.

**Yang bukan gap.** Pernyataan berikut **tidak** diklaim sebagai gap:
- "*Scaling* service yang bukan *bottleneck* itu sia-sia": sudah ditunjukkan PBScaler.
- "*Throttling* lebih berkorelasi dengan *latency* daripada utilisasi": sudah ditunjukkan Autothrottle.
- "Aturan sederhana bisa menyamai metode canggih": sudah ditunjukkan Fang dkk. (2026).
- "CI tidak berubah bila p99 dan p50 naik proporsional": ini identitas matematis.

---

## 6. Motivasi penelitian (bahan §4.2 E)

**P1 (mengapa gap perlu ditangani).** Sinyal lokalisasi menentukan service mana yang diberi CPU. Jika sinyal itu diam atau menunjuk service yang salah pada kondisi tertentu, *autoscaler* menunda pemulihan atau menghabiskan CPU di tempat yang salah. Observasi awal menunjukkan dua kondisi seperti itu.
- **Service yang jarang berada di *critical path*.** Pada media dan user, CI tetap ≈ 2,4–2,5 walaupun RI ≈ 0,85–0,88.
- ***Delay* jaringan konstan.** RI dan CI sasaran hanya bereaksi di jendela transisi.

Pada gangguan CPU, aksi pertama yang tepat sasaran berasosiasi dengan M1 median 0,23, sedangkan yang salah sasaran 0,62 (TAHAP1 FA5; observasional). Semua angka ini eksploratif dan berasal dari 2–8 run statis per skenario, sehingga belum cukup untuk kesimpulan.

**P2 (alasan pendekatan).** Penelitian ini memilih jalur ***empirical characterization*** dan tidak mengusulkan *localizer* baru. Ada tiga alasan.
- **Observasi pasif.** Setiap run dijalankan tanpa aksi, lalu semua aturan dievaluasi secara kontrafaktual dari log yang sama. Akibatnya perbedaan antar-sinyal tidak tercampur dengan perbedaan aksi, dan satu run menilai semua sinyal sekaligus. Rekonstruksi keputusan dari log sudah tervalidasi 839/839 (TAHAP1 §1.5).
- **Eksperimen satu faktor.** Intensitas dan laju *sampling* diubah satu per satu, sehingga dugaan mekanisme bisa diuji tanpa menyimpulkan kausalitas dari korelasi.
- **Bukti metode baru belum ada.** Metode TRIM dari Tugas 1 belum terbukti lebih baik dalam SLO (n = 3–5 per sel), sehingga bingkai *method improvement* belum dapat didukung bukti.

---

## 7. Positioning dan kontribusi (bahan §4.3 C, P4 dan §4.2 G)

**Posisi.**

| Terhadap | Persamaan | Perbedaan |
|---|---|---|
| FIRM (Qiu dkk., 2020) | Memakai RI dan CI dari *critical path* Jaeger pada Social Network | Penelitian ini tidak mengusulkan *localizer*. Fitur masukannya dikarakterisasi per sel posisi × jenis gangguan, dan titik batas CI dicari. Yang diuji adalah aturan ambang sederhana, bukan SVM+RL FIRM |
| Sage (Gan dkk., 2021) | Membedakan topologi berantai dan *fan-out* | Aplikasi nyata (bukan topologi sintetis), per sinyal, per jenis gangguan, dengan repetisi |
| CRISP (Z. Zhang dkk., 2022) | Definisi *critical path* dengan aturan LFC | CRISP menjadi landasan mekanisme. Penelitian ini mengukur akibat aturan LFC terhadap sampel sinyal (porsi_cp, n_cp) |
| Autothrottle (Wang dkk., 2024), PEMA (Hossen dkk., 2022) | *Throttle ratio* sebagai penanda kekurangan CPU | *Throttle* diuji pada gangguan non-CPU dan campuran yang diinjeksikan, berdampingan dengan sinyal *trace* |
| PBScaler (Xie dkk., 2024) | Lokalisasi *bottleneck* sebelum *scaling* | Sinyal *trace* CP dan *throttle* (bukan metrik + PageRank); dievaluasi pada gangguan terinjeksi (bukan hanya perubahan beban) |
| Fang dkk. (2026), Pham dkk. (2024) | Studi evaluasi empiris; aturan sederhana sebagai pembanding | Fokusnya sinyal pemicu *autoscaling* daring per jendela 15 s, bukan RCA luring. Posisi graf dijadikan faktor, dan jeda temporal ikut diukur |

**Kontribusi yang ditargetkan.** Isi akhirnya bergantung pada hasil konfirmatori. Kontribusi yang tidak didukung data akan dihapus atau dilaporkan sebagai hasil negatif.
1. **Karakterisasi empiris** nilai RI, CI, p99 *self-time*, dan *throttle ratio* service sasaran, beserta akurasi pemilihan tiap aturan per sel (porsi_cp × jenis gangguan) dengan IK 95% tingkat run (RQ1).
2. **Investigasi *boundary* dan mekanisme.** Bagian ini mengestimasi intensitas gangguan CPU ketika CI melewati ambang, lalu memisahkan kontribusi "p50 ikut naik" dari "sampel kecil dan terseleksi" melalui eksperimen satu faktor (RQ2).
3. **Karakterisasi temporal** pelintasan ambang tiap sinyal relatif terhadap t0 injeksi dan pelanggaran SLO (RQ3). Perbandingan *delay* konstan vs ber-*jitter* dipindahkan ke pekerjaan lanjutan (lihat `TAHAP3-rancangan.md` §0).
4. ***Dataset* dan skrip** per run dengan komponen sinyal dan cap waktu Kubernetes, sebagai artefak reproduksi. Ini kontribusi pendukung, bukan kontribusi ilmiah utama.

---

## 8. Ancaman kebaruan dan cara membedakan diri

**Draf paragraf (jujur, untuk §4.3 C atau Diskusi).** Beberapa bagian penelitian ini sudah memiliki padanan di literatur, dan naskah perlu menyatakannya secara terbuka.
- **Fang dkk. (2026).** Mereka sudah menunjukkan, dalam bingkai studi empiris, bahwa *benchmark* RCA yang terlalu mudah menutupi kelemahan metode, bahwa aturan ambang sederhana dapat menyamai model mutakhir, dan bahwa pola gejala (lokal vs menjalar) menentukan keberhasilan lokalisasi. Penelitian ini mengikuti semangat yang sama dan tidak mengklaim bingkai evaluasinya sebagai hal baru.
- **PBScaler (Xie dkk., 2024).** Paper ini sudah menunjukkan bahwa menambah resource pada service yang abnormal tetapi bukan *bottleneck* tidak menurunkan pelanggaran SLO. Karena itu, temuan Tugas 1 bahwa pemilihan naif boros tidak boleh disajikan sebagai temuan baru secara umum.
- **Autothrottle dan PEMA.** Autothrottle sudah menggunakan *throttle ratio* sebagai sinyal utama dan berargumen bahwa *tracing* dapat menyesatkan (Wang dkk., 2024). Abstrak PEMA menunjukkan arah serupa (Hossen dkk., 2022). Sinyal *throttle* jadi bukan kontribusi penelitian ini.
- **Sage (Gan dkk., 2021).** Sage sudah membedakan topologi berantai dan *fan-out*, meskipun hanya pada aplikasi sintetis.
- **Shetty dkk. (2025).** Mereka menganjurkan agar limit CPU dihapus. Bila anjuran itu diikuti, sinyal *throttle* dan *autoscaling* berbasis limit tidak lagi tersedia. Ini membatasi keberlakuan seluruh temuan pada *deployment* yang memasang limit CPU.

**Pembeda.** Penelitian ini membedakan diri pada tiga hal yang tidak ditemukan dalam literatur yang dikaji:
1. posisi service (porsi_cp) dan jenis gangguan sebagai **faktor terkontrol** untuk sinyal pemicu *autoscaling* pada aplikasi nyata;
2. **uji mekanisme** atas kegagalan kriteria CI dengan eksperimen satu faktor, bukan sekadar mencatat bahwa CI gagal;
3. pelaporan **ketidakpastian tingkat run** dengan repetisi independen.

Ketiga pembeda ini baru bernilai bila hasil konfirmatori mendukungnya. Bila CI ternyata gagal hanya karena sampel kecil, kontribusinya bergeser menjadi peringatan metodologis tentang estimasi persentil dari sampel *trace* yang sedikit. Itu tetap layak dilaporkan, tetapi bingkainya berbeda.

| Ancaman | Sudah ada | Tanggapan di naskah |
|---|---|---|
| Fang dkk. (2026) | Bingkai studi empiris RCA; aturan sederhana setara; pola gejala menentukan hasil | Akui sebagai bingkai yang sama. Bedakan pada posisi graf sebagai faktor, sinyal pemicu *autoscaling*, dan jeda temporal |
| PBScaler (Xie dkk., 2024) | *Scaling* non-*bottleneck* tidak menurunkan pelanggaran SLO | Jangan klaim "naif boros" sebagai hal baru. Fokus pada sinyal *trace*/*throttle* pada gangguan terinjeksi |
| Autothrottle (Wang dkk., 2024), PEMA (Hossen dkk., 2022) ◐ | *Throttle* sebagai sinyal kekurangan CPU | Sinyal *throttle* bukan kontribusi. Kontribusinya bukti terkontrol pada gangguan non-CPU/campuran. Baca teks lengkap PEMA sebelum klaim rinci |
| Sage (Gan dkk., 2021) | Chain vs Fanout sudah diuji (sintetis) | Aplikasi nyata, per sinyal, per jenis gangguan, repetisi |
| Shetty dkk. (2025) | Anjuran menghapus limit CPU | Nyatakan sebagai batas keberlakuan (validitas eksternal) |
| Identitas matematis CI | "CI tetap bila p99 dan p50 naik proporsional" sudah jelas dengan sendirinya | Nilai tambahnya pada kuantifikasi **kapan** kondisi itu terjadi dan pada pemisahan dari efek sampel kecil |
| Penelusuran tidak sistematis | Mungkin ada replikasi FIRM yang belum ditemukan | Sebelum submit: telusuri karya yang mengutip FIRM, Autothrottle, dan Sage (`catatan-riset.md` §E.5) **[PERLU SUMBER: hasil telusur sitasi lanjutan]** |

---

## 9. Usulan judul (untuk dikonsultasikan ke dosen)

Semua usulan menghindari klaim "optimal", "*novel*", atau "*intelligent*", dan tidak mendahului hasil. Jumlah kata dicantumkan karena JNTETI membatasi judul maksimal 12 kata (`CALON-JURNAL.md`). Batas judul JUTI belum diketahui **[PERLU DATA: pedoman penulis JUTI]**.

| No | Bahasa Inggris (jumlah kata) | Bahasa Indonesia | Catatan |
|---|---|---|---|
| J1 | *Empirical Characterization of Trace-Based Bottleneck Localization Signals for Microservice Autoscaling under Fault Injection* (13) | Karakterisasi Empiris Sinyal Lokalisasi *Bottleneck* Berbasis *Trace* untuk *Autoscaling Microservices* pada Gangguan Terinjeksi | Judul kerja RENCANA §3. Belum menyebut *throttling* |
| J2 | *Characterizing Trace-Correlation, Tail-Ratio, and CPU-Throttling Signals across Fault Types and Critical-Path Positions in Microservices* (14) | Karakterisasi Sinyal Korelasi *Trace*, Rasio Ekor, dan *Throttling* CPU menurut Jenis Gangguan dan Posisi *Critical Path* pada *Microservices* | Paling spesifik terhadap faktor dan sinyal. Terlalu panjang untuk JNTETI |
| J3 | *Bottleneck Localization Signals for Microservice CPU Autoscaling: An Empirical Study* (10) | Studi Empiris Sinyal Lokalisasi *Bottleneck* untuk *Autoscaling* CPU *Microservices* | Pendek dan aman untuk batas 12 kata, tetapi kurang menyebut kondisi |

Rekomendasi sementara: **J1** untuk JUTI (wajib berbahasa Inggris), atau **J3** bila jurnal tujuan membatasi panjang judul. J2 dipakai bila hasil konfirmatori memperlihatkan bahwa faktor posisi dan jenis gangguan memang menjadi temuan utama.

---

## 10. Catatan untuk penulisan naskah

- Sumber ◐ (PEMA, SHOWAR, TraceRCA, MicroRank, MicroRCA, Eadro, Nezha, GRAF, Erms, Derm, Ursa, Erlang, Pham dkk.) hanya boleh dikutip untuk isi abstraknya.
- Nomor halaman Autothrottle dan Sage perlu dicocokkan dengan PDF (`catatan-riset.md` §A, §E.5).
- Angka Autothrottle "13,2×" vs 71/5 ≈ 14,2× belum dikutip di sini karena masih `[PERLU DICEK]` di catatan riset.
- JNTETI mensyaratkan minimal 20 referensi dengan ≥ 80% sumber primer (`CALON-JURNAL.md`). Daftar 35 sumber sudah mencukupi jumlahnya, tetapi proporsi sumber primer perlu dihitung saat naskah disusun.

---

## Daftar Pustaka

Baarzi, A. F., & Kesidis, G. (2021). SHOWAR: Right-sizing and efficient scheduling of microservices. Dalam *Proceedings of the ACM Symposium on Cloud Computing (SoCC '21)* (hlm. 427–441). Association for Computing Machinery. https://doi.org/10.1145/3472883.3486999

Chen, L., Luo, S., Lin, C., Mo, Z., Xu, H., Ye, K., & Xu, C. (2024). Derm: SLA-aware resource management for highly dynamic microservices. Dalam *2024 ACM/IEEE 51st Annual International Symposium on Computer Architecture (ISCA)* (hlm. 424–436). IEEE. https://doi.org/10.1109/ISCA59077.2024.00039

Dean, J., & Barroso, L. A. (2013). The tail at scale. *Communications of the ACM, 56*(2), 74–80. https://doi.org/10.1145/2408776.2408794

Fang, A., Zhang, S., Yang, Y., Wu, H., Xu, J., Wang, X., Wang, R., Wang, M., Lu, Q., & He, P. (2026). Rethinking the evaluation of microservice RCA with a fault propagation-aware benchmark. *Proceedings of the ACM on Software Engineering, 3*(FSE), 1605–1627. https://doi.org/10.1145/3797100

Fu, N., Cheng, G., Teng, Y., Dai, G., Yu, S., & Chen, Z. (2025). Intelligent root cause localization in microservice systems: A survey and new perspectives. *ACM Computing Surveys, 57*(12), 1–37. https://doi.org/10.1145/3736755

Gan, Y., Liang, M., Dev, S., Lo, D., & Delimitrou, C. (2021). Sage: Practical and scalable ML-driven performance debugging in microservices. Dalam *Proceedings of the 26th ACM International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '21)* (hlm. 135–151). Association for Computing Machinery. https://doi.org/10.1145/3445814.3446700

Gan, Y., Zhang, Y., Cheng, D., Shetty, A., Rathi, P., Katarki, N., Bruno, A., Hu, J., Ritchken, B., Jackson, B., Hu, K., Pancholi, M., He, Y., Clancy, B., Colen, C., Wen, F., Leung, C., Wang, S., Zaruvinsky, L., … Delimitrou, C. (2019a). An open-source benchmark suite for microservices and their hardware-software implications for cloud & edge systems. Dalam *Proceedings of the 24th International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '19)* (hlm. 3–18). Association for Computing Machinery. https://doi.org/10.1145/3297858.3304013

Gan, Y., Zhang, Y., Hu, K., Cheng, D., He, Y., Pancholi, M., & Delimitrou, C. (2019b). Seer: Leveraging big data to navigate the complexity of performance debugging in cloud microservices. Dalam *Proceedings of the 24th International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '19)* (hlm. 19–33). Association for Computing Machinery. https://doi.org/10.1145/3297858.3304004

Hossen, M. R., Islam, M. A., & Ahmed, K. (2022). Practical efficient microservice autoscaling with QoS assurance. Dalam *Proceedings of the 31st International Symposium on High-Performance Parallel and Distributed Computing (HPDC '22)* (hlm. 240–252). Association for Computing Machinery. https://doi.org/10.1145/3502181.3531460

Huye, D., Shkuro, Y., & Sambasivan, R. R. (2023). Lifting the veil on Meta's microservice architecture: Analyses of topology and request workflows. Dalam *2023 USENIX Annual Technical Conference (USENIX ATC 23)* (hlm. 419–432). USENIX Association. https://www.usenix.org/conference/atc23/presentation/huye

Lee, C., Yang, T., Chen, Z., Su, Y., & Lyu, M. R. (2023). Eadro: An end-to-end troubleshooting framework for microservices on multi-source data. Dalam *2023 IEEE/ACM 45th International Conference on Software Engineering (ICSE)* (hlm. 1750–1762). IEEE. https://doi.org/10.1109/ICSE48619.2023.00150

Li, Z., Chen, J., Jiao, R., Zhao, N., Wang, Z., Zhang, S., Wu, Y., Jiang, L., Yan, L., Wang, Z., Chen, Z., Zhang, W., Nie, X., Sui, K., & Pei, D. (2021). Practical root cause localization for microservice systems via trace analysis. Dalam *2021 IEEE/ACM 29th International Symposium on Quality of Service (IWQOS)* (hlm. 1–10). IEEE. https://doi.org/10.1109/IWQOS52092.2021.9521340

Linux Kernel Documentation. (t.t.). *CFS bandwidth control*. Diakses 15 Desember 2026, dari https://docs.kernel.org/scheduler/sched-bwc.html

Luo, S., Xu, H., Lu, C., Ye, K., Xu, G., Zhang, L., Ding, Y., He, J., & Xu, C. (2021). Characterizing microservice dependency and performance: Alibaba trace analysis. Dalam *Proceedings of the ACM Symposium on Cloud Computing (SoCC '21)* (hlm. 412–426). Association for Computing Machinery. https://doi.org/10.1145/3472883.3487003

Luo, S., Xu, H., Ye, K., Xu, G., Zhang, L., He, J., Yang, G., & Xu, C. (2022). Erms: Efficient resource management for shared microservices with SLA guarantees. Dalam *Proceedings of the 28th ACM International Conference on Architectural Support for Programming Languages and Operating Systems, Volume 1 (ASPLOS '23)* (hlm. 62–77). Association for Computing Machinery. https://doi.org/10.1145/3567955.3567964

Nguyen, T.-T., Yeom, Y.-J., Kim, T., Park, D.-H., & Kim, S. (2020). Horizontal pod autoscaling in Kubernetes for elastic container orchestration. *Sensors, 20*(16), Artikel 4621. https://doi.org/10.3390/s20164621

Park, J., Choi, B., Lee, C., & Han, D. (2021). GRAF: A graph neural network based proactive resource allocation framework for SLO-oriented microservices. Dalam *Proceedings of the 17th International Conference on emerging Networking EXperiments and Technologies (CoNEXT '21)* (hlm. 154–167). Association for Computing Machinery. https://doi.org/10.1145/3485983.3494866 [PERLU DICEK ulang di Crossref]

Pham, L., Ha, H., & Zhang, H. (2024). Root cause analysis for microservice system based on causal inference: How far are we? Dalam *Proceedings of the 39th IEEE/ACM International Conference on Automated Software Engineering (ASE '24)* (hlm. 706–715). Association for Computing Machinery. https://doi.org/10.1145/3691620.3695065

Qiu, H., Banerjee, S. S., Jha, S., Kalbarczyk, Z. T., & Iyer, R. K. (2020). FIRM: An intelligent fine-grained resource management framework for SLO-oriented microservices. Dalam *14th USENIX Symposium on Operating Systems Design and Implementation (OSDI 20)* (hlm. 805–825). USENIX Association. https://www.usenix.org/conference/osdi20/presentation/qiu

Rzadca, K., Findeisen, P., Swiderski, J., Zych, P., Broniek, P., Kusmierek, J., Nowak, P., Strack, B., Witusowski, P., Hand, S., & Wilkes, J. (2020). Autopilot: Workload autoscaling at Google. Dalam *Proceedings of the Fifteenth European Conference on Computer Systems (EuroSys '20)* (hlm. 1–16). Association for Computing Machinery. https://doi.org/10.1145/3342195.3387524

Sachidananda, V., & Sivaraman, A. (2024). Erlang: Application-aware autoscaling for cloud microservices. Dalam *Proceedings of the Nineteenth European Conference on Computer Systems (EuroSys '24)* (hlm. 888–923). Association for Computing Machinery. https://doi.org/10.1145/3627703.3650084 [rentang halaman PERLU DICEK]

Shetty, C. C., Chakraborty, S., Franke, H., Shwartz, L., Narayanaswami, C., Gupta, I., & Jha, S. (2025). CPU-limits kill performance: Time to rethink resource control. Dalam *Proceedings of the 2025 ACM Symposium on Cloud Computing (SoCC '25)* (hlm. 125–133). Association for Computing Machinery. https://doi.org/10.1145/3772052.3772219

Sigelman, B. H., Barroso, L. A., Burrows, M., Stephenson, P., Plakal, M., Beaver, D., Jaspan, S., & Shanbhag, C. (2010). *Dapper, a large-scale distributed systems tracing infrastructure* (Laporan teknis). Google. https://research.google/pubs/dapper-a-large-scale-distributed-systems-tracing-infrastructure/

Soldani, J., & Brogi, A. (2022). Anomaly detection and failure root cause analysis in (micro)service-based cloud applications: A survey. *ACM Computing Surveys, 55*(3), 1–39. https://doi.org/10.1145/3501297

Straesser, M., Grohmann, J., von Kistowski, J., Eismann, S., Bauer, A., & Kounev, S. (2022). Why is it not solved yet? Challenges for production-ready autoscaling. Dalam *Proceedings of the 2022 ACM/SPEC International Conference on Performance Engineering (ICPE '22)* (hlm. 105–115). Association for Computing Machinery. https://doi.org/10.1145/3489525.3511680

Wang, Z., Li, P., Liang, C.-J. M., Wu, F., & Yan, F. Y. (2024). Autothrottle: A practical bi-level approach to resource management for SLO-targeted microservices. Dalam *21st USENIX Symposium on Networked Systems Design and Implementation (NSDI 24)* (hlm. 149–165). USENIX Association. https://www.usenix.org/conference/nsdi24/presentation/wang-zibo

Wu, L., Tordsson, J., Elmroth, E., & Kao, O. (2020). MicroRCA: Root cause localization of performance issues in microservices. Dalam *NOMS 2020 – 2020 IEEE/IFIP Network Operations and Management Symposium* (hlm. 1–9). IEEE. https://doi.org/10.1109/NOMS47738.2020.9110353

Xie, S., Wang, J., Li, B., Zhang, Z., Li, D., & Hung, P. C. K. (2024). PBScaler: A bottleneck-aware autoscaling framework for microservice-based applications. *IEEE Transactions on Services Computing, 17*(2), 604–616. https://doi.org/10.1109/TSC.2024.3376202

Yang, C.-Q., & Miller, B. P. (1988). Critical path analysis for the execution of parallel and distributed programs. Dalam *Proceedings of the 8th International Conference on Distributed Computing Systems* (hlm. 366–373). IEEE. https://doi.org/10.1109/DCS.1988.12538

Yu, G., Chen, P., Chen, H., Guan, Z., Huang, Z., Jing, L., Weng, T., Sun, X., & Li, X. (2021). MicroRank: End-to-end latency issue localization with extended spectrum analysis in microservice environments. Dalam *Proceedings of the Web Conference 2021 (WWW '21)* (hlm. 3087–3098). Association for Computing Machinery. https://doi.org/10.1145/3442381.3449905

Yu, G., Chen, P., Li, Y., Chen, H., Li, X., & Zheng, Z. (2023). Nezha: Interpretable fine-grained root causes analysis for microservices on multi-modal observability data. Dalam *Proceedings of the 31st ACM Joint European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE '23)* (hlm. 553–565). Association for Computing Machinery. https://doi.org/10.1145/3611643.3616249

Zhang, Y., Hua, W., Zhou, Z., Suh, G. E., & Delimitrou, C. (2021). Sinan: ML-based and QoS-aware resource management for cloud microservices. Dalam *Proceedings of the 26th ACM International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '21)* (hlm. 167–181). Association for Computing Machinery. https://doi.org/10.1145/3445814.3446693

Zhang, Y., Zhou, Z., Elnikety, S., & Delimitrou, C. (2024). Ursa: Lightweight resource management for cloud-native microservices. Dalam *2024 IEEE International Symposium on High-Performance Computer Architecture (HPCA)* (hlm. 954–969). IEEE. https://doi.org/10.1109/HPCA57654.2024.00077

Zhang, Z., Ramanathan, M. K., Raj, P., Parwal, A., Sherwood, T., & Chabbi, M. (2022). CRISP: Critical path analysis of large-scale microservice architectures. Dalam *2022 USENIX Annual Technical Conference (USENIX ATC 22)* (hlm. 655–672). USENIX Association. https://www.usenix.org/conference/atc22/presentation/zhang-zhizhou
