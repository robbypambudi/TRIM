# Ringkasan Disertasi: Performance-Aware and Data-Driven Evolution of Microservices Systems

Thakshila Imiya Mohottige, The University of Melbourne, Mei 2026. Pembimbing: Prof. Artem Polyvyanyy, Prof. Rajkumar Buyya (ko-pembimbing eksternal: Prof. Colin Fidge, Prof. Alistair Barros, QUT). 206 halaman PDF.
Sumber: https://clouds.cis.unimelb.edu.au/students/ThakshilaPhDThesis2026.pdf (daftar disertasi: https://clouds.cis.unimelb.edu.au/dissertations.html). Diringkas 19 Okt 2026; angka di bawah disalin dari teks tesis.

## Benang merah
Data eksekusi runtime (trace, log, metrik) dipakai untuk tiga hal: (1) memecah monolit menjadi microservices, (2) membuat microservices beradaptasi sendiri saat runtime, (3) menstandarkan format data eksekusi. Setiap hasil dievaluasi **performanya** (throughput, latency, response time), bukan hanya kualitas strukturnya.

## Research question dan kontribusi
| RQ | Pertanyaan | Kontribusi | Bab |
|---|---|---|---|
| RQ1 | How can historical executions of a software system be used to help migrate it to a microservice system that exhibits better performance? | MIST: identifikasi microservice dari *sequential pattern mining* atas trace historis (Kieker → XES → PrefixSpan/SPMF) | 4 |
| RQ2 | How can a microservice system be effectively adapted in a dynamic environment based on its execution data? | Service Colonies: tiap service = agen otonom (*inhabitant*) yang bisa split, merge, replikasi secara terdesentralisasi | 5 |
| RQ3 | How can the execution data of a software system be collected to maximize the utility of the data for the management of the system? | SEED: model data konseptual untuk event eksekusi, dipetakan ke standar XES | 6 |

Pola kontribusi per RQ: rancangan + implementasi → evaluasi terhadap baseline/benchmark → perbandingan empiris faktor-faktor.

## Gap yang dirumuskan (Bab 1.1)
- Migrasi: dominan analisis statis; analisis dinamis jarang; evaluasi hasil migrasi hampir hanya metrik struktural (coupling, cohesion, modularity), dampak performa belum diteliti.
- Self-adaptive: kebanyakan bekerja di lapisan infrastruktur dengan CPU/memori, terpusat, reaktif, berbasis aturan; dampak performa adaptasi jarang divalidasi.
- Data eksekusi: OpenTelemetry fokus tracing terdistribusi, XES untuk proses bisnis; belum ada model konseptual untuk konstruk perangkat lunak (method, thread, call stack).

## Metode related work (Bab 3)
- SLR migrasi mengikuti Kitchenham & Charters (2007): 5 basis data (Web of Science, Scopus, ScienceDirect, ACM DL, IEEE Xplore), pencarian 23 Jan 2023, 4.843 → 2.441 (hapus duplikat) → 220 (inklusi/eksklusi) → 107 (teks penuh) + 10 (snowballing) = **117 studi primer**. Taksonomi disusun dengan metode Nickerson et al. (2013).
- Review self-adaptive: Scopus + WoS, kata kunci "self-adapt*", "software*", "architecture"; 1.496 → **21 studi**. Tabel 3.8 membandingkan 8 properti (self-adaptive, desentralisasi, agent-based, application layer, learning-based, proaktif, split/merge, generalizable) dengan label addressed/partial/not/N/A. Temuan: tidak ada studi yang memenuhi kedelapannya; proaktif hanya 3 studi, agent-based penuh hanya 2.
- Review log → event log: **50 studi primer** di 6 domain.

## Evaluasi MIST (Bab 4)
- Aplikasi: JForum 2.8.3 (32.171 LoC) dan Apache Roller 5.2.0 (53.889 LoC).
- 5 properti pola: support, confidence, pattern length, average depth, average execution time → 2^5 − 1 = **31 kombinasi**; 3 microservice teratas per kombinasi.
- Lingkungan: 4 server Ubuntu (4 vCPU, 16 GB) + 1 MySQL di cloud; CPU di-*stress* 100% untuk meniru edge/IoT; beban JMeter 150 thread (JForum) dan 200 thread (Roller); **3 pengulangan, dirata-rata**.
- Hasil: *average depth* paling konsisten menaikkan throughput dan menurunkan latency; *support* konsisten menurunkan performa (pola yang sering muncul → panggilan jarak jauh lebih banyak). Struktural: MIST terbaik/kedua terbaik pada SM, CHM, CHD, IFN dibanding FoSCI, FOME, MEM, MicroMiner, DRS.

## Evaluasi Service Colonies (Bab 5)
- Prototipe aplikasi Todo (3 service: Create Todo, User Registration, Inquiry) + message router dengan antrean per service + Request Generator. Prototipe memakai **aturan reaktif**, walaupun konsepnya proaktif; split/merge disimulasikan dengan service yang sudah di-deploy.
- 5 server Ubuntu (4 vCPU, 16 GB) + MySQL. Sinyal adaptasi: **IRR** dan **queue size**, dipilih karena mudah diukur secara real time.
- Skenario 1 (split): IRR dinaikkan 1 → 1.000 req/s; ambang IRR = 1.000 (titik saturasi terukur) vs ambang QS = 100 (awal degradasi). Split menurunkan response time service lain; **split berbasis QS sedikit lebih baik daripada berbasis IRR**; memori total naik.
- Skenario 2 (merge) dengan IRR konstan 20 req/s untuk dua service.
- Skenario 3 (split + merge): split saat QS > 500, merge saat QS < 50; terjadi 3 kali split dan 3 kali merge; response time Inquiry membaik tiap siklus, memori rata-rata setara.
- Skenario 4 (resource terbatas): CPU di-*stress*, JVM 32 MB per service, IRR 500 req/s, split saat QS > 5.000; hasil terbaik secara keseluruhan (TP naik, ART turun, AE dan MG positif).
- Bahasa pemodelan: ACML (Adapt Case Modeling Language) di atas UML untuk sensor, efektor, knowledge.
- Tantangan yang diakui: kompleksitas sistem, verifikasi dan validasi, update dinamis, heterogenitas, persistensi data, re-engineering.

## Metrik evaluasi (Bab 2.5.4)
- RT, ART = (1/N) Σ RT_i
- AE = (ART_before − ART_after) / ART_before; > 0 efektif, = 0 tanpa dampak, < 0 tidak efektif
- TP = N / T_total
- QS = jumlah request menunggu di antrean pada waktu t
- IRR = N / Δt
- MC = heap terpakai JVM = H(t) − F(t)
- MG = 1 − M̄_r / M̄_b, dengan M̄ = (1/T) ∫ M(t) dt (rata-rata berbobot waktu)

## SEED (Bab 6)
29 properti log dari 50 studi → entitas Event, Trace, MethodInstance, Method, ClassInstance, Class, Package, Thread, Node dalam 5 lapisan (source code, runtime, event, trace, interaction); dipetakan ke XES; divalidasi terhadap 42 spesifikasi kepatuhan: 20 langsung + 19 turunan = 93% cakupan.

## Reproducibility
- MIST: https://github.com/thakshilad/MIST (folder: tool, JMeter test suites, library SPMF, input log Kieker, output antara, hasil).
- Service Colonies: https://github.com/thakshilad/ServiceColonyResources (TodoApp, LoadBalancer, RequestGenerator, Results).
- Semua parameter lewat `application.properties`.

## Arah lanjutan (Bab 7.2)
Identifikasi microservice yang memperhitungkan partisi database; pembuatan kode berbantuan LLM + RAG; kesetaraan perilaku via *conformance checking*; Service Colonies dengan prediksi (RL, time series) dan uji skala industri; logging adaptif dan sadar privasi; pipeline modernisasi end-to-end.

## Publikasi terkait (dari Preface)
- Information and Software Technology 183 (2025) 107732: SLR reengineering ke microservices.
- ICWS 2026 (in press): MIST.
- FSE 2024 workshop (2030 Software Engineering): Service Colonies; versi jurnal di ACM TOSEM (review).
- JSS (under review): SEED.
