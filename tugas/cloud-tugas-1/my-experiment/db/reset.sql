-- Dijalankan sebelum setiap run: kosongkan unggahan dan delta, nolkan total.
-- Satu transaksi, supaya request yang masih tersisa tidak bisa menyelip di antara TRUNCATE dan UPDATE.
BEGIN;
TRUNCATE unggahan, delta RESTART IDENTITY;
UPDATE total SET suara_1 = 0, suara_2 = 0, suara_3 = 0, tidak_sah = 0, diperbarui_at = NULL;
COMMIT;
VACUUM (FULL, ANALYZE) total;  -- buang versi baris lama dari run sebelumnya
