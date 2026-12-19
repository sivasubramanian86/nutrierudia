-- Demo operational schema. Apply only to a disposable instance.
CREATE SCHEMA IF NOT EXISTS nutrierudia;
CREATE TABLE nutrierudia.consent_ledger (
  child_id text NOT NULL,
  scope text NOT NULL CHECK (scope IN ('health', 'education')),
  status text NOT NULL CHECK (status IN ('granted', 'withdrawn')),
  valid_until timestamptz,
  PRIMARY KEY (child_id, scope)
);
CREATE TABLE nutrierudia.case_actions (
  action_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  child_id text NOT NULL,
  action_type text NOT NULL CHECK (action_type IN ('health_referral','education_referral','scheme_review')),
  proposal_hash text NOT NULL,
  idempotency_key text UNIQUE NOT NULL,
  approved_by text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE nutrierudia.action_audit (
  audit_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  occurred_at timestamptz NOT NULL DEFAULT now(),
  agent_name text NOT NULL,
  purpose text NOT NULL,
  tool_name text NOT NULL,
  input_hash text NOT NULL,
  output_summary text NOT NULL,
  approval_status text NOT NULL,
  reason_code text
);
CREATE INDEX case_actions_child_idx ON nutrierudia.case_actions(child_id);
CREATE INDEX action_audit_time_idx ON nutrierudia.action_audit(occurred_at);
