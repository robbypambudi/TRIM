-- Skema + data wilayah fiktif untuk rekap-suara. Dijalankan oleh scripts/setup.sh.
-- PostgreSQL memakai emptyDir: bila pod postgres dibuat ulang, jalankan setup.sh lagi.
DROP TABLE IF EXISTS unggahan, delta, total, wilayah, pengaturan;

CREATE TABLE wilayah (
  id       int PRIMARY KEY,
  tingkat  smallint NOT NULL,   -- 1 nasional, 2 provinsi, 3 kabupaten, 4 kecamatan, 5 kelurahan, 6 TPS
  induk_id int,
  nama     text NOT NULL,
  dpt      int,                 -- hanya TPS
  leluhur  int[]                -- hanya TPS: [kelurahan, kecamatan, kabupaten, provinsi, nasional]
);
-- id diberikan dari atas ke bawah, jadi urutan id menurun = urutan kunci kelurahan -> nasional.
INSERT INTO wilayah VALUES (1, 1, NULL, 'Nasional', NULL, NULL);
INSERT INTO wilayah SELECT 1 + i,    2, 1,                  'Provinsi '  || i, NULL, NULL FROM generate_series(1, 10) i;
INSERT INTO wilayah SELECT 11 + i,   3, 2 + (i - 1) / 5,    'Kabupaten ' || i, NULL, NULL FROM generate_series(1, 50) i;
INSERT INTO wilayah SELECT 61 + i,   4, 12 + (i - 1) / 4,   'Kecamatan ' || i, NULL, NULL FROM generate_series(1, 200) i;
INSERT INTO wilayah SELECT 261 + i,  5, 62 + (i - 1) / 5,   'Kelurahan ' || i, NULL, NULL FROM generate_series(1, 1000) i;
INSERT INTO wilayah SELECT 1261 + i, 6, 262 + (i - 1) / 10, 'TPS ' || i, 200 + (i * 37) % 101, NULL FROM generate_series(1, 10000) i;
UPDATE wilayah t SET leluhur = ARRAY[kel.id, kec.id, kab.id, prov.id, 1]
FROM wilayah kel, wilayah kec, wilayah kab, wilayah prov
WHERE t.tingkat = 6 AND kel.id = t.induk_id AND kec.id = kel.induk_id AND kab.id = kec.induk_id AND prov.id = kab.induk_id;

CREATE TABLE unggahan (
  id bigserial PRIMARY KEY, tps_id int NOT NULL,
  suara_1 int NOT NULL, suara_2 int NOT NULL, suara_3 int NOT NULL, tidak_sah int NOT NULL,
  diterima_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE delta (
  id bigserial PRIMARY KEY, tps_id int NOT NULL,
  suara_1 int NOT NULL, suara_2 int NOT NULL, suara_3 int NOT NULL, tidak_sah int NOT NULL,
  diterima_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE total (
  wilayah_id int PRIMARY KEY,
  suara_1 bigint NOT NULL DEFAULT 0, suara_2 bigint NOT NULL DEFAULT 0,
  suara_3 bigint NOT NULL DEFAULT 0, tidak_sah bigint NOT NULL DEFAULT 0,
  diperbarui_at timestamptz
);
INSERT INTO total (wilayah_id) SELECT id FROM wilayah WHERE tingkat <= 5;

CREATE TABLE pengaturan (kunci text PRIMARY KEY, nilai text NOT NULL);
INSERT INTO pengaturan VALUES ('mode', 'A1');
ANALYZE;
