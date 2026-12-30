# Membandingkan dua kelompok dengan Welch

Gunakan data sintetis pada contoh. Dari direktori utama, jalankan perintah berikut setelah memastikan versi 1.1.0 tersedia di PyPI dan instalasi SDK melalui `python -m pip install statcore-labs==1.1.0` dalam lingkungan virtual.

    statcore test welch --input examples/welch.json --alpha 0.05 --format text --locale id

Kelompok A dan B masing-masing memiliki lima observasi. Pertanyaan penelitiannya adalah apakah rata-rata kedua populasi berbeda. H0 menyatakan μA = μB dan H1 menyatakan μA ≠ μB. Tentukan α sebelum melihat data.

Rata-rata A sebesar 87 dan B sebesar 80,6. Estimasi selisih A − B adalah 6,4. Galat baku sekitar 2,482 menghasilkan t sekitar 2,579 dengan derajat bebas 7,688. Nilai p sebesar 0,03377 lebih kecil dari 0,05 sehingga H0 ditolak. Interval kepercayaan 95% untuk selisih rata-rata sekitar [0,636, 12,164].

Hasil ini bergantung pada asumsi sampel independen dan bentuk distribusi yang memadai untuk sampel kecil. Rentang interval masih lebar. Periksa desain studi dan makna praktis 6,4 satuan sebelum menyimpulkan manfaat. Jika observasi berasal dari orang yang sama pada dua waktu, gunakan ttest.paired dan pertahankan urutan pasangan.

Untuk membaca CSV dengan kolom value, jalankan perintah berikut. Kolom kosong hanya dihapus bila opsi omit dipilih secara eksplisit.

    statcore describe --csv examples/sample.csv --column value --nan-policy omit --format json

## Mengulang hasil dari Studio

1. Buka [contoh Welch](https://statcore-studio.vercel.app/#ttest.welch) dan pilih **Export → Download Request JSON**. Berkas ini memuat data masukan. Simpan secara privat.
2. Jalankan `statcore run --input statcore-ttest.welch.request.json --format text --locale id` setelah memasang SDK Python dari PyPI.
3. Bandingkan estimasi dan interval dengan hasil di Studio. Periksa juga jumlah observasi, arah pengujian dan tingkat signifikansi. Versi SDK di bagian provenance berbeda menurut bahasa.

Tanpa mengunduh berkas, gunakan `examples/request.json` dalam repositori. Pilihan **Download JSON** menyimpan hasil analisis. Untuk menjalankan ulang, pilih **Download Request JSON**.
