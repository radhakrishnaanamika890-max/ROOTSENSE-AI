export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: 'Administrator' | 'Investigator' | 'Viewer';
  created_at?: string;
  last_login?: string;
  preferences?: {
    theme?: 'dark' | 'light';
    favorite_incidents?: number[];
    dashboard_widgets?: string[];
  };
}

export interface DomainSummary {
  key: string;
  name: string;
  tier: 'primary' | 'secondary';
  description: string;
  overview: string;
  read_only_notice: string;
  status: string;
  active_incidents: number;
  components: string[];
  metrics_count: number;
  metrics: {
    name: string;
    component: string;
    unit: string;
    baseline: number;
    warn_threshold: number;
    crit_threshold: number;
    higher_is_worse: boolean;
  }[];
  scenarios: {
    key: string;
    name: string;
    description: string;
    severity: string;
  }[];
  knowledge_base: {
    pattern_id: string;
    cause_name: string;
    category: string;
    symptoms: string[];
    primary_components: string[];
    explanation: string;
    recommended_checks: string[];
  }[];
}

export interface IncidentSummary {
  id: number;
  incident_code: string;
  domain_key: string;
  title: string;
  description?: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  status: string;
  fingerprint: string;
  tags: string[];
  probable_root_cause: string;
  confidence_score: number;
  data_reliability_score: number;
  priority_score?: number;
  affected_components: string[];
  scenario_key?: string;
  detected_at: string;
  resolved_at?: string;
}

export interface InvestigationDetail {
  incident: IncidentSummary;
  domain_name: string;
  session: {
    id: number;
    session_code: string;
    status: string;
    completeness_score: number;
    confidence_score: number;
    uncertainty_level: string;
    ai_provider: string;
    total_duration_ms: number;
    total_tokens: number;
    timeline: {
      timestamp: string;
      stage: string;
      component: string;
      title: string;
      details: string;
      severity: string;
    }[];
    blast_radius: {
      origin_component: string;
      directly_affected: string[];
      indirectly_affected: string[];
      cascading_paths: string[][];
      critical_dependencies: { component: string; centrality: number }[];
      blast_radius_pct: number;
      estimated_operational_impact: string;
      graph: {
        nodes: { id: string; label: string; status: string; centrality: number }[];
        edges: { source: string; target: string; relationship: string; criticality: number }[];
      };
    };
    confidence_breakdown: Record<string, number>;
    confidence_history: { stage: string; score: number }[];
    conflicts: { type: string; description: string; severity: string }[];
    missing_evidence: string[];
    reliability_warnings?: string[];
    symptom_clusters?: { component: string; metrics: string[]; signal_count: number }[];
    silent_failures?: { component: string; metric_name: string; explanation: string }[];
    ten_questions?: Record<string, string>;
    limitations: string[];
    next_steps: string[];
    executive_summary: string;
    beginner_explanation: string;
  };
  agent_executions: {
    id: number;
    agent_name: string;
    agent_order: number;
    task: string;
    status: string;
    input_summary: Record<string, unknown>;
    output_summary: string;
    duration_ms: number;
    tokens_used: number;
  }[];
  findings: {
    id: number;
    agent_name: string;
    category: string;
    title: string;
    details: string;
    confidence: number;
  }[];
  hypotheses: {
    id: number;
    rank: number;
    cause_name: string;
    score: number;
    severity: string;
    supporting_evidence: string[];
    contradicting_evidence: string[];
    missing_evidence: string[];
    explanation: string;
    ranking_rationale: string;
  }[];
  evidence: {
    id: number;
    evidence_code: string;
    source_type: string;
    component: string;
    summary: string;
    reliability_score: number;
    is_contradictory: boolean;
    timestamp: string;
    provenance: Record<string, unknown>;
  }[];
}
