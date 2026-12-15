---
mata_kuliah: Cloud Computing (Komputasi Awan)
dosen: "[belum diisi]"
jenis: Artikel ilmiah (paper jurnal nasional) + eksperimen + repository reproducibility
lanjutan_dari: tugas/cloud-tugas-1 (TRIM / lokalisasi ala FIRM pada DeathStarBench Social Network)
tenggat: bukti submit pada minggu ke-17 kalender perkuliahan (tanggal pasti belum diisi)
diterima: 15 Desember 2026
catatan: Teks di bawah disalin persis dari pesan pengguna. Jangan diubah.
---

Spesifikasi Tugas 2
Observation-Driven Research Paper — Komputasi Awan
1. Tugas yang harus dikerjakan
Lanjutkan penelitian yang telah dikembangkan pada tugas sebelumnya. Lakukan observasi dan eksperimen pada sistem komputasi awan aktual atau emulasi, analisis data yang diperoleh, dan tuliskan hasil penelitian dalam bentuk artikel ilmiah. Identifikasi fenomena, karakteristik, dinamika, dan batas operasional sistem; jangan berhenti pada implementasi teknologi.
Pilih salah satu jalur kontribusi: empirical characterization, behavioral modeling, atau method improvement. Apabila tidak mengusulkan algoritma baru, tunjukkan kontribusi ilmiah temuan empiris terhadap penelitian terdahulu.
Alur penelitian: observasi awal → identifikasi fenomena → kajian literatur dan research gap → research questions → rancangan eksperimen → pengukuran → karakterisasi dan analisis → temuan → kontribusi. Apabila metode baru diusulkan, lakukan evaluasi komparatif setelah metode diimplementasikan.
2. Pekerjaan dan ketentuan wajib

* Lanjutkan topik, metode, atau lingkungan eksperimen tugas sebelumnya.
* Lakukan observasi awal sebelum menetapkan atau menyempurnakan metode; bedakan observasi eksploratif dan eksperimen konfirmatori.
* Lakukan eksperimen pada sistem aktual atau emulasi, bukan hanya simulasi.
* Gunakan minimal 15 referensi ilmiah yang dapat diverifikasi; bandingkan minimal lima paper secara mendalam. Prioritaskan publikasi lima tahun terakhir; referensi fundamental yang lebih lama diperbolehkan.
* Tentukan jurnal nasional tujuan minimal SINTA 4. Sertakan screenshot status akreditasi dan aktivitas penerbitan tahun 2026. Konsultasikan judul dan jurnal tujuan.
* Tulis paper sesuai template jurnal tujuan. Minta persetujuan dosen sebelum submit. Kumpulkan bukti submit pada minggu ke-17 sesuai kalender perkuliahan.
* Sediakan repository berisi source code, konfigurasi, script eksperimen, raw dataset, notebook analisis, dan dokumentasi reproducibility.

3. Observasi yang harus dilakukan
3.1. Object of observation dan observable attributes
Definisikan subsistem yang diamati, batas sistem, input, state internal, output, dan observation points. Sebagai contoh, objek bukan sekadar Kubernetes, melainkan dinamika keputusan HPA atau perilaku aplikasi ketika workload berubah.
Identifikasi atribut yang relevan: workload (RPS, concurrency, interarrival time), resource (CPU, memory, I/O), performance (latency, throughput, error rate), state (desired/available replicas, queue length), dan temporal (reaction time, startup time, recovery time). Jelaskan definisi, satuan, sumber data, resolusi waktu, serta alasan pemilihan masing-masing atribut.
3.2. Tingkatan observasi

* Descriptive: apa yang terjadi pada sistem?
* Quantitative: seberapa besar perubahan yang terjadi dan bagaimana variasinya?
* Behavioral: bagaimana respons sistem terhadap perubahan kondisi atau stimulus?
* Relational: bagaimana hubungan dan urutan temporal antarvariabel?
* Explanatory: mekanisme apa yang dapat menjelaskan fenomena, dan bukti apa yang mendukungnya?
* Boundary: pada kondisi apa fenomena muncul, hilang, atau berubah?

Lakukan analisis yang melampaui deskripsi grafik. Jangan menyimpulkan kausalitas hanya dari korelasi; gunakan eksperimen terkontrol, perubahan satu faktor, atau bukti mekanistik untuk menguji dugaan penyebab.
3.3. Dimensi observasi

* Temporal: transisi, steady state, reaction delay, recovery, osilasi.
* Statistical: distribusi, median, percentile, variasi, outlier, ketidakpastian.
* Relational: hubungan antaratribut, correlation, time lag, interdependency.
* Boundary: threshold, saturation, failure boundary, perubahan perilaku.
* Anomaly: penyimpangan pola normal dan investigasi penyebab.
* Comparative: perbedaan perilaku antar konfigurasi, workload, atau metode.

3.4. Minimum requirement

* Minimal lima atribut yang relevan dan terdefinisi; tiga sampai lima skenario observasi yang berbeda secara substantif.
* Minimal tiga dimensi observasi, dua analisis hubungan antarvariabel, dan satu investigasi boundary atau anomaly.
* Satu tahap preliminary observation dan minimal tiga temuan empiris yang didukung bukti.
* Jumlah repetisi independen harus dijustifikasi berdasarkan variasi data, biaya eksperimen, dan ketelitian yang dibutuhkan. Target 100 repetisi jika layak; jumlah sampel time series tidak sama dengan jumlah eksperimen independen.
* Raw dataset, script observasi, dan notebook analisis wajib tersedia.

Penuhi seluruh ketentuan minimum di atas. Utamakan kedalaman dan validitas temuan. Laporkan juga hasil negatif atau tidak adanya perbedaan apabila didukung bukti yang memadai.
4. Panduan penulisan paper per section dan paragraf
Tulis paper dengan mencakup seluruh substansi berikut. Sesuaikan penamaan atau penggabungan subsection dengan template jurnal. Ikuti guidance P1, P2, dan seterusnya untuk menyusun argumentasi tiap paragraf; jumlah paragraf dapat disesuaikan dengan kebutuhan substansi dan batas halaman jurnal.
Petunjuk penggunaan contoh: seluruh contoh berikut memakai satu topik, An Empirical Characterization of Kubernetes HPA Response under Bursty Workloads. Angka, konfigurasi, gambar, tabel, hasil, dan klaim gap di sini bersifat hipotetis untuk memperlihatkan cara menulis; bukan hasil eksperimen atau kajian literatur aktual. Ganti dengan data, konfigurasi, dan referensi yang benar-benar diperoleh. Placeholder sitasi [A], [B], dan [Sitasi] bukan referensi nyata. Jangan menyalin contoh sebagai hasil penelitian. Contoh ditulis dalam Bahasa Indonesia dengan istilah teknis berbahasa Inggris; sesuaikan bahasa dengan jurnal.
4.1. Title, Abstract, Keywords
Title: spesifik terhadap objek, fenomena, kondisi, dan pendekatan penelitian. Hindari klaim optimal, intelligent, atau novel tanpa bukti. Contoh: An Empirical Characterization of Kubernetes HPA Response under Bursty Workloads.
Abstract (satu paragraf, 150–250 kata atau sesuai jurnal): kalimat awal menjelaskan konteks dan masalah; berikutnya research gap, tujuan, metode observasi, skenario dan metrik; bagian akhir menyatakan hasil utama secara kuantitatif, kesimpulan, serta implikasi. Jangan memasukkan hasil yang belum diperoleh.
Contoh abstrak (ilustratif): Perubahan workload yang mendadak dapat menyebabkan ketidakseimbangan sementara antara permintaan dan kapasitas aplikasi berbasis container. Evaluasi autoscaling yang hanya menggunakan metrik agregat belum tentu memperlihatkan dinamika selama fase transisi. Penelitian ini mengkarakterisasi respons Horizontal Pod Autoscaler (HPA) berbasis CPU pada Kubernetes terhadap variasi intensitas dan durasi lonjakan workload. Pengukuran dilakukan melalui eksperimen terkontrol dengan workload dasar 100 request/s, variasi lonjakan 300–700 request/s, dan durasi 30–120 detik. Time series utilisasi CPU, desired replicas, available replicas, throughput, serta latency diselaraskan terhadap awal perubahan workload. Dalam contoh hasil hipotetis pada lonjakan 500 request/s selama 120 detik, median decision delay adalah 20 detik dan median capacity delay adalah 15 detik. Peningkatan latency mendahului penambahan kapasitas siap pakai, dan pelanggaran SLO teramati pada kondisi 500 serta 700 request/s. Karakterisasi ini memperlihatkan pentingnya membedakan keputusan scaling dan penyediaan kapasitas dalam evaluasi kualitas layanan. Temuan dibatasi pada konfigurasi aplikasi dan cluster yang diteliti.
Keywords: 4–6 istilah yang mencerminkan bidang, objek, fenomena, dan metode.
Contoh keywords: Cloud Computing, Kubernetes, Horizontal Pod Autoscaling, Workload Dynamics, Empirical Characterization.
4.2. Introduction
A. Research Context (2–3 paragraf)
P1: Jelaskan konteks bidang penelitian dan perkembangan sistem yang relevan.
Contoh paragraf: Layanan berbasis container memungkinkan kapasitas aplikasi disesuaikan dengan perubahan permintaan. Dalam lingkungan komputasi awan, kemampuan adaptasi tersebut penting karena kapasitas yang disediakan harus mempertimbangkan kualitas layanan dan penggunaan resource. [Tambahkan sitasi yang relevan.]
P2: Jelaskan kebutuhan atau fenomena yang muncul dalam konteks tersebut.
Contoh paragraf: Permintaan terhadap aplikasi tidak selalu meningkat secara bertahap. Lonjakan permintaan dalam waktu singkat dapat menciptakan ketidakseimbangan sementara antara kapasitas pemrosesan dan beban yang diterima, sehingga pengukuran pada kondisi steady state saja belum cukup untuk menggambarkan perilaku sistem.
P3: Persempit pembahasan menuju objek observasi yang spesifik.
Contoh paragraf: Penelitian ini berfokus pada dinamika respons Horizontal Pod Autoscaler (HPA) berbasis CPU pada aplikasi Kubernetes ketika terjadi perubahan intensitas dan durasi workload. Respons diamati melalui perubahan metrik aplikasi serta state controller dan deployment.
B. Research Background and Challenges (3–4 paragraf)
P1: Perkenalkan terminologi dan mekanisme kerja sistem yang diperlukan pembaca.
Contoh paragraf: HPA menyesuaikan jumlah replica berdasarkan metrik yang dikonfigurasi dan target utilisasi. Perubahan desired replicas tidak selalu langsung menghasilkan tambahan replica yang tersedia untuk melayani request karena terdapat tahapan penjadwalan, startup, dan readiness. [Sitasi dokumentasi atau literatur.]
P2: Jelaskan beberapa tantangan penelitian serta faktor yang membuatnya sulit.
Contoh paragraf: Tantangan karakterisasi autoscaling muncul karena beberapa proses berlangsung pada skala waktu yang berbeda. Metrik dikumpulkan secara berkala, controller mengambil keputusan pada interval tertentu, dan replica baru membutuhkan waktu sebelum siap menerima trafik.
P3: Tentukan tantangan utama dan dampaknya pada performa, efisiensi, atau reliability.
Contoh paragraf: Penelitian ini memusatkan perhatian pada keterlambatan antara lonjakan workload dan penambahan kapasitas yang siap melayani request. Selama interval tersebut, latency dapat meningkat dan sebagian request dapat gagal meskipun controller kemudian menambah replica.
P4: Jelaskan mengapa tantangan tersebut penting diteliti; dukung dengan literatur.
Contoh paragraf: Memahami interval transisi tersebut diperlukan untuk menilai apakah mekanisme autoscaling dapat memenuhi service-level objective (SLO) ketika workload berubah. Literatur yang membahas respons autoscaling terhadap workload dinamis perlu digunakan untuk mendukung relevansi masalah ini. [Sitasi terverifikasi.]
C. Observed Phenomena (2–4 paragraf)
P1: Deskripsikan fenomena yang ditemukan dalam observasi awal atau dilaporkan literatur.
Contoh paragraf: Pada contoh observasi awal, peningkatan offered load dari 100 menjadi 500 request/s diikuti kenaikan p95 latency sebelum jumlah available replicas bertambah. Fenomena tersebut menunjukkan adanya interval transisi ketika kapasitas aktual belum mengikuti perubahan permintaan.
P2: Jelaskan kondisi kemunculan fenomena beserta bukti awal, misalnya grafik atau pengukuran.
Contoh paragraf: Fenomena ilustratif tersebut muncul saat aplikasi menggunakan dua replica awal dengan target utilisasi CPU 60%. Gambar 1 memperlihatkan bahwa p95 latency per jendela pengukuran meningkat dari 40 ms menjadi 280 ms, sementara penambahan replica tersedia pertama terjadi 35 detik setelah lonjakan beban.
P3: Identifikasi pola, anomali, atau hubungan yang belum dipahami.
Contoh paragraf: Urutan perubahan pada Gambar 1 memperlihatkan peningkatan CPU, perubahan desired replicas, dan penambahan available replicas pada waktu yang berbeda. Namun, observasi awal belum dapat menentukan besarnya kontribusi keterlambatan pada masing-masing tahapan.
P4: Jelaskan dampak fenomena dan aspek yang masih perlu diinvestigasi. Bedakan temuan aktual dari dugaan.
Contoh paragraf: Kondisi transisi berpotensi menyebabkan pelanggaran SLO meskipun sistem kembali stabil setelah scaling. Oleh karena itu, diperlukan eksperimen berulang yang memisahkan waktu keputusan controller dari waktu penyediaan kapasitas.
D. Existing Approaches and Research Gap (2–4 paragraf)
P1: Ringkas pendekatan konvensional untuk menangani atau memahami fenomena.
Contoh paragraf: Pendekatan reactive autoscaling menggunakan kondisi sistem saat ini untuk menyesuaikan kapasitas. Mekanisme tersebut menyediakan titik pembanding untuk memahami keterlambatan respons terhadap perubahan permintaan. [Sitasi sumber yang menjelaskan mekanisme.]
P2: Bahas pendekatan dari beberapa penelitian terdahulu yang relevan.
Contoh paragraf: Kajian literatur dapat membandingkan reactive autoscaling dengan predictive autoscaling yang memperkirakan kebutuhan kapasitas sebelum perubahan beban terjadi. Uraikan metode, asumsi, dan bukti dari paper yang benar-benar dibaca. [Sitasi paper A dan B yang terverifikasi.]
P3: Identifikasi keterbatasan bukti, asumsi, metode, atau kondisi eksperimen terdahulu.
Contoh paragraf: Apabila paper yang dibandingkan hanya melaporkan rata-rata latency dan jumlah replica pada akhir eksperimen, hasil tersebut belum cukup untuk menjelaskan urutan perubahan state ketika scaling berlangsung. Nyatakan keterbatasan ini hanya setelah memeriksa metrik dan hasil paper terkait. [Sitasi paper.]
P4: Rumuskan gap yang spesifik dan jelaskan konsekuensi ilmiah atau praktisnya.
Contoh paragraf: Berdasarkan keterbatasan yang telah diverifikasi, gap yang diteliti adalah kurangnya karakterisasi temporal yang menghubungkan perubahan workload, keputusan scaling, kesiapan replica, dan pemulihan latency pada konfigurasi yang ditinjau. Gap ini membatasi pemahaman mengenai sumber keterlambatan dan kondisi munculnya pelanggaran SLO.
E. Research Motivation (1–2 paragraf)
P1: Jelaskan mengapa gap perlu ditangani berdasarkan literatur dan observasi awal.
Contoh paragraf: Observasi awal menunjukkan bahwa puncak latency dapat terjadi sebelum replica tambahan siap melayani trafik. Karakterisasi tahapan transisi diperlukan untuk mengetahui apakah gangguan layanan terutama berkaitan dengan waktu keputusan atau penyediaan kapasitas.
P2: Jelaskan reasoning pemilihan pendekatan observasi, pemodelan, atau perbaikan metode.
Contoh paragraf: Penelitian ini menggunakan pengukuran time series yang diselaraskan terhadap waktu perubahan workload. Pendekatan tersebut memungkinkan setiap tahapan respons diidentifikasi tanpa terlebih dahulu mengubah algoritma autoscaling, sehingga perilaku baseline dapat dipahami secara sistematis.
F. Research Questions and Objectives (2–3 paragraf)
P1: Definisikan permasalahan utama dan ruang lingkupnya.
Contoh paragraf: Permasalahan penelitian adalah belum terukurnya dinamika respons HPA terhadap lonjakan workload pada lingkungan uji yang ditetapkan. Ruang lingkup mencakup aplikasi stateless, HPA berbasis CPU, dan variasi intensitas serta durasi lonjakan.
P2: Rumuskan RQ1, RQ2, dan seterusnya sebagai pertanyaan yang dapat dijawab melalui bukti empiris.
Contoh paragraf: Penelitian ini menjawab tiga pertanyaan: RQ1, bagaimana intensitas dan durasi lonjakan memengaruhi p95 latency dan waktu respons scaling? RQ2, bagaimana hubungan temporal antara perubahan desired replicas, available replicas, dan pemulihan latency? RQ3, pada kondisi workload apa target SLO tidak terpenuhi?
P3: Jelaskan tujuan penelitian yang terkait dengan setiap RQ. Contoh: bagaimana intensitas dan durasi lonjakan workload memengaruhi scaling latency dan SLO violation?
Contoh paragraf: Tujuan penelitian adalah mengukur dinamika transisi scaling, mengidentifikasi hubungan antarstate dan metrik aplikasi, serta memetakan kondisi pelanggaran SLO. Ketiga tujuan tersebut dievaluasi melalui variasi workload dan pengukuran berulang.
G. Research Contributions (1–2 paragraf)
P1: Nyatakan kontribusi dan kaitannya dengan gap.
Contoh paragraf: Kontribusi penelitian berupa karakterisasi empiris respons HPA yang membedakan waktu keputusan controller dan waktu penyediaan replica. Karakterisasi tersebut menghubungkan kedua tahapan dengan perubahan kualitas layanan pada kondisi eksperimen yang ditetapkan.
P2: Rinci pengetahuan, karakterisasi, model, dataset, atau metode yang dihasilkan. Jangan menyamakan penggunaan teknologi dengan kontribusi ilmiah.
Contoh paragraf: Penelitian menghasilkan profil temporal workload, CPU, desired replicas, available replicas, dan latency; estimasi distribusi keterlambatan antarstate; serta pemetaan kondisi pelanggaran SLO. Dataset dan script pengukuran disertakan untuk mendukung reproduksi hasil.
H. Paper Organization (opsional, 1 paragraf)
Jelaskan sistematika paper apabila diperlukan oleh jurnal.
Contoh paragraf: Bagian II membahas penelitian terdahulu, Bagian III menjelaskan konsep pendukung, Bagian IV dan V menguraikan metodologi serta desain eksperimen, Bagian VI menyajikan hasil dan pembahasan, dan Bagian VII menyampaikan kesimpulan.
4.3. Related Work
A. Classification of Existing Approaches (1–2 paragraf)
P1: Tentukan lingkup literatur yang relevan dengan fenomena.
Contoh paragraf: Kajian penelitian terdahulu difokuskan pada studi autoscaling aplikasi berbasis container yang mengevaluasi respons sistem terhadap workload dinamis. Aspek yang dibandingkan meliputi mekanisme pengambilan keputusan, karakteristik workload, resolusi pengukuran, dan metrik kualitas layanan.
P2: Kelompokkan pendekatan berdasarkan metode, objek observasi, atau permasalahan.
Contoh paragraf: Pendekatan yang dikaji dikelompokkan menjadi reactive, predictive, dan optimization-based autoscaling. Pengelompokan ini digunakan untuk membandingkan tujuan dan asumsi setiap pendekatan, bukan untuk mengasumsikan bahwa satu kelompok selalu lebih baik daripada kelompok lainnya. [Sitasi paper terkait.]
B. Analysis of Previous Research (1–2 paragraf per paper; minimal lima paper)
P1: Jelaskan problem, metode, asumsi, objek observasi, skenario, dan metrik penelitian.
Contoh paragraf: Sebagai pola penulisan, paper [A] membahas [masalah spesifik] menggunakan [metode] dengan asumsi [asumsi]. Evaluasi dilakukan pada [lingkungan dan skenario aktual dalam paper] menggunakan [metrik]. Jelaskan bagaimana rancangan tersebut memungkinkan penulis menjawab permasalahan yang diteliti.
P2: Jelaskan hasil, batasan, serta relevansinya terhadap penelitian ini. Jangan hanya menerjemahkan abstrak.
Contoh paragraf: Paper [A] melaporkan [hasil yang benar-benar tercantum beserta satuan]. Namun, [batasan yang dibuktikan dari isi paper] membatasi interpretasi terhadap [fenomena]. Penelitian ini memanfaatkan aspek [relevansi] dan menginvestigasi [perbedaan yang dapat diuji]. Ganti seluruh placeholder dengan hasil pembacaan paper.
C. Comparative Analysis and Research Positioning (2–4 paragraf)
P1: Bandingkan penelitian terdahulu melalui tabel berisi paper, problem, method, observable attributes, experiment, metrics, findings, dan limitations.
Contoh paragraf: Tabel 1 membandingkan lima penelitian berdasarkan jenis workload, mekanisme scaling, observable attributes, resolusi pengukuran, metrik, temuan, dan keterbatasan. Perbandingan tersebut digunakan untuk menilai sejauh mana masing-masing penelitian menjelaskan fase transisi kapasitas.
P2: Sintesis kesamaan, perbedaan, dan pola keterbatasan antarpaper.
Contoh paragraf: Jika hasil pembacaan menunjukkan bahwa sebagian penelitian menggunakan workload bertahap dan sebagian lainnya menggunakan lonjakan, perbedaan kondisi tersebut perlu diperhatikan ketika membandingkan waktu respons. Nilai latency dari lingkungan atau skenario yang berbeda tidak dapat langsung dianggap setara. [Sitasi masing-masing paper.]
P3: Nyatakan aspek fenomena yang belum ditangani secara memadai.
Contoh paragraf: Apabila tabel perbandingan menunjukkan tidak adanya pemisahan waktu perubahan desired replicas dan available replicas dalam paper yang ditinjau, aspek tersebut menjadi fokus investigasi. Klaim ini dibatasi pada literatur yang telah dikaji, bukan seluruh penelitian autoscaling.
P4: Jelaskan posisi dan kontribusi penelitian ini dibandingkan penelitian terdahulu.
Contoh paragraf: Berbeda dengan studi yang berfokus pada pemilihan algoritma scaling, penelitian ini memprioritaskan karakterisasi mekanisme HPA yang sudah tersedia. Fokusnya adalah hubungan temporal antara keputusan controller, kapasitas siap pakai, dan kualitas layanan, dengan kondisi eksperimen yang terdokumentasi.
4.4. Theoretical and Technical Background
A. Fundamental Concepts (2–4 paragraf)
P1: Jelaskan konsep fundamental yang digunakan.
Contoh paragraf: Autoscaling merupakan mekanisme penyesuaian kapasitas komputasi terhadap perubahan kebutuhan aplikasi. Horizontal scaling menambah atau mengurangi jumlah replica, berbeda dengan vertical scaling yang mengubah resource pada instance yang ada. [Sitasi.]
P2: Jelaskan prinsip kerja dan mekanisme sistem.
Contoh paragraf: Pada HPA berbasis CPU, controller menggunakan rasio metrik aktual terhadap target untuk memperkirakan jumlah replica yang dibutuhkan. Keputusan tersebut kemudian dipengaruhi oleh batas replica dan kebijakan scaling yang dikonfigurasi. [Sitasi dokumentasi versi yang digunakan.]
P3: Definisikan formulasi matematis atau model bila relevan.
Contoh paragraf: Dalam model dasar, desired replicas dihitung sebagai ceil(r × u/u_target), dengan r jumlah replica saat ini, u utilisasi CPU terukur, dan u_target utilisasi target. Formulasi ini merupakan penyederhanaan; toleransi, data metrik yang hilang, stabilisasi, dan kebijakan scaling perlu diperhitungkan sesuai implementasi.
P4: Kaitkan teori dengan fenomena yang diobservasi.
Contoh paragraf: Karena jumlah replica yang diinginkan belum tentu sama dengan jumlah replica yang tersedia, pengukuran kedua state diperlukan untuk membedakan keputusan controller dari penyediaan kapasitas. Perbedaan waktu antarkeduanya menjadi salah satu variabel analisis.
B. Supporting Technologies (1–2 paragraf per teknologi)
P1: Jelaskan mekanisme teknologi yang relevan.
Contoh paragraf: Prometheus digunakan untuk menyimpan time series metrik aplikasi dan infrastruktur. Pengukuran latency dari sisi client dilengkapi dengan pencatatan state Kubernetes sehingga perubahan kualitas layanan dapat dibandingkan dengan peristiwa scaling.
P2: Jelaskan perannya dalam observasi dan alasan penggunaan. Bagian ini bukan tutorial instalasi.
Contoh paragraf: Pemilihan Prometheus didasarkan pada kebutuhan pengumpulan metrik dengan timestamp yang dapat dianalisis kembali. Metrik CPU yang digunakan HPA tetap dibedakan dari data monitoring Prometheus; sumber metrik dan interval pembaruannya dicatat secara eksplisit.
4.5. Research Methodology
A. Problem Definition (2–3 paragraf)
P1: Definisikan permasalahan secara teknis, termasuk batas sistem.
Contoh paragraf: Sistem yang diteliti menerima workload eksternal dan mengubah jumlah replica melalui HPA berbasis CPU. Permasalahan didefinisikan sebagai karakterisasi keterlambatan respons ketika offered load berubah, sejak stimulus diberikan sampai kapasitas bertambah dan latency kembali memenuhi target.
P2: Definisikan input, output, state, parameter, dan variabel; gunakan formulasi apabila relevan.
Contoh paragraf: Pada waktu t, W(t) menyatakan offered load (request/s), U(t) utilisasi CPU (%), D(t) desired replicas, A(t) available replicas, dan L(t) p95 latency (ms) per jendela pengukuran. W(t) dikendalikan generator workload, sedangkan U(t), D(t), A(t), dan L(t) diobservasi.
P3: Nyatakan objective, constraint, dan asumsi.
Contoh paragraf: Eksperimen bertujuan mengestimasi waktu respons dan kondisi pelanggaran SLO dengan batas dua hingga delapan replica. Aplikasi diasumsikan stateless, image tersedia sebelum eksperimen, dan kapasitas node tidak mengalami perubahan selama satu run.
B. Object of Observation (2–3 paragraf)
P1: Definisikan objek atau subsistem yang diamati.
Contoh paragraf: Objek observasi adalah siklus respons HPA pada deployment aplikasi HTTP stateless. Siklus dimulai saat workload berubah, mencakup perubahan desired replicas dan available replicas, serta berakhir ketika kualitas layanan pulih atau durasi pengamatan selesai.
P2: Jelaskan komponen, mekanisme, dan interaksinya.
Contoh paragraf: Generator workload mengirim request ke service aplikasi. HPA memperoleh metrik CPU melalui sumber metrik yang dikonfigurasi dan memperbarui target replica deployment. Replica baru melalui proses scheduling dan readiness sebelum dapat berkontribusi pada kapasitas layanan.
P3: Jelaskan batas observasi serta aspek yang tidak dicakup.
Contoh paragraf: Observasi dibatasi pada satu cluster, satu deployment, dan satu jenis aplikasi CPU-bound. Perilaku multi-cluster, vertical autoscaling, dan perubahan kapasitas node tidak dianalisis sehingga hasil tidak langsung digeneralisasi ke konfigurasi tersebut.
C. Observable Attributes (3–4 paragraf)
P1: Identifikasi input, state internal, dan output yang dapat diobservasi.
Contoh paragraf: Input yang diamati adalah offered RPS dan durasi lonjakan. State internal meliputi utilisasi CPU, desired replicas, dan available replicas. Output sistem meliputi achieved throughput, p95 latency, serta error rate.
P2: Definisikan atribut, satuan, sumber, dan teknik pengukuran.
Contoh paragraf: Offered RPS dihitung dari jumlah request yang dijadwalkan per detik; throughput dari request berhasil per detik. CPU dicatat relatif terhadap CPU request, replica dicatat sebagai jumlah instance, dan latency diukur dalam milidetik dari sisi client menggunakan jendela lima detik.
P3: Jelaskan mengapa perubahan atribut merepresentasikan perilaku sistem.
Contoh paragraf: CPU memperlihatkan tekanan resource, sedangkan desired replicas menunjukkan keputusan controller. Available replicas merepresentasikan kapasitas yang siap digunakan; latency dan error rate menunjukkan dampak perubahan kapasitas pada kualitas layanan.
P4: Nyatakan dugaan hubungan antaratribut yang akan diuji.
Contoh paragraf: Hipotesis awal adalah bahwa peningkatan intensitas workload memperbesar latency selama interval ketika available replicas belum bertambah. Hipotesis kedua adalah bahwa jeda antara perubahan desired dan available replicas berkaitan dengan waktu pemulihan layanan. Kedua dugaan diuji melalui eksperimen lanjutan.
D. Preliminary Observation (3–5 paragraf)
P1: Jelaskan tujuan observasi awal.
Contoh paragraf: Observasi awal dilakukan untuk mengidentifikasi urutan respons sistem terhadap perubahan workload dan menentukan atribut yang perlu direkam dalam eksperimen utama. Observasi ini bersifat eksploratif dan belum digunakan untuk membuat kesimpulan umum.
P2: Jelaskan konfigurasi, stimulus, skenario, dan prosedur observasi.
Contoh paragraf: Pada run eksploratif, aplikasi dimulai dengan dua replica, target CPU 60%, dan offered load 100 request/s selama 60 detik. Beban kemudian dinaikkan menjadi 500 request/s selama 120 detik dan dikembalikan ke 100 request/s selama 120 detik.
P3: Tampilkan data awal dan fenomena yang ditemukan.
Contoh paragraf: Dalam ilustrasi Gambar 1, p95 latency meningkat dari 40 menjadi 280 ms sesudah lonjakan. Desired replicas pertama kali berubah setelah 20 detik, sedangkan available replicas pertama kali bertambah setelah 35 detik. Selisih 15 detik tersebut menjadi fokus pengukuran lebih lanjut.
P4: Identifikasi pola atau anomali yang belum dapat dijelaskan.
Contoh paragraf: Perubahan latency tampak mendahului penambahan kapasitas. Namun, data awal belum menunjukkan apakah variasi waktu sampling, antrean request, atau proses readiness merupakan penjelasan dominan terhadap perubahan tersebut.
P5: Jelaskan bagaimana observasi awal mengarahkan RQ dan rancangan eksperimen lanjutan. Nyatakan bahwa hasil eksploratif perlu dikonfirmasi.
Contoh paragraf: Berdasarkan pola awal, eksperimen utama memvariasikan intensitas dan durasi lonjakan serta merekam timestamp keputusan dan kesiapan replica. Pengukuran diulang secara independen untuk menguji apakah pola awal konsisten pada kondisi lain.
E. Observation Framework and System Architecture (4–5 paragraf)
P1: Jelaskan kerangka penelitian dan tahapan observasi.
Contoh paragraf: Kerangka penelitian terdiri atas pemberian stimulus, pengumpulan data multiatribut, penyelarasan timestamp, ekstraksi peristiwa transisi, dan karakterisasi hasil. Setiap tahapan menghasilkan artefak yang dapat ditelusuri melalui run ID.
P2: Jelaskan stimulus atau workload serta sistem yang menerima stimulus.
Contoh paragraf: Generator workload menggunakan pola kedatangan request yang telah ditentukan agar offered load dapat dikendalikan secara independen dari response time aplikasi. Request diarahkan ke endpoint yang sama pada setiap eksperimen.
P3: Jelaskan komponen dan titik observasi input, state internal, dan output. Sertakan diagram arsitektur serta aliran data.
Contoh paragraf: Gambar 2 menunjukkan observation points pada generator workload, monitoring aplikasi, sumber metrik CPU, HPA, dan deployment. Data dari setiap titik disimpan terpisah sebelum digabungkan berdasarkan run ID dan timestamp.
P4: Jelaskan instrumentasi, sinkronisasi timestamp, sampling, dan penyimpanan dataset.
Contoh paragraf: Metrik aplikasi diagregasi dalam jendela lima detik, sedangkan perubahan state deployment dicatat melalui Kubernetes API. Semua timestamp dinormalisasi ke UTC dan diselaraskan terhadap awal perubahan workload; resolusi sumber metrik asli tetap dicatat.
P5: Jelaskan metode karakterisasi dan bagaimana hasil observasi digunakan pada tahap berikutnya.
Contoh paragraf: Data yang terkumpul digunakan untuk mengidentifikasi waktu perubahan desired replicas, penambahan available replicas, dan pemulihan latency. Distribusi nilai antar-run kemudian dibandingkan berdasarkan kondisi workload.
F. Proposed Approach (3–5 paragraf; sesuai jalur penelitian)
P1: Jelaskan ide utama characterization framework, behavioral model, atau proposed method.
Contoh paragraf: Pendekatan yang digunakan adalah characterization framework berbasis event alignment. Alih-alih mengusulkan controller baru, framework mengukur urutan dan durasi tahapan respons HPA terhadap stimulus yang terkontrol.
P2: Jelaskan reasoning yang didukung observasi awal dan literatur.
Contoh paragraf: Pengukuran berbasis rata-rata seluruh run dapat menyembunyikan lonjakan latency yang terjadi selama fase transisi. Penyelarasan terhadap peristiwa perubahan workload memungkinkan fase tersebut dibandingkan secara konsisten antar-run.
P3: Jelaskan mekanisme, tahapan, atau algoritma; gunakan pseudocode/formula jika diperlukan.
Contoh paragraf: Untuk setiap run, tetapkan t0 sebagai waktu lonjakan workload, td sebagai perubahan desired replicas pertama, ta sebagai penambahan available replicas pertama, dan tr sebagai waktu pemulihan latency. Hitung decision delay = td − t0, capacity delay = ta − td, serta recovery time = tr − t0.
P4: Jelaskan perbedaan dengan pendekatan terdahulu dan asumsi yang digunakan.
Contoh paragraf: Framework memisahkan state keputusan dan kesiapan kapasitas, bukan hanya mengukur waktu perubahan jumlah replica agregat. Analisis mengasumsikan timestamp dapat dibandingkan; ketidakpastian waktu dan kejadian yang tidak teramati dilaporkan.
P5: Untuk machine learning, jelaskan feature selection, preprocessing, training, validation, testing, dan pencegahan data leakage, termasuk pemisahan data secara temporal bila relevan.
Contoh paragraf: Contoh alternatif khusus jalur machine learning: model prediksi kebutuhan replica menggunakan riwayat RPS, CPU, dan replica sebagai feature. Data dipisahkan menurut run atau urutan waktu sebelum preprocessing; scaler dilatih hanya pada training set, dan hyperparameter dipilih menggunakan validation set terpisah. Test set hanya digunakan untuk evaluasi akhir. Paragraf ini tidak diperlukan pada studi karakterisasi HPA tanpa ML.
G. Implementation (2–3 paragraf)
P1: Jelaskan implementasi framework observasi atau metode pada sistem aktual.
Contoh paragraf: Framework diimplementasikan sebagai kumpulan script untuk menjalankan workload, mengambil metrik Prometheus, mencatat perubahan state Kubernetes, dan mengekspor data ke CSV. Setiap eksekusi menghasilkan direktori dengan run ID yang unik.
P2: Jelaskan konfigurasi, parameter, dan integrasi.
Contoh paragraf: Manifest deployment dan HPA menyimpan konfigurasi CPU request, target CPU, serta batas replica. Script eksperimen menerima parameter intensitas dan durasi workload, sehingga setiap skenario dapat dijalankan ulang tanpa perubahan manual pada kode.
P3: Jelaskan validasi instrumentasi dan implementasi sebelum eksperimen.
Contoh paragraf: Sebelum eksperimen utama, instrumentasi diuji dengan workload konstan dan perubahan replica yang diketahui. Timestamp event dibandingkan dengan log API, dan jumlah request pada generator diperiksa terhadap catatan aplikasi untuk mendeteksi kehilangan data.
4.6. Experimental Methodology
A. Experimental Objectives (1–2 paragraf)
P1: Jelaskan fenomena atau hipotesis yang akan diuji.
Contoh paragraf: Eksperimen menguji apakah intensitas dan durasi lonjakan workload berkaitan dengan lamanya fase transisi serta pelanggaran SLO. Pengukuran dilakukan pada konfigurasi HPA yang tetap agar perubahan stimulus dapat dibandingkan.
P2: Kaitkan tujuan eksperimen dengan RQ.
Contoh paragraf: Variasi intensitas dan durasi digunakan untuk menjawab RQ1; penyelarasan state controller dan aplikasi digunakan untuk RQ2; pemetaan proporsi jendela latency yang melampaui SLO digunakan untuk RQ3.
B. Experimental Environment (2–3 paragraf)
P1: Jelaskan hardware, topologi, dan kapasitas resource.
Contoh paragraf: Sebagai contoh rancangan lingkungan uji, cluster terdiri atas satu control-plane dan dua worker dengan masing-masing 4 vCPU serta 8 GiB RAM, sementara generator workload dijalankan pada host terpisah. Tabel 2 mencantumkan spesifikasi aktual dan topologi yang harus dilaporkan.
P2: Jelaskan software, versi, konfigurasi, dan monitoring.
Contoh paragraf: Lingkungan menggunakan Kubernetes, sumber metrik CPU HPA, Prometheus, dan generator HTTP. Versi setiap komponen, interval pengambilan metrik, konfigurasi scaling, dan image aplikasi dicatat dalam manifest dan Tabel 2 berdasarkan lingkungan yang benar-benar digunakan.
P3: Jelaskan karakteristik aplikasi serta workload. Sertakan tabel spesifikasi.
Contoh paragraf: Aplikasi HTTP stateless melakukan komputasi CPU untuk setiap request dengan ukuran input tetap. Generator menggunakan pola kedatangan yang dikendalikan; achieved throughput dan error rate direkam untuk membedakan permintaan yang diberikan dari permintaan yang berhasil dilayani.
C. Baseline and Experimental Variables (3–4 paragraf)
P1: Jelaskan baseline atau reference condition dan alasan pemilihannya.
Contoh paragraf: Kondisi referensi adalah HPA berbasis CPU dengan target 60%, dua replica awal, dan maksimum delapan replica. Workload konstan 100 request/s digunakan sebagai referensi steady state untuk membandingkan fase transisi.
P2: Definisikan independent variables (stimulus atau faktor yang diubah) dan dependent variables (respons yang diukur).
Contoh paragraf: Independent variables adalah intensitas lonjakan (300, 500, dan 700 request/s) serta durasinya (30, 60, dan 120 detik). Dependent variables meliputi decision delay, capacity delay, recovery time, p95 latency, dan error rate.
P3: Definisikan controlled variables dan confounding factors; jelaskan cara mengendalikan faktor pengganggu.
Contoh paragraf: CPU request, konfigurasi HPA, image, endpoint, dan kapasitas node dipertahankan tetap. Aktivitas background, image pull, dan variasi waktu sampling dicatat sebagai faktor pengganggu; image disiapkan terlebih dahulu dan run dijalankan secara terisolasi.
P4: Jelaskan fairness perbandingan, termasuk resource budget, initial state, workload, dan konfigurasi.
Contoh paragraf: Setiap kondisi dimulai dari dua replica yang siap, menerima workload dasar yang sama, dan menggunakan konfigurasi resource identik. Urutan kondisi diacak dan sistem dikembalikan ke kondisi awal sebelum run berikutnya.
D. Observation Scenarios (1–2 paragraf per skenario)
P1: Jelaskan tujuan, stimulus, variasi parameter, kondisi awal, durasi, dan fenomena yang ingin diamati.
Contoh paragraf: Skenario S2 menggunakan lonjakan dari 100 menjadi 500 request/s selama 120 detik setelah fase baseline 60 detik, kemudian beban dikembalikan ke 100 request/s selama 120 detik. Pengamatan difokuskan pada urutan perubahan CPU, desired replicas, available replicas, dan latency.
P2: Jelaskan reasoning pemilihan skenario, RQ terkait, serta perbandingan yang akan dilakukan.
Contoh paragraf: S2 dipilih karena lonjakan yang cukup panjang memungkinkan respons scaling diamati hingga fase pemulihan. Hasilnya dibandingkan dengan lonjakan 30 detik pada intensitas yang sama untuk menilai pengaruh durasi terhadap RQ1 dan RQ3.
Contoh: constant workload untuk steady state; gradually increasing workload untuk saturation; bursty workload untuk reaction delay; periodic workload untuk osilasi; extreme workload untuk failure boundary; decreasing workload untuk recovery. Pilih skenario sesuai fenomena, bukan sekadar memperbanyak skenario.
E. Evaluation Metrics (1–2 paragraf per metrik)
P1: Definisikan metrik, satuan, formula, sumber data, dan prosedur pengukuran.
Contoh paragraf: Decision delay didefinisikan sebagai selisih waktu antara awal lonjakan dan perubahan desired replicas pertama, dinyatakan dalam detik. Waktu perubahan workload diperoleh dari generator, sedangkan timestamp state diperoleh dari pencatatan Kubernetes API.
P2: Jelaskan alasan pemilihan, kaitan dengan RQ, serta keterbatasan pengukuran. Contoh: p95 latency, throughput, SLO violation rate, replica-hours, scaling decision delay, pod startup time, recovery time.
Contoh paragraf: Metrik tersebut dipilih untuk membedakan keterlambatan pengambilan keputusan dari keterlambatan penyediaan replica. Resolusi pengambilan metrik membatasi ketelitian estimasi; run tanpa perubahan desired replicas dilaporkan sebagai belum mengalami event selama jendela observasi, bukan diberi nilai nol.
F. Observation Procedure and Data Collection (3–5 paragraf)
P1: Jelaskan persiapan, kondisi awal, warm-up, dan reset.
Contoh paragraf: Sebelum setiap run, deployment dikembalikan ke dua replica siap, riwayat stabilisasi scaling ditangani melalui prosedur reset yang konsisten, dan workload dasar dijalankan selama 60 detik. Run dimulai setelah kondisi awal yang ditetapkan terpenuhi.
P2: Jelaskan urutan stimulus, durasi eksperimen, interval sampling, dan titik observasi.
Contoh paragraf: Generator memberikan lonjakan sesuai konfigurasi skenario, kemudian mengembalikan offered load ke 100 request/s. Metrik aplikasi direkam per lima detik dan event state dicatat sepanjang fase baseline, lonjakan, dan recovery.
P3: Jelaskan sinkronisasi waktu, run ID, logging, dan metadata konfigurasi.
Contoh paragraf: Seluruh log menyimpan timestamp UTC dan run ID. Metadata mencakup konfigurasi HPA, resource request, versi software, intensitas workload, durasi, serta waktu mulai dan berakhir setiap fase.
P4: Jelaskan jumlah repetisi independen, justifikasi, serta pengacakan urutan eksperimen bila diperlukan.
Contoh paragraf: Sebagai contoh rancangan, setiap kombinasi intensitas dan durasi diulang 20 kali secara independen setelah pilot study; jumlah akhir ditentukan dari variasi hasil pilot dan target ketelitian. Urutan run diacak, dan 100 sampel dalam satu run tidak dianggap 100 repetisi independen.
P5: Jelaskan validasi kualitas data, missing values, outlier, dan penyimpanan data mentah tanpa modifikasi.
Contoh paragraf: Data mentah disimpan tanpa perubahan. Pemeriksaan kualitas mencakup timestamp yang tidak berurutan, jendela metrik yang hilang, dan kegagalan generator. Run yang dikeluarkan dari analisis dicatat beserta alasan berdasarkan kriteria yang ditetapkan sebelum evaluasi.
G. Data Analysis Method (3–4 paragraf)
P1: Jelaskan metode karakterisasi temporal dan statistik, termasuk percentile dan variasi.
Contoh paragraf: Setiap time series diselaraskan terhadap t0. Median dan interquartile range dihitung untuk decision delay, capacity delay, serta recovery time antar-run, sedangkan p95 latency per jendela ditampilkan untuk menggambarkan perubahan kualitas layanan.
P2: Jelaskan metode analisis hubungan antarvariabel, time lag, atau perbandingan.
Contoh paragraf: Hubungan desired dan available replicas dianalisis melalui selisih timestamp event, sedangkan hubungan kapasitas siap dan pemulihan latency diperiksa melalui kurva temporal dan perbandingan antar-run. Korelasi diperlakukan sebagai asosiasi, bukan bukti sebab-akibat.
P3: Jelaskan cara menginvestigasi anomali, boundary, dan dugaan mekanisme; nyatakan cara menguji alternatif penjelasan.
Contoh paragraf: Batas operasional ditentukan berdasarkan kondisi pertama yang melanggar SLO yang telah didefinisikan. Dugaan pengaruh readiness diuji dalam eksperimen tambahan dengan mengubah satu parameter readiness, sementara workload dan konfigurasi lain dipertahankan tetap.
P4: Jelaskan estimasi ketidakpastian, effect size atau confidence interval bila relevan, serta bagaimana analisis menjawab RQ. Perhatikan ketergantungan antar sampel time series.
Contoh paragraf: Perbandingan dilakukan pada ringkasan setiap run independen. Interval ketidakpastian dapat diestimasi dengan bootstrap pada tingkat run, bukan dengan menganggap semua sampel time series independen. Run tanpa event pemulihan dilaporkan terpisah sebagai observasi tersensor.
4.7. Results and Discussion
A. Empirical Characterization (3–5 paragraf per skenario)
P1: Nyatakan tujuan dan kondisi eksperimen serta grafik/tabel yang dirujuk.
Contoh paragraf: Skenario S2 mengevaluasi respons sistem terhadap lonjakan dari 100 menjadi 500 request/s selama 120 detik. Gambar 3 memperlihatkan time series satu run representatif, sedangkan Tabel 3 merangkum distribusi waktu transisi dari run independen.
P2: Deskripsikan fenomena yang terlihat dan kuantifikasikan perubahan, variasi, serta ketidakpastian.
Contoh paragraf: Dalam contoh ilustratif Tabel 3, median decision delay adalah 20 detik (IQR 18–23 detik) dan median capacity delay 15 detik (IQR 12–18 detik). Pada run representatif, p95 latency per jendela meningkat dari 40 menjadi 280 ms sebelum kapasitas tambahan tersedia.
P3: Identifikasi tren, distribusi, transisi, atau anomali.
Contoh paragraf: Gambar 3 memperlihatkan tiga fase: peningkatan tekanan resource, penambahan kapasitas, dan pemulihan latency. Latency belum kembali ke kondisi awal segera setelah desired replicas berubah, tetapi menurun setelah available replicas mulai bertambah.
P4: Jelaskan dugaan mekanisme, bukti yang mendukung, dan alternatif penjelasan.
Contoh paragraf: Pola tersebut konsisten dengan dugaan bahwa keputusan scaling belum langsung menyediakan kapasitas pemrosesan tambahan. Akan tetapi, antrean request dan perubahan routing juga dapat memengaruhi latency; pengamatan ini saja tidak cukup untuk menetapkan penyebab tunggal.
P5: Jelaskan makna temuan terhadap RQ dan batas keberlakuannya.
Contoh paragraf: Untuk RQ1, hasil ilustratif menunjukkan bahwa pengukuran steady state tidak mencakup degradasi layanan selama transisi. Temuan ini hanya berlaku pada workload, aplikasi, dan konfigurasi yang diuji; konsistensinya perlu diperiksa pada kondisi lain.
B. Behavioral and Inter-Variable Analysis (2–4 paragraf)
P1: Jelaskan dinamika sistem dari waktu ke waktu, termasuk urutan perubahan atribut.
Contoh paragraf: Pada run representatif, CPU meningkat setelah stimulus, desired replicas berubah pada detik ke-20, dan available replicas bertambah pada detik ke-35. Urutan ini memperlihatkan bahwa waktu keputusan dan penyediaan kapasitas merupakan dua interval yang berbeda.
P2: Analisis minimal dua hubungan antarvariabel dengan bukti yang sesuai.
Contoh paragraf: Hubungan pertama dianalisis antara intensitas lonjakan dan puncak p95 latency; hubungan kedua antara capacity delay dan recovery time. Scatter plot antar-run digunakan untuk memperlihatkan asosiasi dan variasi, bukan untuk menyimpulkan kausalitas.
P3: Jelaskan faktor yang mungkin memengaruhi hubungan dan hasil pengujian terkontrol.
Contoh paragraf: Sebagai ilustrasi pengujian tambahan, perubahan readiness delay sebesar 10 detik diikuti peningkatan median capacity delay dari 15 menjadi 24 detik dengan konfigurasi lainnya tetap. Hasil tersebut mendukung peran readiness pada konfigurasi ini, tetapi variasi scheduling tetap perlu diperiksa.
P4: Jelaskan implikasi hubungan terhadap pemahaman sistem. Korelasi bukan bukti kausalitas.
Contoh paragraf: Pemisahan tahapan transisi membantu menjelaskan mengapa penyesuaian parameter controller saja belum tentu menghilangkan pelanggaran SLO. Jika kapasitas tambahan belum siap, perbaikan pada tahap keputusan dapat dibatasi oleh proses provisioning.
C. Anomaly and Boundary Analysis (2–3 paragraf)
P1: Identifikasi anomali atau batas operasional beserta kondisi kemunculannya.
Contoh paragraf: Dalam contoh pemetaan kondisi, SLO didefinisikan sebagai p95 latency maksimum 200 ms pada setiap jendela lima detik. Pada lonjakan 120 detik, kondisi 300 request/s tidak melanggar SLO pada run ilustratif, sedangkan kondisi 500 dan 700 request/s mengalami pelanggaran.
P2: Kuantifikasikan perubahan dan jelaskan hasil investigasi penyebab.
Contoh paragraf: Proporsi jendela lonjakan yang melanggar SLO pada contoh 500 request/s adalah 25%, sedangkan pada 700 request/s adalah 50%. Data ini menunjukkan peningkatan durasi degradasi pada kondisi yang diuji; investigasi CPU, antrean, dan replica diperlukan untuk menjelaskan mekanismenya.
P3: Jelaskan kapan temuan berlaku atau tidak berlaku dan konsekuensinya.
Contoh paragraf: Batas yang dapat dilaporkan dari grid eksperimen tersebut adalah bahwa transisi menuju pelanggaran teramati di antara 300 dan 500 request/s pada kondisi yang ditetapkan. Nilai threshold yang lebih presisi memerlukan pengujian intensitas antara kedua titik tersebut.
D. Comparative Evaluation (2–4 paragraf)
P1: Bandingkan perilaku atau hasil antar kondisi, baseline, atau metode.
Contoh paragraf: Kondisi workload konstan 100 request/s dibandingkan dengan kondisi lonjakan 500 request/s untuk membedakan steady state dan fase transisi. Perbandingan menggunakan jendela pengukuran dan konfigurasi resource yang sama.
P2: Kuantifikasikan perbedaan dan variasi hasil.
Contoh paragraf: Pada data ilustratif, puncak p95 latency per jendela meningkat dari 40 ms pada referensi menjadi 280 ms saat lonjakan, atau tujuh kali nilai referensi. Ringkasan antar-run beserta variasinya tetap diperlukan agar perbandingan tidak bertumpu pada satu run.
P3: Bahas trade-off antar metrik, misalnya latency versus resource consumption.
Contoh paragraf: Penambahan replica berpotensi memperbaiki kualitas layanan setelah transisi, tetapi meningkatkan replica-seconds yang dikonsumsi. Evaluasi kedua metrik diperlukan untuk menilai trade-off antara pemulihan latency dan penggunaan resource.
P4: Identifikasi kondisi ketika pendekatan lebih baik, setara, atau lebih buruk.
Contoh paragraf: Pada workload stabil, konfigurasi referensi dapat mempertahankan target layanan tanpa perubahan kapasitas; pada lonjakan tinggi, respons scaling memiliki keterlambatan yang dapat memicu pelanggaran SLO. Kesimpulan ini membandingkan kondisi, bukan mengklaim keunggulan metode baru.
E. Empirical Findings and Research Questions (1–2 paragraf per RQ)
P1: Jawab RQ secara eksplisit dengan merujuk pada finding, data, tabel, atau grafik.
Contoh paragraf: F1 (RQ1): pada contoh lonjakan 500 request/s selama 120 detik, median decision delay adalah 20 detik dan median capacity delay 15 detik (Tabel 3). Kenaikan latency terjadi sebelum kapasitas tambahan siap, sehingga fase transisi harus diperhitungkan dalam evaluasi HPA.
P2: Jelaskan reasoning, implikasi, dan batas jawaban. Nyatakan temuan sebagai F1, F2, F3, dan seterusnya; jangan hanya menyatakan bahwa sistem berhasil berjalan.
Contoh paragraf: F2 (RQ2): perubahan available replicas mengikuti perubahan desired replicas dan mendahului pemulihan latency pada run representatif. F3 (RQ3): pelanggaran SLO teramati pada 500 dan 700 request/s, tetapi tidak pada 300 request/s dalam ilustrasi. Laporkan konsistensi antar-run dan batas kondisi sebelum menarik kesimpulan.
F. Discussion of Research Contributions (2–3 paragraf)
P1: Jelaskan pengetahuan baru yang berhasil diperoleh.
Contoh paragraf: Temuan utama studi ilustratif ini adalah pemisahan fase keputusan scaling dan penyediaan kapasitas, serta pemetaan bagaimana kedua fase berkaitan dengan kualitas layanan. Pengetahuan tersebut lebih spesifik daripada sekadar pernyataan bahwa HPA berhasil menambah replica.
P2: Bandingkan temuan dengan penelitian terdahulu dan kaitkan kembali dengan gap.
Contoh paragraf: Jika studi [A] melaporkan waktu scaling agregat, hasil penelitian ini dapat memperluas interpretasinya dengan memisahkan interval keputusan dan kesiapan replica. Perbandingan harus menggunakan paper yang terverifikasi dan mempertimbangkan perbedaan lingkungan serta definisi metrik.
P3: Jelaskan implikasi bagi desain sistem, model, atau metode; hindari generalisasi di luar bukti.
Contoh paragraf: Karakterisasi ini dapat menjadi dasar perancangan metode autoscaling yang mempertimbangkan provisioning delay atau prediksi workload. Namun, efektivitas metode baru tidak dapat disimpulkan tanpa implementasi dan evaluasi tersendiri.
G. Threats to Validity (2–4 paragraf)
P1: Internal validity — confounding factors dan kekuatan bukti sebab-akibat.
Contoh paragraf: Waktu sampling CPU dan aktivitas background node dapat memengaruhi estimasi keterlambatan. Untuk mengurangi pengaruhnya, eksperimen menggunakan konfigurasi tetap, pencatatan timestamp, reset kondisi awal, dan pengacakan urutan run.
P2: External validity — keterbatasan generalisasi ke cluster, aplikasi, dan workload lain.
Contoh paragraf: Eksperimen dibatasi pada aplikasi stateless CPU-bound dengan satu konfigurasi cluster. Aplikasi I/O-bound, cluster dengan kapasitas berbeda, dan HPA berbasis custom metrics mungkin menghasilkan dinamika yang berbeda.
P3: Construct validity — ketepatan metrik dan instrumen pengukuran.
Contoh paragraf: Available replicas merupakan indikator kesiapan kapasitas menurut status deployment, tetapi belum tentu mencerminkan kapasitas efektif yang diterima client. Oleh karena itu, metrik state dilengkapi achieved throughput, latency, dan error rate.
P4: Conclusion validity — kecukupan data, repetisi, dan metode analisis.
Contoh paragraf: Sampel time series dalam satu run memiliki ketergantungan temporal. Analisis ketidakpastian dilakukan pada ringkasan run independen, dan jumlah run serta observasi tersensor dilaporkan agar kekuatan kesimpulan dapat dinilai.
4.8. Conclusion and Future Work (3–4 paragraf)
P1: Ringkas masalah dan pendekatan observasi.
Contoh paragraf: Penelitian ini mengkarakterisasi respons HPA berbasis CPU terhadap lonjakan workload melalui pengukuran time series yang diselaraskan dengan peristiwa scaling. Pengamatan memisahkan keputusan controller, penyediaan kapasitas, dan pemulihan kualitas layanan.
P2: Jawab research questions dengan hasil utama yang terukur.
Contoh paragraf: Dalam hasil ilustratif pada lonjakan 500 request/s selama 120 detik, median decision delay dan capacity delay masing-masing 20 dan 15 detik. Penambahan available replicas terjadi setelah keputusan controller, dan pelanggaran SLO teramati pada kondisi 500 serta 700 request/s.
P3: Jelaskan kontribusi pengetahuan yang diperoleh, kondisi keberlakuan, dan implikasinya.
Contoh paragraf: Kontribusi penelitian berupa karakterisasi fase transisi dan pemetaan kondisi pelanggaran SLO pada lingkungan uji. Temuan menunjukkan perlunya mempertimbangkan state internal controller dan kesiapan replica ketika mengevaluasi respons autoscaling, bukan hanya rata-rata latency.
P4: Jelaskan keterbatasan serta arah penelitian lanjutan. Tidak boleh memperkenalkan hasil baru.
Contoh paragraf: Hasil dibatasi pada aplikasi CPU-bound dan konfigurasi HPA yang diuji. Penelitian selanjutnya dapat memperluas variasi aplikasi, memeriksa threshold yang lebih rapat, atau mengembangkan metode scaling yang mempertimbangkan keterlambatan penyediaan kapasitas.
4.9. References and Data/Code Availability
Gunakan format sitasi jurnal; pastikan seluruh referensi benar-benar ada dan mendukung klaim. Sertakan tautan repository serta petunjuk reproduksi grafik dan tabel.
Contoh pernyataan ketersediaan artefak: Dataset mentah, manifest Kubernetes, script workload dan pengukuran, serta notebook analisis tersedia pada repository [URL repository aktual]. README menjelaskan cara menjalankan eksperimen dan menghasilkan kembali gambar serta tabel. Gunakan referensi bibliografis yang benar-benar diverifikasi sesuai template jurnal.
5. Checklist
☐ Tentukan fenomena, objek observasi, dan research gap berdasarkan literatur serta data awal.
☐ Rumuskan research questions yang dapat dijawab melalui eksperimen.
☐ Definisikan minimal lima atribut observasi beserta metrik, satuan, sumber data, dan observation points.
☐ Lakukan preliminary observation dan dokumentasikan fenomena yang ditemukan.
☐ Susun Observation Matrix: ID, objek, atribut, stimulus, fokus fenomena, metrik/satuan, observation point, metode analisis, dan RQ terkait.
☐ Susun Research Traceability Matrix: research gap, RQ, metode, observation ID, skenario, metrik, finding ID, bukti, dan kesimpulan. Lengkapi bukti setelah analisis.
☐ Rancang tiga sampai lima skenario, baseline/reference condition, kontrol variabel, dan justifikasi repetisi.
☐ Lakukan eksperimen pada sistem aktual atau emulasi dan dokumentasikan minimal tiga dimensi observasi.
☐ Simpan raw dataset, metadata, timestamp, log, script eksperimen, dan notebook analisis; pastikan grafik dapat direproduksi.
☐ Analisis minimal dua hubungan antarvariabel dan investigasi minimal satu anomali atau batas operasional sistem.
☐ Tuliskan minimal tiga empirical findings, masing-masing mencakup ID, fenomena, kondisi, bukti, kuantifikasi, penjelasan atau hipotesis, implikasi, dan keterbatasan.
☐ Lengkapi setiap grafik dengan caption, label sumbu, satuan, legenda bila diperlukan, dan identitas skenario. Jelaskan pola, besaran perubahan, dan makna hasil.
☐ Laporkan keterbatasan dan hasil negatif; pastikan klaim kausal tidak melampaui bukti.
☐ Pastikan kesimpulan menjawab seluruh RQ dan kontribusi dibedakan dari implementasi.
☐ Verifikasi minimal 15 referensi dan perbandingan minimal lima paper; ikuti template jurnal tujuan.
☐ Lengkapi repository dan README untuk reproduksi hasil. Dapatkan persetujuan dosen sebelum submit.
6. Urutan pengerjaan

* Tahap 1 — Lakukan preliminary observation. Kumpulkan definisi objek, daftar atribut, data awal, grafik fenomena, dan calon research questions.
* Tahap 2 — Lakukan kajian literatur. Kumpulkan research gap, comparison matrix minimal lima paper, research positioning, judul, dan jurnal tujuan.
* Tahap 3 — Rancang observasi dan eksperimen. Kumpulkan diagram arsitektur, observation matrix, traceability matrix, skenario, definisi metrik, prosedur, dan justifikasi repetisi.
* Tahap 4 — Jalankan eksperimen pada sistem aktual atau emulasi. Kumpulkan implementasi, konfigurasi, script, log, raw dataset, dan metadata tiap run.
* Tahap 5 — Analisis data hasil observasi. Kumpulkan notebook, grafik, analisis antarvariabel, investigasi boundary/anomaly, minimal tiga findings, serta jawaban setiap RQ.
* Tahap 6 — Tulis dan finalisasi paper. Kumpulkan naskah lengkap sesuai template jurnal, tautan repository, matriks final, bukti jurnal tujuan, dan bukti submit sesuai jadwal.

Repository minimal berisi README.md, paper/, environment/, applications/, observation/, experiments/, datasets/raw/, datasets/processed/, analysis/, dan results/. Tambahkan baseline/ serta proposed-method/ apabila relevan. README menjelaskan setup, eksekusi, pengumpulan data, dan reproduksi hasil.
