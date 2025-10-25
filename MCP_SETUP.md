# MCP Server Setup Guide

The Paper Intelligence System is now available as an MCP (Model Context Protocol) server, allowing AI assistants to interact with your paper database programmatically.

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- `pyyaml` - for YAML metadata handling
- `mcp` - for MCP server functionality

### 2. Make the Server Executable

```bash
chmod +x mcp_server.py
```

## Configuration

### For Claude Desktop

Add the following to your Claude Desktop MCP settings file:

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
**Linux**: `~/.config/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "paper-intelligence": {
      "command": "python3",
      "args": [
        "/Users/jonathan/Research/Papers/mcp_server.py"
      ]
    }
  }
}
```

### For Other MCP Clients

Use the stdio transport with:
```bash
python3 /Users/jonathan/Research/Papers/mcp_server.py
```

## Available Tools

### 1. `add_paper`
Add a new paper to the database.

**Parameters:**
- `pdf_path` (required): Path to the PDF file
- `title` (required): Paper title
- `authors` (required): Authors (comma-separated)
- `date_published`: Publication date (YYYY-MM-DD)
- `summary`: Paper summary or abstract
- `tags`: Tags (comma-separated)
- `importance`: Importance rating (1-10)
- `key_ideas`: Key ideas (optional)
- `collaborators`: Key collaborators (optional)

**Example:**
```json
{
  "pdf_path": "/path/to/paper.pdf",
  "title": "Adversarial Attacks on VLAs",
  "authors": "Smith, J., Doe, J.",
  "date_published": "2024-03-15",
  "summary": "This paper explores adversarial attacks...",
  "tags": "ML, robotics, security",
  "importance": 8
}
```

### 2. `search_papers`
Search papers by text query.

**Parameters:**
- `query` (required): Search query text
- `limit`: Maximum number of results (default: 10)

**Example:**
```json
{
  "query": "adversarial attacks",
  "limit": 5
}
```

### 3. `list_papers`
List papers with optional filters.

**Parameters:**
- `title`: Filter by title (partial match)
- `author`: Filter by author (partial match)
- `tag`: Filter by tag (partial match)
- `year`: Filter by year (YYYY)
- `min_importance`: Minimum importance rating
- `sort_by`: Sort field (added_at, importance, date_published, title)
- `limit`: Maximum number of results

**Example:**
```json
{
  "tag": "ML",
  "min_importance": 7,
  "sort_by": "importance",
  "limit": 10
}
```

### 4. `get_paper`
Get detailed information about a specific paper.

**Parameters:**
- `paper_id` (required): Paper ID

**Example:**
```json
{
  "paper_id": 1
}
```

### 5. `update_paper`
Update paper metadata.

**Parameters:**
- `paper_id` (required): Paper ID
- `summary`: Updated summary
- `key_ideas`: Updated key ideas
- `tags`: Updated tags
- `importance`: Updated importance rating (1-10)
- `notes`: Personal notes

**Example:**
```json
{
  "paper_id": 1,
  "notes": "This paper is highly relevant to my current research on...",
  "importance": 9
}
```

### 6. `get_stats`
Get database statistics.

**Parameters:** None

**Returns:**
- Total papers count
- Average importance rating
- Papers by year
- Top tags

### 7. `delete_paper`
Delete a paper from the database (files are preserved).

**Parameters:**
- `paper_id` (required): Paper ID to delete

## Resources

The MCP server also exposes all papers as resources accessible via:
- URI: `paper://<paper_id>`
- Format: JSON

**Example usage in MCP client:**
```
Read resource: paper://1
```

## Usage Examples

### Using with Claude Desktop

Once configured, you can interact with your paper database naturally:

**User:** "Add the paper at ~/Downloads/transformer_paper.pdf to my database. It's titled 'Attention Is All You Need' by Vaswani et al., published 2017-06-12. Tag it as deep-learning,NLP,transformers with importance 10."

**User:** "Show me all papers tagged with 'robotics' that have importance >= 8"

**User:** "Search for papers about adversarial attacks"

**User:** "What are my database statistics?"

**User:** "Update paper 5 with these notes: 'Key insight for my research...'"

### Using with MCP CLI Tools

```bash
# Install MCP inspector for testing
npm install -g @modelcontextprotocol/inspector

# Run inspector
mcp-inspector python3 /Users/jonathan/Research/Papers/mcp_server.py
```

## Architecture

```
┌─────────────────┐
│   AI Assistant  │
│ (Claude, etc.)  │
└────────┬────────┘
         │ MCP Protocol
         │
┌────────▼────────┐
│   mcp_server.py │
│  (MCP Server)   │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
┌───▼──┐  ┌──▼─────┐
│ SQLite│  │ YAML   │
│  DB   │  │ Files  │
└───────┘  └────────┘
```

## Features

- **Automatic Resource Discovery**: All papers are exposed as MCP resources
- **Rich Tool Set**: 7 tools for complete database management
- **Safe Operations**: Delete operations preserve files
- **Metadata Sync**: Database and YAML files stay synchronized
- **Search Capabilities**: Full-text search across all fields

## Troubleshooting

### MCP Server Not Starting

1. Check Python version:
   ```bash
   python3 --version  # Should be >= 3.10
   ```

2. Verify dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Test server manually:
   ```bash
   python3 mcp_server.py
   ```

### Claude Desktop Not Seeing the Server

1. Verify config file path
2. Check JSON syntax in config file
3. Restart Claude Desktop
4. Check Claude Desktop logs

### Database Lock Errors

- Ensure only one instance of the server is running
- Close any SQLite browser tools

## Next Steps

- Use AI assistants to automatically summarize papers
- Build automated workflows for paper ingestion
- Create semantic search with embeddings
- Generate reading lists and research summaries

## References

- [MCP Documentation](https://modelcontextprotocol.io/)
- [Claude Desktop MCP Guide](https://docs.anthropic.com/claude/docs/mcp)
- Paper Intelligence System README.md

---

**Version:** 0.1
**Last Updated:** 2025-10-19
