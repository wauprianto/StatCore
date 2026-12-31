import type { Params, Result } from "@wauprianto/statcore";
import { explain, fmt } from "./catalog";

export function interpretResearch(r: Result): { en: string; id: string } {
  if (r.status !== "ok")
    return {
      en: "No valid analysis was produced. Resolve the reported error before interpreting.",
      id: "Analisis tidak valid. Perbaiki galat yang dilaporkan sebelum menginterpretasikan hasil.",
    };
  const p =
    r.pValue === null
      ? ""
      : " (p = " + fmt(r.pValue) + ", α = " + fmt(r.alpha) + ").";
  const decision = r.decision === "reject";
  const enDecision = decision
    ? "Evidence against H₀ at the selected significance level"
    : "Insufficient evidence to reject H₀ at the selected significance level";
  const idDecision = decision
    ? "Terdapat bukti untuk menolak H₀ pada taraf signifikansi terpilih"
    : "Bukti belum cukup untuk menolak H₀ pada taraf signifikansi terpilih";
  const contextual: Record<string, [string, string]> = {
    "bayes.beta_binomial": [
      "The credible interval describes posterior uncertainty conditional on the prior and observed data, not a frequentist confidence interval.",
      "Interval kredibel menggambarkan ketidakpastian posterior yang bersyarat pada prior dan data teramati, bukan interval kepercayaan frequentist.",
    ],
    "bootstrap.mean": [
      "The percentile bootstrap estimates sampling uncertainty under independent observations. Reuse the seed and repetitions; small or skewed samples may be unreliable.",
      "Bootstrap persentil mengestimasi ketidakpastian sampling dengan asumsi observasi independen. Gunakan kembali seed dan jumlah pengulangan yang sama; sampel kecil atau menceng dapat kurang andal.",
    ],
    "adjust.pvalues": [
      "Interpret adjusted p-values over the full testing family, according to the selected correction.",
      "Tafsirkan p-value terkoreksi untuk seluruh keluarga pengujian sesuai metode koreksi terpilih.",
    ],
    "diagnostics.normality": [
      "The normality test is sensitive to sample size. Failure to reject is not proof of normality; inspect the distribution and study design.",
      "Uji normalitas sensitif terhadap ukuran sampel. Gagal menolak H₀ bukan bukti distribusi normal; periksa distribusi dan rancangan studi.",
    ],
    "diagnostics.levene": [
      "Check group variances and study design. Failure to reject is not proof of equal variances; Welch methods can be preferable when variances differ.",
      "Periksa varians kelompok dan rancangan studi. Gagal menolak H₀ bukan bukti varians sama; metode Welch dapat dipilih ketika varians berbeda.",
    ],
    "diagnostics.outliers": [
      "Flagged observations are candidates for investigation, not inherently invalid data. Review context before considering exclusion.",
      "Observasi yang ditandai perlu ditinjau, bukan otomatis data tidak valid. Periksa konteks sebelum mempertimbangkan penghapusan.",
    ],
    "diagnostics.vif": [
      "VIF describes linear dependence among predictors. High values can inflate coefficient uncertainty; thresholds are heuristic, not automatic exclusion rules.",
      "VIF menggambarkan ketergantungan linear antarprediktor. Nilai tinggi dapat meningkatkan ketidakpastian koefisien; ambang hanyalah panduan, bukan aturan penghapusan.",
    ],
    spearman: [
      "Spearman measures monotonic association, not causation. Ties, sample size and dependence between observations can affect inference.",
      "Spearman mengukur hubungan monoton, bukan sebab-akibat. Nilai seri, ukuran sampel, dan ketergantungan antarobservasi dapat memengaruhi inferensi.",
    ],
    "effect.hedges_g": [
      "Hedges’ g is a standardized difference in means with small-sample correction. Interpret magnitude and direction with domain context; this estimate alone is not a significance test.",
      "Hedges’ g merupakan selisih rerata terstandarisasi dengan koreksi sampel kecil. Tafsirkan besar dan arah berdasarkan konteks; estimasi ini bukan uji signifikansi.",
    ],
    "anova.posthoc_welch": [
      "Review each adjusted p-value and its pairwise mean difference. Account for the family of comparisons; significant differences do not establish causation.",
      "Tinjau p-value terkoreksi dan selisih rerata setiap pasangan. Pertimbangkan keluarga perbandingan; perbedaan signifikan tidak membuktikan sebab-akibat.",
    ],
    "regression.probit": [
      "Probit coefficients describe a latent normal index, not odds ratios or marginal probability changes. Model-based Wald intervals and the overall likelihood-ratio test are approximate. Examine study design, separation, convergence and in-sample diagnostics; the fitted probabilities are not independently validated predictions.",
      "Koefisien probit menggambarkan indeks normal laten, bukan rasio odds atau perubahan probabilitas marginal. Interval Wald berbasis model dan uji rasio likelihood bersifat pendekatan. Tinjau rancangan studi, separasi, konvergensi, dan diagnostik dalam sampel; probabilitas taksiran bukan prediksi yang telah divalidasi secara independen.",
    ],
    "regression.poisson": [
      "Poisson coefficients use the log expected count scale; exponentiating a coefficient describes the expected-count ratio with other predictors fixed. Check conditional mean–variance equality, overdispersion and dependence. Model-based intervals are approximate; unequal exposure offsets and robust covariance are not supported.",
      "Koefisien Poisson berada pada skala log cacah harapan; eksponensial koefisien menyatakan rasio cacah harapan ketika prediktor lain tetap. Periksa kesamaan rerata–varians bersyarat, dispersi berlebih, dan ketergantungan. Interval berbasis model bersifat pendekatan; offset paparan yang berbeda dan kovarians robust belum didukung.",
    ],
    "rank.mannwhitney_exact": [
      "The exact Mann–Whitney null distribution conditions on pooled midranks; ties are retained and the two-sided p-value is twice the smaller inclusive tail, capped at one. Interpret differences in distributions under exchangeability, not necessarily a median shift.",
      "Distribusi nol eksak Mann–Whitney dikondisikan pada midrank gabungan; nilai seri dipertahankan dan p dua sisi adalah dua kali peluang ekor inklusif yang lebih kecil, maksimum satu. Tafsirkan perbedaan distribusi dengan asumsi keterpertukaran, bukan selalu pergeseran median.",
    ],
    "rank.wilcoxon_exact": [
      "Exact inference conditions on absolute nonzero midranks under sign symmetry; zeros are omitted and ties are retained. Verify pairing, independence and symmetry of differences. Non-rejection does not establish equivalence.",
      "Inferensi eksak dikondisikan pada midrank absolut tak nol dengan asumsi simetri tanda; selisih nol dihilangkan dan nilai seri dipertahankan. Periksa pasangan, independensi, serta simetri selisih. Gagal menolak H₀ bukan bukti ekuivalensi.",
    ],
    "ci.median_exact": [
      "The exact order-statistic interval estimates a population median from independent observations. Discrete binomial coverage is at least the nominal level under the stated assumptions; the observed limits are not a Bayesian probability statement about the parameter.",
      "Interval statistik urutan eksak mengestimasi median populasi dari observasi independen. Cakupan binomial diskret setidaknya sebesar tingkat nominal berdasarkan asumsi yang dinyatakan; batas teramati bukan pernyataan probabilitas Bayesian terhadap parameter.",
    ],
    "ci.proportion_exact": [
      "The two-sided Clopper–Pearson interval estimates a common success probability from independent Bernoulli trials. Exact binomial coverage is generally conservative; interpret it as a frequentist confidence interval, not a posterior probability.",
      "Interval Clopper–Pearson dua sisi mengestimasi probabilitas sukses yang sama dari percobaan Bernoulli independen. Cakupan binomial eksak umumnya konservatif; tafsirkan sebagai interval kepercayaan frequentist, bukan probabilitas posterior.",
    ],
    "regression.linear_hc3": [
      "HC3 adjusts estimated coefficient uncertainty for heteroskedasticity; it does not correct model misspecification, dependence, influential observations or confounding.",
      "HC3 mengoreksi estimasi ketidakpastian koefisien untuk heteroskedastisitas; bukan solusi salah spesifikasi model, ketergantungan, observasi berpengaruh atau perancu.",
    ],
  };
  const note = contextual[r.method];
  const isTest = r.pValue !== null && r.decision !== "not_applicable";
  const estimates = r.estimate
    ? r.estimate.estimand + " = " + fmt(r.estimate.value) + ". "
    : "";
  let diagnosticEN = "";
  let diagnosticID = "";
  if (
    r.method === "ci.median_exact" &&
    typeof r.details.attainedCoverage === "number"
  ) {
    diagnosticEN =
      "Exact binomial coverage ≥ " +
      fmt(r.details.attainedCoverage * 100) +
      "%. ";
    diagnosticID =
      "Cakupan binomial eksak ≥ " +
      fmt(r.details.attainedCoverage * 100) +
      "%. ";
  } else if (r.method === "diagnostics.outliers") {
    diagnosticEN = "Flagged observations: " + fmt(r.details.count) + ". ";
    diagnosticID = "Observasi yang ditandai: " + fmt(r.details.count) + ". ";
  } else if (r.method === "diagnostics.vif") {
    diagnosticEN = "Maximum VIF: " + fmt(r.details.maxVif) + ". ";
    diagnosticID = "VIF maksimum: " + fmt(r.details.maxVif) + ". ";
  } else if (
    r.method === "anova.posthoc_welch" &&
    Array.isArray(r.details.pairwise)
  ) {
    const rejected = r.details.pairwise.filter(
      (x) => x && typeof x === "object" && x.reject === true,
    ).length;
    diagnosticEN =
      rejected +
      " of " +
      r.details.pairwise.length +
      " pairs reject H₀ after Holm adjustment at α = " +
      fmt(r.alpha) +
      ". ";
    diagnosticID =
      rejected +
      " dari " +
      r.details.pairwise.length +
      " pasangan menolak H₀ setelah koreksi Holm pada α = " +
      fmt(r.alpha) +
      ". ";
  }
  if (note)
    return {
      en:
        (isTest ? enDecision + p + " " + estimates : estimates) +
        diagnosticEN +
        note[0],
      id:
        (isTest ? idDecision + p + " " + estimates : estimates) +
        diagnosticID +
        note[1],
    };
  return {
    en: explain(r) ?? "Review the numerical results and method assumptions.",
    id:
      (isTest ? idDecision + p + " " : estimates) +
      "Tinjau hasil numerik, asumsi metode, dan konteks penelitian. Hasil statistik tidak otomatis membuktikan kausalitas atau kepentingan praktis.",
  };
}

const literal = (value: string): string =>
  value
    .replaceAll("\r", " ")
    .replaceAll("\n", " ")
    .replace(/[\\|`*_<>\[\]]/g, "\\$&");
const fenced = (value: unknown) =>
  "\x60\x60\x60json\n" + JSON.stringify(value, null, 2) + "\n\x60\x60\x60";

export function researchReport(r: Result, params: Params): string {
  const i = interpretResearch(r);
  const rows: [string, unknown][] = [
    ["Method", r.method],
    ["Status", r.status],
    ["Statistic", r.statistic],
    ["Degrees of freedom", r.df],
    ["p-value", r.pValue],
    ["Alpha", r.alpha],
    ["Decision", r.decision],
    ["Attained binomial coverage", r.details.attainedCoverage],
    ["Exact null allocations", r.details.permutations],
    ["Tied observations", r.details.tiedObservations],
    ["Zero differences omitted", r.details.zerosOmitted],
    [
      "Pearson dispersion",
      r.method === "regression.poisson" ? r.details.dispersion : null,
    ],
    [
      "Brier score (in-sample)",
      r.method === "regression.probit" ? r.details.brierScore : null,
    ],
    [
      "Estimate",
      r.estimate
        ? r.estimate.estimand +
          ": " +
          fmt(r.estimate.value) +
          " (" +
          r.estimate.unit +
          ")"
        : null,
    ],
    [
      "Interval",
      r.confidenceInterval
        ? r.confidenceInterval.estimand +
          ": " +
          fmt(r.confidenceInterval.level * 100) +
          "% [" +
          (r.confidenceInterval.low === null
            ? "−∞"
            : fmt(r.confidenceInterval.low)) +
          ", " +
          (r.confidenceInterval.high === null
            ? "+∞"
            : fmt(r.confidenceInterval.high)) +
          "] (" +
          r.confidenceInterval.method +
          ")"
        : null,
    ],
    [
      "Effect size",
      r.effectSize ? r.effectSize.name + ": " + fmt(r.effectSize.value) : null,
    ],
  ];
  const list = (record: Record<string, string>) =>
    Object.entries(record)
      .map(([k, v]) => "- " + literal(k) + ": " + literal(v))
      .join("\n") || "- None supplied; inspect method documentation.";
  const detailTables: string[] = [];
  const detailed = (
    title: string,
    source: unknown,
    columns: [string, string][],
  ) => {
    if (!Array.isArray(source) || !source.length) return;
    detailTables.push(
      "## " +
        title +
        "\n\n| " +
        columns.map(([, label]) => label).join(" | ") +
        " |\n|" +
        columns.map(() => "---").join("|") +
        "|\n" +
        source
          .map(
            (row: Params) =>
              "| " +
              columns
                .map(([key]) =>
                  literal(
                    typeof row[key] === "boolean"
                      ? row[key]
                        ? "Yes"
                        : "No"
                      : fmt(row[key]),
                  ),
                )
                .join(" | ") +
              " |",
          )
          .join("\n"),
    );
  };
  detailed("Pairwise comparisons", r.details.pairwise, [
    ["group1", "Group 1"],
    ["group2", "Group 2"],
    ["diff", "Difference"],
    ["adjustedPValue", "Adjusted p"],
    ["reject", "Reject H₀"],
  ]);
  detailed("Predictor diagnostics", r.details.predictors, [
    ["term", "Predictor"],
    ["vif", "VIF"],
    ["tolerance", "Tolerance"],
  ]);
  detailed("Model coefficients", r.details.coefficients, [
    ["term", "Term"],
    ["estimate", "Estimate"],
    ["se", "SE"],
    ["pValue", "p-value"],
    ["ciLow", "Lower"],
    ["ciHigh", "Upper"],
  ]);
  // Full outlier details remain in the JSON result to avoid huge duplicate tables.
  if (r.method === "diagnostics.outliers")
    detailTables.push(
      "## IQR flags\n\nCount: " +
        fmt(r.details.count) +
        " · Lower fence: " +
        fmt(r.details.lowerFence) +
        " · Upper fence: " +
        fmt(r.details.upperFence),
    );
  return (
    [
      "# StatCore reproducible analysis",
      "Method: " +
        r.method +
        " · SDK: " +
        r.provenance.sdk +
        " · runtime: " +
        r.provenance.runtime,
      "## Results\n\n| Measure | Value |\n|---|---|\n" +
        rows
          .filter(([, v]) => v != null)
          .map(([k, v]) => "| " + k + " | " + literal(String(v)) + " |")
          .join("\n"),
      "## Interpretation (English)\n\n" + i.en,
      "## Interpretasi (Bahasa Indonesia)\n\n" + i.id,
      ...detailTables,
      "## Assumptions and limitations\n\n" +
        list(r.assumptions) +
        "\n\nWarnings: " +
        (r.warnings.map(literal).join(", ") ||
          "None returned; absence of warnings does not confirm assumptions."),
      "## Observations included\n\n" +
        (Object.entries(r.sampleSizes)
          .map(
            ([key, x]) =>
              "- " +
              literal(key) +
              ": " +
              x.included +
              "/" +
              x.original +
              " included; " +
              x.omitted +
              " omitted",
          )
          .join("\n") || "- See method result."),
      "## Reproduction instructions\n\nRun the request below with StatCore SDK " +
        r.provenance.sdk +
        " (" +
        r.provenance.runtime +
        "). Parameters contain the exact inputs, including seed when supplied. Compare with the full result. This local report includes raw data; review before sharing.",
      "## Inputs (check for sensitive data before sharing)\n\n" +
        fenced({ method: r.method, params }),
      "## Full result and provenance\n\n" + fenced(r),
    ].join("\n\n") + "\n"
  );
}
