-- Cek konsistensi: total nasional (A1/A3) atau jumlah provinsi (A2) harus sama dengan jumlah unggahan.
SELECT (SELECT sum(suara_1 + suara_2 + suara_3 + tidak_sah) FROM unggahan)              AS suara_unggahan,
       (SELECT suara_1 + suara_2 + suara_3 + tidak_sah FROM total WHERE wilayah_id = 1)  AS total_nasional,
       (SELECT sum(t.suara_1 + t.suara_2 + t.suara_3 + t.tidak_sah) FROM total t
          JOIN wilayah w ON w.id = t.wilayah_id WHERE w.tingkat = 2)                    AS jumlah_provinsi,
       (SELECT count(*) FROM delta)                                                     AS delta_tertunda;
