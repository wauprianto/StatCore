import {
  createAdapter,
  type AnalysisRequest,
  runRequest,
} from "@wauprianto/statcore";

const scores = createAdapter((rows: { score: number }[]): AnalysisRequest => ({
  method: "ci.mean",
  params: { values: rows.map((row) => row.score) },
}));
const result = scores([{ score: 8 }, { score: 10 }, { score: 12 }]);
if (result.status !== "ok" || result.estimate?.value !== 10)
  throw Error("Unexpected interval estimate");
const request = {
  method: "describe",
  params: { values: [8, 10, 12] },
} satisfies AnalysisRequest;
console.log(result.confidenceInterval, runRequest(request).details.mean);
