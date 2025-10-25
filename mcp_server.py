#!/usr/bin/env python3
"""
MCP Server for Paper Intelligence System.
Exposes paper database functionality through the Model Context Protocol.
"""

import sqlite3
import json
import yaml
import shutil
from pathlib import Path
from datetime import datetime
from typing import Any
from mcp.server.fastmcp import FastMCP

# Paths
BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "papers.db"
RAW_DIR = BASE_DIR / "raw"
METADATA_DIR = BASE_DIR / "metadata"

# Initialize MCP server
mcp = FastMCP("paper-intelligence")


def get_db_connection():
    """Get database connection."""
    return sqlite3.connect(DB_PATH)


def format_paper_result(paper):
    """Format paper data for display."""
    paper_id, title, authors, collaborators, date_pub, summary, key_ideas, tags, importance, file_path, metadata_path, added_at = paper

    return {
        "id": paper_id,
        "title": title,
        "authors": authors,
        "collaborators": collaborators,
        "date_published": date_pub,
        "summary": summary,
        "key_ideas": key_ideas,
        "tags": tags,
        "importance": importance,
        "file_path": file_path,
        "metadata_path": metadata_path,
        "added_at": added_at
    }


@mcp.resource("paper://{paper_id}")
def get_paper_resource(paper_id: int) -> str:
    """Get a specific paper as a resource."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM papers WHERE id = ?", (paper_id,))
    paper = cursor.fetchone()
    conn.close()

    if not paper:
        return json.dumps({"error": f"Paper {paper_id} not found"})

    paper_data = format_paper_result(paper)

    # Read YAML metadata if available
    if paper_data['metadata_path'] and Path(paper_data['metadata_path']).exists():
        with open(paper_data['metadata_path'], 'r') as f:
            yaml_data = yaml.safe_load(f)
            paper_data['notes'] = yaml_data.get('notes', '')

    return json.dumps(paper_data, indent=2)


@mcp.tool()
def add_paper(
    pdf_path: str,
    title: str,
    authors: str,
    date_published: str = "",
    summary: str = "",
    tags: str = "",
    importance: int = 5,
    key_ideas: str = "",
    collaborators: str = ""
) -> dict:
    """
    Add a new paper to the database.

    Args:
        pdf_path: Path to the PDF file
        title: Paper title
        authors: Authors (comma-separated)
        date_published: Publication date (YYYY-MM-DD)
        summary: Paper summary or abstract
        tags: Tags (comma-separated)
        importance: Importance rating (1-10)
        key_ideas: Key ideas (optional)
        collaborators: Key collaborators (optional)

    Returns:
        Dictionary with success status and paper details
    """
    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        return {"error": f"PDF file not found: {pdf_path}"}

    # Create sanitized filename
    safe_title = "".join(c if c.isalnum() or c in (' ', '_') else '_' for c in title)
    safe_title = safe_title.replace(' ', '_').lower()[:80]

    new_filename = f"{safe_title}.pdf"
    yaml_filename = f"{safe_title}.yaml"

    new_pdf_path = RAW_DIR / new_filename
    yaml_path = METADATA_DIR / yaml_filename

    # Copy PDF
    shutil.copy(str(pdf_path), str(new_pdf_path))

    # Create YAML metadata
    metadata = {
        'title': title,
        'authors': authors,
        'collaborators': collaborators,
        'date_published': date_published,
        'summary': summary,
        'key_ideas': key_ideas,
        'tags': tags,
        'importance': importance,
        'added_at': datetime.now().isoformat(),
        'notes': ''
    }

    with open(yaml_path, 'w') as f:
        yaml.dump(metadata, f, default_flow_style=False, allow_unicode=True)

    # Insert into database
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO papers (
            title, authors, collaborators, date_published,
            summary, key_ideas, tags, importance,
            file_path, metadata_path, added_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        metadata['title'],
        metadata['authors'],
        metadata['collaborators'],
        metadata['date_published'],
        metadata['summary'],
        metadata['key_ideas'],
        metadata['tags'],
        metadata['importance'],
        str(new_pdf_path),
        str(yaml_path),
        datetime.now().isoformat()
    ))

    paper_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return {
        "success": True,
        "paper_id": paper_id,
        "title": title,
        "pdf_path": str(new_pdf_path),
        "metadata_path": str(yaml_path)
    }


@mcp.tool()
def search_papers(query: str, limit: int = 10) -> list[dict]:
    """
    Search papers by text query across title, authors, summary, and key ideas.

    Args:
        query: Search query text
        limit: Maximum number of results (default: 10)

    Returns:
        List of matching papers
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    search_query = f"%{query}%"
    cursor.execute('''
        SELECT * FROM papers
        WHERE title LIKE ?
           OR authors LIKE ?
           OR summary LIKE ?
           OR key_ideas LIKE ?
        ORDER BY importance DESC
        LIMIT ?
    ''', (search_query, search_query, search_query, search_query, limit))

    papers = cursor.fetchall()
    conn.close()

    return [format_paper_result(p) for p in papers]


@mcp.tool()
def list_papers(
    title: str = None,
    author: str = None,
    tag: str = None,
    year: str = None,
    min_importance: int = None,
    sort_by: str = "added_at",
    limit: int = None
) -> list[dict]:
    """
    List papers with optional filters.

    Args:
        title: Filter by title (partial match)
        author: Filter by author (partial match)
        tag: Filter by tag (partial match)
        year: Filter by year (YYYY)
        min_importance: Minimum importance rating
        sort_by: Sort field (added_at, importance, date_published, title)
        limit: Maximum number of results

    Returns:
        List of papers matching the filters
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM papers WHERE 1=1"
    params = []

    if title:
        query += " AND title LIKE ?"
        params.append(f"%{title}%")

    if author:
        query += " AND authors LIKE ?"
        params.append(f"%{author}%")

    if tag:
        query += " AND tags LIKE ?"
        params.append(f"%{tag}%")

    if year:
        query += " AND date_published LIKE ?"
        params.append(f"{year}%")

    if min_importance:
        query += " AND importance >= ?"
        params.append(min_importance)

    # Add sorting
    if sort_by in ['added_at', 'importance', 'date_published', 'title']:
        order = 'DESC' if sort_by in ['added_at', 'importance', 'date_published'] else 'ASC'
        query += f" ORDER BY {sort_by} {order}"

    if limit:
        query += " LIMIT ?"
        params.append(limit)

    cursor.execute(query, params)
    papers = cursor.fetchall()
    conn.close()

    return [format_paper_result(p) for p in papers]


@mcp.tool()
def get_paper(paper_id: int) -> dict:
    """
    Get detailed information about a specific paper.

    Args:
        paper_id: Paper ID

    Returns:
        Paper details including notes
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM papers WHERE id = ?", (paper_id,))
    paper = cursor.fetchone()
    conn.close()

    if not paper:
        return {"error": f"Paper {paper_id} not found"}

    result = format_paper_result(paper)

    # Add notes from YAML
    if result['metadata_path'] and Path(result['metadata_path']).exists():
        with open(result['metadata_path'], 'r') as f:
            yaml_data = yaml.safe_load(f)
            result['notes'] = yaml_data.get('notes', '')

    return result


@mcp.tool()
def update_paper(
    paper_id: int,
    summary: str = None,
    key_ideas: str = None,
    tags: str = None,
    importance: int = None,
    notes: str = None
) -> dict:
    """
    Update paper metadata.

    Args:
        paper_id: Paper ID
        summary: Updated summary
        key_ideas: Updated key ideas
        tags: Updated tags
        importance: Updated importance rating (1-10)
        notes: Personal notes

    Returns:
        Success status
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # Get current paper
    cursor.execute("SELECT * FROM papers WHERE id = ?", (paper_id,))
    paper = cursor.fetchone()

    if not paper:
        conn.close()
        return {"error": f"Paper {paper_id} not found"}

    # Update database fields
    updates = []
    params = []

    if summary is not None:
        updates.append("summary = ?")
        params.append(summary)

    if key_ideas is not None:
        updates.append("key_ideas = ?")
        params.append(key_ideas)

    if tags is not None:
        updates.append("tags = ?")
        params.append(tags)

    if importance is not None:
        updates.append("importance = ?")
        params.append(importance)

    if updates:
        params.append(paper_id)
        query = f"UPDATE papers SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(query, params)
        conn.commit()

    conn.close()

    # Update YAML if notes provided
    metadata_path = paper[10]  # metadata_path column
    if notes is not None and metadata_path and Path(metadata_path).exists():
        with open(metadata_path, 'r') as f:
            yaml_data = yaml.safe_load(f)

        yaml_data['notes'] = notes

        if summary is not None:
            yaml_data['summary'] = summary
        if key_ideas is not None:
            yaml_data['key_ideas'] = key_ideas
        if tags is not None:
            yaml_data['tags'] = tags
        if importance is not None:
            yaml_data['importance'] = importance

        with open(metadata_path, 'w') as f:
            yaml.dump(yaml_data, f, default_flow_style=False, allow_unicode=True)

    return {"success": True, "paper_id": paper_id}


@mcp.tool()
def get_stats() -> dict:
    """
    Get database statistics.

    Returns:
        Statistics including total papers, average importance, papers by year, and top tags
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM papers")
    total_papers = cursor.fetchone()[0]

    cursor.execute("SELECT AVG(importance) FROM papers WHERE importance IS NOT NULL")
    avg_importance = cursor.fetchone()[0]

    cursor.execute('''
        SELECT strftime('%Y', date_published) as year, COUNT(*)
        FROM papers
        WHERE date_published IS NOT NULL
        GROUP BY year
        ORDER BY year DESC
    ''')
    papers_by_year = dict(cursor.fetchall())

    cursor.execute('''
        SELECT tags, COUNT(*) as count
        FROM papers
        WHERE tags IS NOT NULL AND tags != ''
        GROUP BY tags
        ORDER BY count DESC
        LIMIT 10
    ''')
    top_tags = dict(cursor.fetchall())

    conn.close()

    return {
        "total_papers": total_papers,
        "average_importance": round(avg_importance, 2) if avg_importance else None,
        "papers_by_year": papers_by_year,
        "top_tags": top_tags
    }


@mcp.tool()
def delete_paper(paper_id: int) -> dict:
    """
    Delete a paper from the database (files are preserved).

    Args:
        paper_id: Paper ID to delete

    Returns:
        Success status
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # Get paper info
    cursor.execute("SELECT file_path, metadata_path FROM papers WHERE id = ?", (paper_id,))
    paper = cursor.fetchone()

    if not paper:
        conn.close()
        return {"error": f"Paper {paper_id} not found"}

    # Delete from database
    cursor.execute("DELETE FROM papers WHERE id = ?", (paper_id,))
    conn.commit()
    conn.close()

    return {
        "success": True,
        "paper_id": paper_id,
        "note": "Paper removed from database. Files preserved in raw/ and metadata/ folders."
    }


if __name__ == "__main__":
    mcp.run()
