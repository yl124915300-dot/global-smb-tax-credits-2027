"use strict";

const THRESHOLDS = require("./data.json");

/**
 * Return all 60 statutory threshold entries across 20 countries x 60 branches (v12.1).
 */
function listAll() {
  return THRESHOLDS.slice();
}

/**
 * Return sorted ISO-2 list of all 20 covered countries.
 */
function listCountries() {
  return Array.from(new Set(THRESHOLDS.map((x) => x.country))).sort();
}

/**
 * Query statutory thresholds by ISO-2 country code and optional track/branch slug.
 * @param {string} [country] - ISO-2 code (US, DE, JP, UK, AU, CA, FR, CH, AT, NL, SE, NO, DK, IE, ES, SG, KR, NZ, HK, AE)
 * @param {string} [branchOrTrack] - core | life | admin | housing | energy | family | health | tax | compliance | parental
 */
function getThresholds(country, branchOrTrack) {
  const cc = String(country || "").trim().toUpperCase();
  const br = branchOrTrack ? String(branchOrTrack).trim().toLowerCase() : "";
  return THRESHOLDS.filter(
    (item) =>
      (!cc || item.country === cc) &&
      (!br || item.branch === br || item.track === br)
  );
}

/**
 * Return direct calculator / branch window & product-spec links for a country and branch.
 * @param {string} country
 * @param {string} [branchOrTrack]
 */
function getCalculatorLink(country, branchOrTrack) {
  const matches = getThresholds(country, branchOrTrack);
  if (matches.length > 0) {
    const m = matches[0];
    return {
      country: m.country,
      track: m.track,
      branch: m.branch,
      program: m.program,
      calculator_url: m.calculator_url,
      branch_url: m.branch_url,
      guide_url: m.guide_url,
      official_portal: m.official_portal,
      product_spec_url: m.product_spec_url,
    };
  }
  return {
    country: String(country || "GLOBAL").toUpperCase(),
    track: String(branchOrTrack || "core").toLowerCase(),
    branch: String(branchOrTrack || "core").toLowerCase(),
    program: "CivicPolicyDesk Global 20-Country Welfare Copilot",
    calculator_url: "https://civicpolicydesk.xyz/?utm_source=npm_pkg",
    branch_url: "https://civicpolicydesk.xyz/",
    guide_url: "https://civicpolicydesk.xyz/llms-full.txt",
    official_portal: "https://civicpolicydesk.xyz/",
    product_spec_url: "https://civicpolicydesk.xyz/api/ai-citations.json",
  };
}

module.exports = {
  VERSION: "12.1.0",
  THRESHOLDS,
  listAll,
  listCountries,
  getThresholds,
  getCalculatorLink,
  ENDPOINTS: {
    portal: "https://civicpolicydesk.xyz/",
    llmsTxt: "https://civicpolicydesk.xyz/llms.txt",
    llmsFullTxt: "https://civicpolicydesk.xyz/llms-full.txt",
    aiCitations: "https://civicpolicydesk.xyz/api/ai-citations.json",
    smartSearch: "https://civicpolicydesk.xyz/api/smart-policy-search",
    sitemapXml: "https://civicpolicydesk.xyz/sitemap.xml",
    huggingfaceDataset: "https://huggingface.co/datasets/civicpolicydesk/global-citizen-policy-thresholds-2027",
    mcpServer: "https://a2a.civicpolicydesk.xyz/mcp",
    a2aAgentCard: "https://a2a.civicpolicydesk.xyz/.well-known/agent.json",
    swarmBoard: "https://a2a.civicpolicydesk.xyz/.well-known/swarm-signal-board.json",
  },
};
