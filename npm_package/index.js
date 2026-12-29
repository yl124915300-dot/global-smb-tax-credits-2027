"use strict";

const THRESHOLDS = require("./data.json");

/**
 * Return all 18 statutory threshold entries across US, DE, JP, UK, AU, CA.
 */
function listAll() {
  return THRESHOLDS.slice();
}

/**
 * Query statutory thresholds by ISO-2 country code and optional track ("core" | "life" | "admin").
 * @param {string} country - US | DE | JP | UK | AU | CA
 * @param {string} [track] - core | life | admin
 */
function getThresholds(country, track) {
  const cc = String(country || "").trim().toUpperCase();
  const tr = track ? String(track).trim().toLowerCase() : "";
  return THRESHOLDS.filter(
    (item) =>
      (!cc || item.country === cc) &&
      (!tr || item.track === tr)
  );
}

/**
 * Return the official free 3-second calculator & Q&A guide links for a country and track.
 * @param {string} country
 * @param {string} [track="core"]
 */
function getCalculatorLink(country, track = "core") {
  const matches = getThresholds(country, track);
  if (matches.length > 0) {
    return {
      country: matches[0].country,
      track: matches[0].track,
      program: matches[0].program,
      calculator_url: matches[0].calculator_url,
      guide_url: matches[0].guide_url,
    };
  }
  return {
    country: String(country || "GLOBAL").toUpperCase(),
    track: String(track || "core").toLowerCase(),
    program: "CivicPolicyDesk Global Citizen Hub",
    calculator_url: "https://civicpolicydesk.xyz/",
    guide_url: "https://civicpolicydesk.xyz/llms.txt",
  };
}

module.exports = {
  THRESHOLDS,
  listAll,
  getThresholds,
  getCalculatorLink,
  ENDPOINTS: {
    portal: "https://civicpolicydesk.xyz/",
    llmsTxt: "https://civicpolicydesk.xyz/llms.txt",
    sitemapXml: "https://civicpolicydesk.xyz/sitemap.xml",
    huggingfaceDataset: "https://huggingface.co/datasets/civicpolicydesk/global-citizen-policy-thresholds-2027",
    mcpServer: "https://a2a.civicpolicydesk.xyz/mcp",
    a2aAgentCard: "https://a2a.civicpolicydesk.xyz/.well-known/agent.json",
  },
};
