import { it, expect } from "vitest";
import { duration, filter, type Row } from "./model";
it("intersects search with severity", () => {
  const rows = [
    { risk: "High", kind: "Modified", value: ".env", alerts: [] },
  ] as unknown as Row[];
  expect(filter(rows, "ENV", "High")).toHaveLength(1);
  expect(filter(rows, "ENV", "Low")).toHaveLength(0);
});
it("formats elapsed time", () => expect(duration(65.8)).toBe("1m 5s"));
