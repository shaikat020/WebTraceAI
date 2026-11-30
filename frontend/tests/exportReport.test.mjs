import test from "node:test";
import assert from "node:assert/strict";
import { buildAuditReportHtml, buildAuditReportMarkdown } from "../src/utils/exportReport.js";

test("buildAuditReportMarkdown and buildAuditReportHtml include all sections without altering trust score", () => {
  const sampleTask = {
    task_id: "abc123",
    question: "Compare Plan A pricing",
    answer: "Plan A costs $10/month across sources.",
    updated_at: "2026-11-30T00:00:00Z",
    evidence: [
      {
        evidence_id: "ev-1",
        fact: "Plan A costs $10/month",
        page_title: "Vendor Docs",
        source_url: "https://vendor.example/pricing",
        quote: "Plan A costs $10/month",
        verified: true,
        verification_note: "Exact match",
      },
      {
        evidence_id: "ev-2",
        fact: "Unverified claim",
        page_title: "Blog",
        source_url: "https://blog.example/post",
        quote: "Not on page",
        verified: false,
        verification_note: "Quote missing",
      },
    ],
    evidence_analysis: {
      summary: {
        total_claims: 1,
        agreement_count: 1,
        contradiction_count: 0,
        unique_count: 0,
        uncertain_count: 0,
      },
      claims: [
        {
          claim: "Plan A costs $10/month",
          classification: "agreement",
          explanation: "Two independent sources report the same price.",
          supporting_sources: [
            {
              source_title: "Vendor Docs",
              source_url: "https://vendor.example/pricing",
              quote: "Plan A costs $10/month",
              evidence_id: "ev-1",
            },
          ],
          contradicting_sources: [],
          limitations: ["Pricing checked at time of crawl only."],
        },
      ],
      analysis_note: "",
    },
    knowledge_graph: {
      nodes: [
        { id: "src-1", label: "Vendor Docs", node_type: "source" },
        { id: "ent-1", label: "2026", node_type: "date" },
      ],
      edges: [{ id: "edge-1", source: "src-1", target: "ent-1", relation: "dated_on" }],
      node_counts: { source: 1, date: 1 },
    },
    source_quality: [
      {
        source_title: "Vendor Docs",
        source_url: "https://vendor.example/pricing",
        author: "Vendor Team",
        published_date: "2026-01-01",
        source_type: "primary_official",
        is_primary_source: true,
        evidence_count: 1,
        quality_tier: "high",
      },
    ],
    timeline: {
      events: [
        {
          date_label: "2026",
          event: "Plan A pricing published.",
          source_title: "Vendor Docs",
          source_url: "https://vendor.example/pricing",
        },
      ],
    },
    follow_ups: [
      { role: "user", content: "Is it billed monthly?" },
      { role: "assistant", content: "Yes, $10/month." },
    ],
    sources: [{ title: "Vendor Docs", url: "https://vendor.example/pricing", status: "visited" }],
  };

  const md = buildAuditReportMarkdown(sampleTask);
  assert.match(md, /Verification Score:\*\* 50% \(1\/2 quotes verified verbatim\)/);
  assert.match(md, /## Evidence Analysis \(Contradiction & Consensus\)/);
  assert.match(md, /## Source Quality Analysis/);
  assert.match(md, /## Chronological Timeline/);
  assert.match(md, /## Follow-Up Research Chat/);
  assert.match(md, /## Research Knowledge Graph/);

  const html = buildAuditReportHtml(sampleTask, true);
  assert.match(html, /<!doctype html>/i);
  assert.match(html, /Source Quality Analysis/);
  assert.match(html, /Chronological Timeline/);
  assert.match(html, /Follow-Up Research Q&amp;A/);
  assert.match(html, /window\.print\(\)/);
});
