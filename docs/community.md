# Community quick start | Mulai bersama komunitas

[English](#english) · [Bahasa Indonesia](#bahasa-indonesia)

## English

### Try StatCore in five minutes

1. Open the [Welch example in Studio](https://statcore-studio.vercel.app/#ttest.welch). The built-in sample is synthetic; you do not need an account, server, API key or private dataset.
2. Run both independent groups, A = [81, 85, 90, 87, 92] and B = [76, 79, 83, 80, 85], as a two-sided Welch t test with α = 0.05. Expect a mean difference of 6.4 (A minus B), p ≈ 0.03377 and a 95% confidence interval around [0.636, 12.164].
3. Use **Export → Download Request JSON** to keep the method and input together. The ordinary result JSON is not a replayable request. For the tutorial, the fixed [request file](../examples/request.json) is also available in the repository.
4. Replay through one of the SDKs or the command line. Use the same package version for comparisons, record the output provenance and check whether the analysis succeeded before interpreting.

For a teaching or Jupyter environment, open the [bilingual reproducible notebook](../examples/teaching-quickstart.ipynb). It includes an analytic-reference check, interprets the hypotheses, and demonstrates explicit missing-data handling on synthetic observations. Notebook cells make no external requests and save no data by default.

### Replay locally

For a release, choose the desired exact version from [GitHub Releases](https://github.com/wauprianto/StatCore/releases), [PyPI](https://pypi.org/project/statcore-labs/), and [npm](https://www.npmjs.com/package/@wauprianto/statcore). Confirm both packages exist at that version; do not compare an unpinned development checkout against an older release. To use a local checkout, follow [contributor setup](../CONTRIBUTING.md).

Python, from the repository root after installation:

```python
import json
from pathlib import Path
from statcore_labs import run_request

request = json.loads(Path("examples/request.json").read_text(encoding="utf-8"))
result = run_request(request)
assert result["status"] == "ok", result["error"]
assert abs(result["estimate"]["value"] - 6.4) < 1e-10
print(result.summary("en"))
print(result["provenance"])
```

TypeScript/ESM, with the package installed in the repository workspace:

```typescript
import { readFileSync } from "node:fs";
import { runRequest } from "@wauprianto/statcore";

const request = JSON.parse(readFileSync("examples/request.json", "utf8"));
const result = runRequest(request);
if (result.status !== "ok") throw Error(result.error?.code);
const difference = result.estimate?.value;
if (difference == null || !Number.isFinite(difference) || Math.abs(difference - 6.4) >= 1e-10)
  throw Error("Unexpected mean difference");
console.log(result.estimate, result.pValue, result.provenance);
```

CLI, from the root after installing Python SDK:

```sh
statcore run --input examples/request.json --format text --locale en
statcore run --input examples/request.json --format json
```

This example is not a validation claim for every dataset. The design must justify independent observations, and the t test is not a causal inference by itself. For paired samples, use a paired method rather than silently dropping the pairing. Keep the assumptions, effect size and interval with the p-value. See [methods](methods.md), [validation](validation.md) and [compatibility](compatibility.md).

### From an Indonesian CSV to the same Welch test

The [IndoDataKit research walkthrough](https://github.com/wauprianto/IndoDataKit/blob/main/docs/research.en.md) uses the same ten scores as rupiah amounts. It shows how to preserve decimal commas and group order before exporting a request. IndoDataKit 1.1.0 tests seven request types with StatCore 1.1.2 and 1.2.0. Use its documented environment to reproduce that combination separately from this SDK’s 1.2.1 examples.

### Find a first contribution

The issue tracker is the source of truth for available work. Search [open issues](https://github.com/wauprianto/StatCore/issues) and the [good first issue filter](https://github.com/wauprianto/StatCore/labels/good%20first%20issue). An empty list simply means no task has been labeled yet. Propose a small task with its acceptance criteria if no issue fits. These are **suggested starter tasks**, not claims of open issues or promised assignments.

| Suggested task | Acceptance criteria |
| --- | --- |
| Add a translated worked example | English and Indonesian explanations of the same synthetic request; method and assumptions stated; numeric output reproducible in both SDKs. |
| Add a numerical regression case | Provide a minimal synthetic request, an independent analytic or reference-software result, tolerance with reasoning, and a failing test that passes after a justified fix. Focus on one method. |
| Improve Studio accessibility | Reproduce with one built-in example and record device, browser, viewport and keyboard/focus steps. Demonstrate the corrected accessible name, reading order or focus behavior and preserve the existing mouse/touch flow. |

1. Comment on an existing issue or propose a focused [new issue](https://github.com/wauprianto/StatCore/issues/new/choose) before investing in larger work.
2. Follow the [contribution guide](../CONTRIBUTING.md). Make changes in a fork or topic branch; keep unrelated changes out.
3. Run affected tests and include reproducible evidence and limitations in the pull request. Work is reviewed on its evidence, not on who proposed or sponsored it.

Use [private reporting](../SECURITY.md) for security issues. Never attach credentials, private observations, screenshots containing personal data, or exports that could identify participants. Find scientific credit in [CITATION.cff](../CITATION.cff); support is voluntary through [GitHub Sponsors](https://github.com/sponsors/wauprianto).

---

## Bahasa Indonesia

### Coba StatCore dalam lima menit

1. Buka [contoh Welch di Studio](https://statcore-studio.vercel.app/#ttest.welch). Contoh ini sintetis; tidak memerlukan akun, server, API key atau data pribadi.
2. Jalankan kelompok independen A = [81, 85, 90, 87, 92] dan B = [76, 79, 83, 80, 85] dengan uji t Welch dua arah pada α = 0,05. Hasil yang diharapkan: selisih rata-rata 6,4 (A dikurangi B), nilai p ≈ 0,03377, interval kepercayaan 95% sekitar [0,636; 12,164].
3. Pilih **Export → Download Request JSON** untuk menyimpan metode dan input. JSON hasil biasa tidak dapat dijalankan ulang sebagai request. Untuk latihan ini tersedia pula [berkas request tetap](../examples/request.json) di repositori.
4. Jalankan ulang melalui SDK atau CLI. Gunakan versi paket yang sama saat membandingkan hasil, catat provenance keluaran dan periksa status sukses sebelum interpretasi.

Buka [notebook latihan bilingual](../examples/teaching-quickstart.ipynb) untuk Jupyter. Notebook memuat perbandingan referensi analitik, interpretasi hipotesis, dan contoh penanganan data hilang pada data sintetis. Sel notebook tidak mengakses layanan eksternal atau menyimpan data secara bawaan.

### Jalankan ulang secara lokal

Pilih versi rilis yang sama dari [GitHub Releases](https://github.com/wauprianto/StatCore/releases), [PyPI](https://pypi.org/project/statcore-labs/), dan [npm](https://www.npmjs.com/package/@wauprianto/statcore). Pastikan kedua paket sudah terbit pada versi tersebut. Untuk checkout lokal, ikuti [panduan kontribusi](../CONTRIBUTING.md).

Contoh kode Python dan TypeScript ada pada bagian [Replay locally](#replay-locally) di atas. Dari direktori utama repositori, setelah SDK Python terpasang:

```sh
statcore run --input examples/request.json --format text --locale id
statcore run --input examples/request.json --format json
```

Hasil ini bukan bukti validasi untuk seluruh dataset. Asumsi independensi observasi harus ditopang oleh desain penelitian. Uji t saja tidak membuktikan hubungan sebab akibat. Untuk sampel berpasangan, gunakan metode berpasangan dan pertahankan urutan pasangan. Lihat [metode](methods.md), [validasi](validation.md) dan [kompatibilitas](compatibility.md).

### Dari CSV rupiah ke uji Welch

[Panduan riset IndoDataKit](https://github.com/wauprianto/IndoDataKit/blob/main/docs/research.id.md) memakai sepuluh nilai yang sama dalam format rupiah. Periksa pemisah desimal dan urutan kelompok sebelum mengekspor masukan. IndoDataKit 1.1.0 menguji tujuh bentuk masukan dengan StatCore 1.1.2 dan 1.2.0. Gunakan lingkungan terpisah untuk mengulang kombinasi tersebut.

### Kontribusi pertama

Cari [issue terbuka](https://github.com/wauprianto/StatCore/issues) atau [filter good first issue](https://github.com/wauprianto/StatCore/labels/good%20first%20issue). Jika kosong, berarti belum ada tugas yang diberi label itu. Tiga **usulan tugas pemula** berikut dapat diajukan sebagai issue baru; belum tentu sudah dipublikasikan.

| Usulan | Kriteria selesai |
| --- | --- |
| Contoh analisis bilingual | Jelaskan data sintetis, metode, asumsi, dan hasil dalam bahasa Indonesia/Inggris; hasil numerik dapat dijalankan ulang di kedua SDK. |
| Kasus regresi numerik | Buat request sintetis minimal, hasil referensi independen, toleransi beralasan, dan tes regresi yang lulus setelah perbaikan yang tepat. Fokus satu metode. |
| Aksesibilitas Studio | Gunakan contoh bawaan dan catat perangkat, peramban, viewport serta langkah keyboard/focus. Buktikan peningkatan nama aksesibel, urutan baca atau fokus tanpa merusak interaksi mouse/touch. |

1. Diskusikan issue terkait atau ajukan [issue baru](https://github.com/wauprianto/StatCore/issues/new/choose) sebelum perubahan besar.
2. Ikuti [panduan kontribusi](../CONTRIBUTING.md), gunakan fork atau branch lokal dan batasi perubahan pada satu fokus.
3. Jalankan tes terkait, sertakan bukti yang dapat diulang dan batasannya pada pull request. Penilaian dilakukan berdasarkan bukti, bukan pendanaan.

Laporkan masalah keamanan secara [privat](../SECURITY.md). Jangan sertakan kredensial, data observasi pribadi, tangkapan layar sensitif, atau ekspor yang dapat mengidentifikasi peserta. Cara sitasi ada pada [CITATION.cff](../CITATION.cff). Dukungan melalui [GitHub Sponsors](https://github.com/sponsors/wauprianto) bersifat sukarela.
