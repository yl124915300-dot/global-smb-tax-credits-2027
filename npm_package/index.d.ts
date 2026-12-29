export interface PolicyThresholdEntry {
  country: "US" | "DE" | "JP" | "UK" | "AU" | "CA";
  track: "core" | "life" | "admin";
  program: string;
  year: string;
  max_benefit: string;
  income_threshold: string;
  deadline: string;
  top_refusal_risk: string;
  calculator_url: string;
  guide_url: string;
}

export declare const THRESHOLDS: PolicyThresholdEntry[];
export declare function listAll(): PolicyThresholdEntry[];
export declare function getThresholds(country?: string, track?: string): PolicyThresholdEntry[];
export declare function getCalculatorLink(
  country: string,
  track?: "core" | "life" | "admin"
): {
  country: string;
  track: string;
  program: string;
  calculator_url: string;
  guide_url: string;
};
export declare const ENDPOINTS: {
  portal: string;
  llmsTxt: string;
  sitemapXml: string;
  huggingfaceDataset: string;
  mcpServer: string;
  a2aAgentCard: string;
};
