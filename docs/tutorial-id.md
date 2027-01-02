# Membandingkan dua kelompok dengan Welch

**Status versi:** rilis SDK publik stabil adalah [1.2.3](releases/v1.2.3.md). Cocokkan `provenance.sdk` saat membandingkan hasil dan gunakan [DOI versi 1.2.3](https://doi.org/10.5281/zenodo.25894081) untuk hasil versi ini.

Gunakan Python 3.11–3.14 dalam lingkungan virtual. Instal [StatCore 1.2.3 dari PyPI](https://pypi.org/project/statcore-labs/1.2.3/) dengan `python -m pip install statcore-labs==1.2.3`. Untuk perintah di bawah, buka direktori utama [kode sumber v1.2.3](https://github.com/wauprianto/StatCore/tree/v1.2.3) yang memuat [data sintetis](../examples/welch.json).

    statcore test welch --input examples/welch.json --alpha 0.05 --format text --locale id

Kelompok A dan B masing-masing memiliki lima observasi. Pertanyaan penelitiannya adalah apakah rata-rata kedua populasi berbeda. H0 menyatakan μA = μB dan H1 menyatakan μA ≠ μB. Tentukan α sebelum melihat data.

Rata-rata A sebesar 87 dan B sebesar 80,6. Estimasi selisih A − B adalah 6,4. Galat baku sekitar 2,482 menghasilkan t sekitar 2,579 dengan derajat bebas 7,688. Nilai p sebesar 0,03377 lebih kecil dari 0,05 sehingga H0 ditolak. Interval kepercayaan 95% untuk selisih rata-rata sekitar [0,636, 12,164].

Hasil ini bergantung pada asumsi sampel independen dan bentuk distribusi yang memadai untuk sampel kecil. Rentang interval masih lebar. Periksa desain studi dan makna praktis 6,4 satuan sebelum menyimpulkan manfaat. Jika observasi berasal dari orang yang sama pada dua waktu, gunakan ttest.paired dan pertahankan urutan pasangan.

Untuk membaca CSV dengan kolom value, jalankan perintah berikut. Kolom kosong hanya dihapus bila opsi omit dipilih secara eksplisit.

    statcore describe --csv examples/sample.csv --column value --nan-policy omit --format json

## Mengulang hasil dari Studio

1. Buka [contoh Welch](https://statcore-studio.vercel.app/#ttest.welch) dan pilih **Export → Download Request JSON**. Berkas ini memuat data masukan. Simpan secara privat.
2. Jalankan `statcore run --input statcore-ttest.welch.request.json --format text --locale id` setelah memasang SDK Python dari PyPI.
3. Bandingkan estimasi dan interval dengan hasil di Studio. Periksa juga jumlah observasi, arah pengujian dan tingkat signifikansi. Cocokkan versi pada `provenance.sdk`. Informasi pustaka perhitungan bisa berbeda antara Python dan TypeScript.

Tanpa mengunduh berkas, gunakan `examples/request.json` dalam repositori. Pilihan **Download JSON** menyimpan hasil analisis. Untuk menjalankan ulang, pilih **Download Request JSON**.

## Mengutip StatCore

Untuk hasil dari versi **1.2.3**, gunakan DOI [10.5281/zenodo.25894081](https://doi.org/10.5281/zenodo.25894081). Hasil dari 1.2.1 tetap merujuk [DOI versi 1.2.1](https://doi.org/10.5281/zenodo.25890500); [DOI seluruh versi](https://doi.org/10.5281/zenodo.25890499) dapat dipakai untuk proyek secara umum. Simpan berkas permintaan, hasil, nama dan versi SDK. Lihat [format sitasi](../CITATION.cff) dan [verifikasi arsip](zenodo.md).

## Perubahan pada 1.2.1

Jika Anda menggunakan regresi probit di TypeScript atau Studio, jalankan ulang model yang hampir memisahkan dua kelompok respons dengan sempurna. [Perbaikan 1.2.1](releases/v1.2.1.md) mempertahankan residual devians yang sangat kecil. Periksa konvergensi model dan peringatan sebelum menafsirkan hasil.

## Metode yang diperkenalkan pada 1.2.0

- `rank.mannwhitney_exact`: uji dua kelompok independen dengan distribusi permutasi kondisional, termasuk nilai sama (ties).
- `rank.wilcoxon_exact`: uji peringkat bertanda berpasangan; selisih nol diabaikan. Asumsi simetri selisih tetap perlu ditinjau.
- `ci.median_exact`: interval median nonparametrik dari statistik urutan; aplikasi melaporkan cakupan aktual berdasarkan model kontinu, bukan hanya cakupan nominal.
- `ci.proportion_exact`: interval proporsi binomial Clopper–Pearson, termasuk nol atau seluruh keberhasilan.
- `regression.probit`: untuk respons biner (0/1); `regression.poisson`: untuk respons cacah nonnegatif. Periksa konvergensi, asumsi independensi, dispersion Poisson, dan keterbatasan pendekatan Wald.

Contoh sintetis: `analyze("rank.mannwhitney_exact", group_a=[1,2,2], group_b=[2,3])` menghasilkan U=1, p=0,6. Hasil tersebut bukan bukti bahwa kedua distribusi identik. Jangan mengganti metode secara otomatis; pilih berdasarkan desain penelitian.
