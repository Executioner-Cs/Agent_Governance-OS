# MCP Setup

This repository now includes a root `mcp.json` with:

- `toolbox-postgres` (prebuilt from `@toolbox-sdk/server`)
- `github` (GitHub Copilot MCP endpoint using PAT header)
- `senior-code-review` (local MCP server process, started from your cloned MCP repo)

## 1) Set environment variables

### Windows PowerShell (current shell session)

```powershell
$env:POSTGRES_URL = "postgresql://user:password@host:5432/dbname"
$env:GITHUB_MCP_PAT = "ghp_xxx"
$env:CODE_REVIEW_MCP_DIR = "C:\\path\\to\\mcp_server"
```

### Persist for your user profile

```powershell
setx POSTGRES_URL "postgresql://user:password@host:5432/dbname"
setx GITHUB_MCP_PAT "ghp_xxx"
setx CODE_REVIEW_MCP_DIR "C:\\path\\to\\mcp_server"
```

Restart the IDE after using `setx`.

## 2) Cursor / MCP-compatible clients

Point your client to use the repo `mcp.json` (or copy its `mcpServers` block into your user MCP config).

For `senior-code-review`, first clone and prepare that MCP server in its own folder:

```bash
git clone https://github.com/troshenkov/code-review-mcp-server mcp_server
cd mcp_server
python -m venv venv
./venv/bin/pip install -r requirements.txt
./venv/bin/python code_review_mcp_server.py
```

On Windows PowerShell:

```powershell
git clone https://github.com/troshenkov/code-review-mcp-server mcp_server
cd mcp_server
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt
.\venv\Scripts\python code_review_mcp_server.py
```

For this repository, `mcp.json` is already wired to the absolute path:
`C:\Users\anony\Desktop\Others\Studies\Confidential\Software Engineer\Agent_Governance-OS\mcp_server`.

## 3) VS Code manual config (if needed)

If your host expects VS Code-style `servers` format instead of `mcpServers`, use:

```json
{
  "servers": {
    "github": {
      "type": "http",
      "url": "https://api.githubcopilot.com/mcp/",
      "headers": {
        "Authorization": "Bearer ${input:github_mcp_pat}"
      }
    }
  },
  "inputs": [
    {
      "type": "promptString",
      "id": "github_mcp_pat",
      "description": "GitHub Personal Access Token",
      "password": true
    }
  ]
}
```

## 4) Verify

- Open your MCP host and check all configured servers appear as connected.
- Run one test prompt that queries a Postgres schema through `toolbox-postgres`.
- Run one test prompt that lists GitHub repo info through `github`.
- Run one code review prompt using `senior_review`, `review_code_quality`, or `security_review`.
