import { test } from "node:test";
import assert from "node:assert/strict";
import { crossCheck } from "../web/compare.mjs";

test("one-to-one exact measurement matches by site, depth, day and metric", () => {
  const station = {code:"A", values:[["2024-04-01",0,0,8],["2024-04-01",0,0,null],["2024-04-02",0,3,null]]};
  const sample = [["A","2024-04-01",0,"oxygen",0],["A","2024-04-01",0,"temperature",8],
    ["B","2024-04-01",0,"oxygen",0],["A","2024-04-02",1,"oxygen",3]];
  const report = crossCheck(station,sample);
  assert.equal(report.matches, 2);
  assert.equal(report.archivedCount, 3);
  assert.equal(report.municipalCount, 4);
  assert.deepEqual(report.rows.map(r => r.label), ["Values or counts differ","Match","Municipal only","DataStream only"]);
  assert.equal(crossCheck({...station, code:"C"}, sample), null);
  assert.equal(crossCheck(station,[...sample,sample[0]]).matches, 3);
});
