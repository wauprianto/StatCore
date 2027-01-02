# Support StatCore

[GitHub Sponsors · @wauprianto](https://github.com/sponsors/wauprianto) · [Bahasa Indonesia](#bahasa-indonesia) · [Roadmap](docs/roadmap.md)

A student can run a test in [Studio](https://statcore-studio.vercel.app/#ttest.welch), send a synthetic request to a classmate and check the answer in another programming language. Maintaining that path takes work across the statistical methods, browser interface, documentation and packages.

## What would a contribution help maintain?

| Priority | Work to support | Inspect an example |
| --- | --- | --- |
| Numerical reliability | Derive independent expected results for edge cases and add regression tests for both SDKs. | [Small probit residuals in 1.2.1](docs/releases/v1.2.1.md) · [Reference fixtures](tests/fixtures/reference.json) |
| Reproducible research | Keep requests portable and publish examples that explain missing values, assumptions and limitations. | [Palmer Penguins analysis](docs/research-case-study.md) · [R reference](examples/research-penguins-reference.R) |
| Accessible teaching | Maintain keyboard navigation, check multiple browser engines and explain the same analysis in English and Indonesian. | [Browser checks](docs/studio.md#reproduce-verification) · [Bilingual notebook](examples/teaching-quickstart.ipynb) |

Follow completed work in the [changelog](CHANGELOG.md), [merged pull requests](https://github.com/wauprianto/StatCore/pulls?q=is%3Apr+is%3Amerged) and [release checks](docs/releases/v1.2.1.md). The [roadmap](docs/roadmap.md) lists priorities that may change with evidence and contributor availability.

**[Sponsor the maintainer](https://github.com/sponsors/wauprianto)** if these tools help you teach, build or check an analysis. The same profile also features [IndoDataKit](https://github.com/wauprianto/IndoDataKit). Contributions are voluntary. The code remains MIT licensed, recognition is opt-in and the [review criteria](GOVERNANCE.md) apply equally to everyone. Funding gives no special access to data, private software, review decisions or guaranteed support.

## Other ways to help

- [Report a numerical discrepancy](https://github.com/wauprianto/StatCore/issues/new/choose) with a small synthetic input, software versions, expected answer, independent reference and tolerance.
- Review a [worked example](docs/community.md), suggest a clearer translation or [contribute a test](CONTRIBUTING.md).
- [Cite the exact version](CITATION.cff) you used. Report sensitive concerns [privately](SECURITY.md).

## Bahasa Indonesia

Saat mahasiswa menjalankan uji Welch di peramban, dosen bisa memeriksa hasil yang sama lewat Python. [Contoh dua kelompok](docs/tutorial-id.md) menunjukkan cara memeriksa urutan kelompok, interval kepercayaan, dan asumsi di balik nilai p.

[Dukung Prian melalui GitHub Sponsors](https://github.com/sponsors/wauprianto) untuk membantu pemeliharaan pengujian numerik, aksesibilitas Studio, dan materi belajar dua bahasa. Lihat [perbaikan yang sudah dirilis](CHANGELOG.md) dan [prioritas pengembangan](docs/roadmap.md). Pendanaan bersifat sukarela. Penilaian ilmiah tetap independen dan dukungan tidak memberi akses ke data pribadi atau jaminan layanan.

Anda juga dapat [meninjau terjemahan atau mengirim contoh sintetis](docs/community.md#bahasa-indonesia). Untuk masalah keamanan, gunakan [jalur privat](SECURITY.md).
