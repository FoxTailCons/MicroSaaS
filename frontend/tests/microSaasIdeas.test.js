import test from "node:test";
import assert from "node:assert/strict";
import {
  MICRO_SAAS_IDEAS,
  runIdeaTest,
} from "../src/services/microSaasIdeas.js";

test("each Micro-SaaS proposal has a runnable local demonstration", () => {
  assert.equal(MICRO_SAAS_IDEAS.length, 8);
  assert.equal(new Set(MICRO_SAAS_IDEAS.map((idea) => idea.id)).size, 8);

  for (const idea of MICRO_SAAS_IDEAS) {
    const result = runIdeaTest(idea.id);
    assert.ok(result?.title, `missing test title for ${idea.id}`);
    assert.ok(result?.detail, `missing test detail for ${idea.id}`);
  }
});

test("unknown proposal IDs do not return a success-shaped demo", () => {
  assert.equal(runIdeaTest("unknown"), null);
});
