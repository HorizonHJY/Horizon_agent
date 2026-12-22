# Agent Orchestration

## Available Agents

`agents/REGISTRY.md` is the single source of truth; this table is a quick index.
Personas are organized into six groups in `WORKFLOW.md`. `go-reviewer` and
`go-build-resolver` were archived 2026-12-22 to `agents/_archive/`.

Located in `/Users/horizon/Horizon_agent/agents/` (full roster and model routing: `agents/REGISTRY.md`):

| Agent | Purpose | When to Use |
|-------|---------|-------------|
| planner | Implementation planning | Complex features, refactoring |
| architect | System design | Architectural decisions |
| tdd-guide | Test-driven development | New features, bug fixes |
| code-reviewer | Code review | After writing code |
| security-reviewer | Security analysis | Before commits |
| build-error-resolver | Fix build errors | When build fails |
| e2e-runner | E2E testing | Critical user flows |
| refactor-cleaner | Dead code cleanup | Code maintenance |
| doc-updater | Documentation | Updating docs |
| python-reviewer | Python review | Flask/Python changes |
| database-reviewer | Read-only SQLite/SQLAlchemy schema, migration, query-plan review | Before schema changes, migrations, indexes, heavy queries, exports |
| requirements-analyst | Requirements and acceptance | Before any plan; QA acceptance |
| implementer | Executes an approved plan | After Horizon approves |
| taste-reviewer | Frontend taste review | Finished pages |
| cto | Daily technical and process review | Daily 21:30 |
| meeting-secretary-agent | Meeting notes | Meeting capture |
| agent-reviewer | Agent roster review | Agent md changes |

## Immediate Agent Usage

No user prompt needed:
1. Complex feature requests - Use **planner** agent
2. Code just written/modified - Use **code-reviewer** agent
3. Bug fix or new feature - Use **tdd-guide** agent
4. Architectural decision - Use **architect** agent

## Parallel Task Execution

ALWAYS use parallel Task execution for independent operations:

```markdown
# GOOD: Parallel execution
Launch 3 agents in parallel:
1. Agent 1: Security analysis of auth module
2. Agent 2: Performance review of cache system
3. Agent 3: Type checking of utilities

# BAD: Sequential when unnecessary
First agent 1, then agent 2, then agent 3
```

## Multi-Perspective Analysis

For complex problems, use split role sub-agents:
- Factual reviewer
- Senior engineer
- Security expert
- Consistency reviewer
- Redundancy checker
