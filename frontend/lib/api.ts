import type { CollectResponse, Issue, Task, TaskLog } from './types';

export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers || {})
    }
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `HTTP ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export function collectIssues(repoUrl: string, limit = 20): Promise<CollectResponse> {
  return request<CollectResponse>('/api/repositories/collect', {
    method: 'POST',
    body: JSON.stringify({ repo_url: repoUrl, limit })
  });
}

export function fetchIssues(repoId: number): Promise<Issue[]> {
  return request<Issue[]>(`/api/repositories/${repoId}/issues`);
}

export function createTask(payload: {
  repo_id: number;
  issue_id: number;
  create_pr: boolean;
  override_commands?: string[];
}): Promise<Task> {
  return request<Task>('/api/tasks', {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export function fetchTasks(): Promise<Task[]> {
  return request<Task[]>('/api/tasks');
}

export function fetchTaskLogs(taskId: number): Promise<TaskLog[]> {
  return request<TaskLog[]>(`/api/tasks/${taskId}/logs`);
}
