export type Repository = {
  id: number;
  url: string;
  owner: string;
  name: string;
  default_branch: string | null;
  local_path: string | null;
  created_at: string;
  updated_at: string;
};

export type Issue = {
  id: number;
  repo_id: number;
  github_issue_number: number;
  title: string;
  body: string | null;
  state: string;
  labels: string | null;
  html_url: string | null;
  is_pull_request: boolean;
  created_at: string;
  updated_at: string;
};

export type CollectResponse = {
  repository: Repository;
  issues: Issue[];
};

export type Task = {
  id: number;
  repo_id: number;
  issue_id: number;
  status: string;
  create_pr: boolean;
  branch_name: string | null;
  attempts: number;
  prompt_tokens: number;
  completion_tokens: number;
  elapsed_ms: number;
  latest_log: string | null;
  test_result: string | null;
  patch_path: string | null;
  pr_url: string | null;
  commit_sha: string | null;
  override_commands: string | null;
  created_at: string;
  updated_at: string;
};

export type TaskLog = {
  id: number;
  task_id: number;
  level: string;
  message: string;
  artifact_url: string | null;
  created_at: string;
};
