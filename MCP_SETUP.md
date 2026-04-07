# MCP Setup

This repository now includes a root `mcp.json` with:

- `toolbox-postgres` (prebuilt from `@toolbox-sdk/server`)
- `github` (GitHub Copilot MCP endpoint using PAT header)

## 1) Set environment variables

### Windows PowerShell (current shell session)

```powershell
$env:POSTGRES_URL = "postgresql://user:password@host:5432/dbname"
$env:GITHUB_MCP_PAT = "ghp_xxx"
```

### Persist for your user profile

```powershell
setx POSTGRES_URL "postgresql://user:password@host:5432/dbname"
setx GITHUB_MCP_PAT "ghp_xxx"
```

Restart the IDE after using `setx`.

## 2) Cursor / MCP-compatible clients

Point your client to use the repo `mcp.json` (or copy its `mcpServers` block into your user MCP config).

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

- Open your MCP host and check both servers appear as connected.
- Run one test prompt that queries a Postgres schema through `toolbox-postgres`.
- Run one test prompt that lists GitHub repo info through `github`.
