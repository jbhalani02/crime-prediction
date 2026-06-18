// API types matching the backend schemas.

export interface User {
  username: string;
  full_name: string;
  role: "admin" | "analyst";
}

export interface FieldMapping {
  latitude?: string | null;
  longitude?: string | null;
  date?: string | null;
  year?: string | null;
  crime_type?: string | null;
  area?: string | null;
  count?: string | null;
}

export interface PreprocessReport {
  rows_before: number;
  rows_after: number;
  columns: string[];
  missing_values: Record<string, number>;
  duplicate_rows: number;
  quality_score: number;
  field_mapping: FieldMapping;
  suggestions: string[];
  warnings: string[];
}

export interface DatasetSummary {
  id: string;
  name: string;
  row_count: number;
  column_count: number;
  quality_score: number;
  created_at: string | null;
  field_mapping: FieldMapping;
  loaded: boolean;
}

export interface OverviewStats {
  total_crimes: number;
  high_risk_areas: number;
  most_common_crime: string;
  current_risk_index: number;
  risk_category: string;
  forecast_change_pct: number;
  trend_direction: string;
}

export interface ChartData {
  trend: { date: string; count: number }[];
  by_type: { type: string; count: number }[];
  by_day: { day: string; count: number }[];
  by_hour: { hour: string; count: number }[];
  by_month: { month: string; count: number }[];
  by_season: { season: string; count: number }[];
  by_area?: { area: string; count: number }[];
  crime_types: string[];
  areas: string[];
  time_grain?: "day" | "year" | "none";
}

export interface Insights {
  total_crimes: number;
  top_crime_types: { label: string; count: number }[];
  top_areas: { label: string; count: number }[];
  most_common_crime: string;
  most_dangerous_area: string;
  weekend_vs_weekday: { weekend: number; weekday: number; weekend_share: number };
  night_vs_day: { night: number; day: number; night_share: number };
  trend: { direction: string; change_pct: number; narrative: string };
  emerging_patterns: { crime_type: string; growth_pct: number }[];
  peak_hour?: number;
  peak_day?: string;
  executive_summary: string;
}

export interface Recommendation {
  priority: "Critical" | "High" | "Medium" | "Low";
  title: string;
  action: string;
  reason: string;
  category: string;
}

export interface HotspotCluster {
  cluster_id: number;
  latitude: number;
  longitude: number;
  size: number;
  share_pct: number;
  radius_km: number;
  dominant_area: string;
  top_crimes: Record<string, number>;
  confidence: number;
  severity: string;
  explanation: string;
}

export interface HotspotResult {
  algorithm: string;
  available: boolean;
  params?: Record<string, number>;
  n_clusters?: number;
  noise_points?: number;
  total_points?: number;
  clusters: HotspotCluster[];
  message: string;
}

export interface RiskArea {
  area: string;
  risk_score: number;
  category: string;
  incident_count: number;
  top_crime: string;
  latitude: number | null;
  longitude: number | null;
  factors: { factor: string; value: string | number; contribution: number }[];
  explanation: string;
}

export interface RiskResult {
  available: boolean;
  areas: RiskArea[];
  distribution: Record<string, number>;
  overall_risk_index: number;
  overall_category: string;
}

export interface ClassifierResult {
  available: boolean;
  message?: string;
  algorithm?: string;
  granularity?: "day" | "year";
  classes?: string[];
  features?: string[];
  metrics?: {
    accuracy: number;
    precision: number;
    recall: number;
    f1: number;
    n_train: number;
    n_test: number;
  };
  confusion_matrix?: { labels: string[]; matrix: number[][] };
  feature_importance?: { feature: string; importance: number }[];
  explanation?: string;
}

export interface ForecastPoint {
  date: string;
  predicted?: number;
  lower?: number;
  upper?: number;
  actual?: number;
}

export interface ForecastResult {
  available: boolean;
  message?: string;
  engine?: string;
  granularity?: "day" | "year";
  horizon?: number;
  history?: { date: string; actual: number }[];
  forecast?: ForecastPoint[];
  recent_daily_avg?: number;
  forecast_daily_avg?: number;
  expected_change_pct?: number;
  trend_direction?: string;
  accuracy?: {
    mae: number;
    rmse: number;
    mape: number | null;
    accuracy: number;
  } | null;
  explanation?: string;
}

export interface MapPoint {
  lat: number;
  lng: number;
  type: string;
  area: string;
  hour: number;
}
