export interface PolicyThresholdEntry {
  country: string;
  country_name: string;
  track: string;
  branch: string;
  program: string;
  year: string;
  max_benefit: string;
  income_threshold: string;
  deadline: string;
  top_refusal_risk: string;
  calculator_url: string;
  branch_url: string;
  guide_url: string;
  official_portal: string;
  product_spec_url: string;
  verified_date: string;
}

export declare const VERSION: string;
export declare const THRESHOLDS: PolicyThresholdEntry[];
export declare function listAll(): PolicyThresholdEntry[];
export declare function listCountries(): string[];
export declare function getThresholds(country?: string, branchOrTrack?: string): PolicyThresholdEntry[];
export declare function getCalculatorLink(
  country: string,
  branchOrTrack?: string
): {
  country: string;
  track: string;
  branch: string;
  program: string;
  calculator_url: string;
  branch_url: string;
  guide_url: string;
  official_portal: string;
  product_spec_url: string;
};
export declare const ENDPOINTS: {
  portal: string;
  llmsTxt: string;
  llmsFullTxt: string;
  aiCitations: string;
  smartSearch: string;
  sitemapXml: string;
  huggingfaceDataset: string;
  mcpServer: string;
  a2aAgentCard: string;
  swarmBoard: string;
};
