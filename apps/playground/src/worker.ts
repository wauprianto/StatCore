import Papa from "papaparse";
import { analyze } from "@wauprianto/statcore";
import { parameters } from "./catalog";

const fail = (message: string): never => {
  throw new Error(message);
};
function parseCSV(text: string) {
  if (text.length > 5000000 || new TextEncoder().encode(text).length > 5000000)
    fail("CSV exceeds 5 MB.");
  const rows: string[][] = [];
  let headers: string[] = [],
    cells = 0;
  Papa.parse<string[]>(text, {
    skipEmptyLines: "greedy",
    delimitersToGuess: [",", ";", "\t"],
    step: ({ data, errors }, parser) => {
      const error = (message: string) => {
        parser.abort();
        fail(message);
      };
      if (errors.some((e) => e.code !== "UndetectableDelimiter"))
        error("Malformed CSV. Check delimiters and quotes.");
      if (
        data.length > 100 ||
        rows.length >= 100000 ||
        (cells += data.length) > 1000000
      )
        error("Limit: 100 columns, 100,000 rows and 1 million cells.");
      if (!headers.length) {
        headers = data.map((v) => v.trim());
        if (headers.some((v) => !v) || new Set(headers).size !== headers.length)
          error("Use unique, non-empty column names.");
      } else {
        if (data.length !== headers.length)
          error("Rows must have the same width as the header.");
        rows.push(data);
      }
    },
  });
  if (!rows.length) fail("Include headers and at least one data row.");
  return { headers, rows };
}
self.onmessage = ({ data }) => {
  try {
    if (data.csv !== undefined) {
      self.postMessage({ csv: parseCSV(data.csv) });
      return;
    }
    const params = parameters(data.method, data.form);
    const result = analyze(data.method, params);
    self.postMessage({ result, params });
  } catch (e) {
    self.postMessage({
      message: e instanceof Error ? e.message : "Check your input.",
    });
  }
};
