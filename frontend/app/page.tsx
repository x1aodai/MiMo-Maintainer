'use client';

import { useEffect, useMemo, useState } from 'react';
import { collectIssues, createTask, fetchIssues, fetchTasks } from '../lib/api';
import type { Issue, Repository, Task } from '../lib/types';
import { TaskCard } from '../components/TaskCard';

export default function HomePage() {
  const [repoUrl, setRepoUrl] = useState('');
  const [repo, setRepo] = useState<Repository | null>(null);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [selectedIssueId, setSelectedIssueId] = useState<number | null>(null);
  const [createPr, setCreatePr] = useState(false);
  const [overrideCommands, setOverrideCommands] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function refreshTasks() {
    try {
      setTasks(await fetchTasks());
    } catch (err) {
      console.error(err);
    }
  }

  useEffect(() => {
    refreshTasks();
    const timer = setInterval(refreshTasks, 3000);
    return () => clearInterval(timer);
  }, []);

  const currentIssue = useMemo(() => issues.find((item) => item.id === selectedIssueId), [issues, selectedIssueId]);

  async function handleCollect() {
    setLoading(true);
    setError(null);
    try {
      const result = await collectIssues(repoUrl, 20);
      setRepo(result.repository);
      setIssues(result.issues);
      setSelectedIssueId(result.issues[0]?.id ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to collect issues');
    } finally {
      setLoading(false);
    }
  }

  async function handleRunAgent() {
    if (!repo || !selectedIssueId) return;
    setLoading(true);
    setError(null);
    try {
      const commands = overrideCommands
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean);
      await createTask({ repo_id: repo.id, issue_id: selectedIssueId, create_pr: createPr, override_commands: commands });
      await refreshTasks();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create task');
    } finally {
      setLoading(false);
    }
  }

  async function reloadIssues() {
    if (!repo) return;
    setIssues(await fetchIssues(repo.id));
  }

  return (
    <main className="page">
      <section className="hero">
        <div>
          <p className="eyebrow">Maintainer Workbench</p>
          <h1>Prepare auditable patches for authorized OSS repositories</h1>
          <p className="subtitle">Issue collector / repo analyzer / coding agent / Docker sandbox / PR artifact dashboard</p>
        </div>
      </section>

      <section className="panel grid two">
        <div>
          <h2>1. Enter a repository URL</h2>
          <label className="label">GitHub Repository URL</label>
          <div className="row">
            <input
              value={repoUrl}
              onChange={(event) => setRepoUrl(event.target.value)}
              placeholder="https://github.com/owner/repo"
            />
            <button onClick={handleCollect} disabled={loading || !repoUrl}>Collect issues</button>
          </div>
          {repo && (
            <p className="muted">
              Current repo: <strong>{repo.owner}/{repo.name}</strong> / Default branch: {repo.default_branch || 'unknown'}
              <button className="linkButton" onClick={reloadIssues}>Refresh issues</button>
            </p>
          )}
        </div>

        <div>
          <h2>2. Select an issue and run a task</h2>
          <label className="label">Open Issues</label>
          <select value={selectedIssueId ?? ''} onChange={(event) => setSelectedIssueId(Number(event.target.value))}>
            {issues.map((issue) => (
              <option key={issue.id} value={issue.id}>#{issue.github_issue_number} {issue.title}</option>
            ))}
          </select>
          <label className="checkbox">
            <input type="checkbox" checked={createPr} onChange={(event) => setCreatePr(event.target.checked)} />
            Try to create a PR after validation passes. Requires backend `GITHUB_WRITE_ENABLED=true`.
          </label>
          <label className="label">Override commands (optional, one per line)</label>
          <textarea
            rows={4}
            value={overrideCommands}
            onChange={(event) => setOverrideCommands(event.target.value)}
            placeholder={'pytest -q\nnpm run lint'}
          />
          <button onClick={handleRunAgent} disabled={loading || !repo || !selectedIssueId}>Run maintainer task</button>
        </div>
      </section>

      {error && <div className="error">{error}</div>}

      {currentIssue && (
        <section className="panel">
          <h2>Issue details</h2>
          <h3>#{currentIssue.github_issue_number} {currentIssue.title}</h3>
          <p className="muted">Labels: {currentIssue.labels || 'none'} / <a href={currentIssue.html_url ?? '#'} target="_blank">GitHub link</a></p>
          <pre className="issueBody">{currentIssue.body || '(empty)'}</pre>
        </section>
      )}

      <section className="panel">
        <div className="sectionHeader">
          <h2>Task dashboard</h2>
          <button onClick={refreshTasks}>Refresh</button>
        </div>
        <div className="taskGrid">
          {tasks.map((task) => <TaskCard key={task.id} task={task} />)}
          {tasks.length === 0 && <p className="muted">No tasks yet</p>}
        </div>
      </section>
    </main>
  );
}
