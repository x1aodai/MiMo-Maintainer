'use client';

import { useEffect, useState } from 'react';
import { API_BASE, fetchTaskLogs } from '../lib/api';
import type { Task, TaskLog } from '../lib/types';

const statusLabel: Record<string, string> = {
  created: 'Created',
  collecting: 'Collecting',
  analyzing: 'Analyzing',
  coding: 'Generating patch',
  testing: 'Testing',
  retrying: 'Retrying',
  patch_ready: 'Patch Ready',
  pr_created: 'PR Created',
  failed: 'Failed',
  cancelled: 'Cancelled'
};

export function TaskCard({ task }: { task: Task }) {
  const [logs, setLogs] = useState<TaskLog[]>([]);
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    if (!expanded) return;
    fetchTaskLogs(task.id).then(setLogs).catch(console.error);
  }, [expanded, task.id, task.latest_log]);

  return (
    <article className="taskCard">
      <div className="taskTop">
        <strong>Task #{task.id}</strong>
        <span className={`badge ${task.status}`}>{statusLabel[task.status] ?? task.status}</span>
      </div>
      <p className="muted">Repo ID: {task.repo_id} / Issue ID: {task.issue_id}</p>
      <div className="metrics">
        <span>Attempts: {task.attempts}</span>
        <span>Prompt: {task.prompt_tokens}</span>
        <span>Completion: {task.completion_tokens}</span>
        <span>{Math.round(task.elapsed_ms / 1000)}s</span>
      </div>
      {task.latest_log && <p className="latest">{task.latest_log}</p>}
      {task.patch_path && <p className="muted">Patch: <a href={`${API_BASE}${task.patch_path}`} target="_blank">Download</a></p>}
      {task.commit_sha && <p className="muted">Commit: {task.commit_sha.slice(0, 10)}</p>}
      {task.pr_url && <a className="prLink" href={task.pr_url} target="_blank">Open PR</a>}
      <button className="linkButton" onClick={() => setExpanded((value) => !value)}>
        {expanded ? 'Hide logs' : 'View logs'}
      </button>
      {expanded && (
        <div className="logs">
          {logs.map((log) => (
            <p key={log.id}><span>[{log.level}]</span> {log.message} {log.artifact_url && <a href={`${API_BASE}${log.artifact_url}`} target="_blank">Artifact</a>}</p>
          ))}
        </div>
      )}
    </article>
  );
}
