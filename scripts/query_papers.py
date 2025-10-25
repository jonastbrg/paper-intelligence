#!/usr/bin/env python3
"""
Query and search papers in the Paper Intelligence System.
Supports filtering by title, author, tags, year, and importance.
"""

import sqlite3
import argparse
import sys
from pathlib import Path
from datetime import datetime

# Paths
BASE_DIR = Path(__file__).parent.parent
DB_PATH = BASE_DIR / "papers.db"


def format_paper(paper, detailed=False):
    """Format paper data for display."""
    paper_id, title, authors, collaborators, date_pub, summary, key_ideas, tags, importance, file_path, metadata_path, added_at = paper

    output = []
    output.append(f"\n{'=' * 80}")
    output.append(f"ID: {paper_id}")
    output.append(f"Title: {title}")
    output.append(f"Authors: {authors or 'N/A'}")

    if detailed:
        if collaborators:
            output.append(f"Collaborators: {collaborators}")
        output.append(f"Published: {date_pub or 'N/A'}")
        output.append(f"Tags: {tags or 'N/A'}")
        output.append(f"Importance: {importance or 'N/A'}/10")
        output.append(f"Added: {added_at}")
        output.append(f"\nSummary:")
        output.append(f"  {summary or 'N/A'}")
        if key_ideas:
            output.append(f"\nKey Ideas:")
            output.append(f"  {key_ideas}")
        output.append(f"\nFiles:")
        output.append(f"  PDF: {file_path}")
        output.append(f"  Metadata: {metadata_path}")
    else:
        output.append(f"Published: {date_pub or 'N/A'} | Importance: {importance or 'N/A'}/10 | Tags: {tags or 'N/A'}")

    output.append('=' * 80)
    return '\n'.join(output)


def list_papers(title=None, author=None, tag=None, year=None, min_importance=None,
                sort_by='added_at', limit=None, detailed=False):
    """
    List papers with optional filtering.

    Args:
        title: Filter by title (partial match)
        author: Filter by author (partial match)
        tag: Filter by tag (partial match)
        year: Filter by year
        min_importance: Minimum importance rating
        sort_by: Sort field (added_at, importance, date_published, title)
        limit: Maximum number of results
        detailed: Show full details
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Build query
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
    valid_sort_fields = ['added_at', 'importance', 'date_published', 'title']
    if sort_by in valid_sort_fields:
        order = 'DESC' if sort_by in ['added_at', 'importance', 'date_published'] else 'ASC'
        query += f" ORDER BY {sort_by} {order}"

    if limit:
        query += " LIMIT ?"
        params.append(limit)

    cursor.execute(query, params)
    papers = cursor.fetchall()
    conn.close()

    if not papers:
        print("No papers found matching the criteria.")
        return

    print(f"\nFound {len(papers)} paper(s):")
    for paper in papers:
        print(format_paper(paper, detailed=detailed))


def show_paper(paper_id):
    """Show detailed information about a specific paper."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM papers WHERE id = ?", (paper_id,))
    paper = cursor.fetchone()
    conn.close()

    if not paper:
        print(f"❌ Paper with ID {paper_id} not found.")
        return

    print(format_paper(paper, detailed=True))


def search_papers(query_text):
    """Full-text search across title, authors, summary, and key ideas."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    search_query = f"%{query_text}%"
    cursor.execute('''
        SELECT * FROM papers
        WHERE title LIKE ?
           OR authors LIKE ?
           OR summary LIKE ?
           OR key_ideas LIKE ?
        ORDER BY importance DESC
    ''', (search_query, search_query, search_query, search_query))

    papers = cursor.fetchall()
    conn.close()

    if not papers:
        print(f"No papers found matching: '{query_text}'")
        return

    print(f"\nFound {len(papers)} paper(s) matching '{query_text}':")
    for paper in papers:
        print(format_paper(paper, detailed=False))


def stats():
    """Show database statistics."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM papers")
    total_papers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT tags) FROM papers WHERE tags IS NOT NULL")
    total_tags = cursor.fetchone()[0]

    cursor.execute("SELECT AVG(importance) FROM papers WHERE importance IS NOT NULL")
    avg_importance = cursor.fetchone()[0]

    cursor.execute('''
        SELECT strftime('%Y', date_published) as year, COUNT(*)
        FROM papers
        WHERE date_published IS NOT NULL
        GROUP BY year
        ORDER BY year DESC
        LIMIT 5
    ''')
    papers_by_year = cursor.fetchall()

    conn.close()

    print("\n" + "=" * 80)
    print("📊 Paper Database Statistics")
    print("=" * 80)
    print(f"Total papers: {total_papers}")
    print(f"Unique tag groups: {total_tags}")
    print(f"Average importance: {avg_importance:.2f}/10" if avg_importance else "Average importance: N/A")

    if papers_by_year:
        print(f"\nPapers by year (recent):")
        for year, count in papers_by_year:
            print(f"  {year}: {count} paper(s)")

    print("=" * 80)


def main():
    parser = argparse.ArgumentParser(description='Query papers in the database')
    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # List command
    list_parser = subparsers.add_parser('list', help='List papers with optional filters')
    list_parser.add_argument('--title', help='Filter by title')
    list_parser.add_argument('--author', help='Filter by author')
    list_parser.add_argument('--tag', help='Filter by tag')
    list_parser.add_argument('--year', help='Filter by year')
    list_parser.add_argument('--min-importance', type=int, help='Minimum importance')
    list_parser.add_argument('--sort', default='added_at',
                           choices=['added_at', 'importance', 'date_published', 'title'],
                           help='Sort by field')
    list_parser.add_argument('--limit', type=int, help='Maximum results')
    list_parser.add_argument('--detailed', action='store_true', help='Show full details')

    # Show command
    show_parser = subparsers.add_parser('show', help='Show detailed paper information')
    show_parser.add_argument('id', type=int, help='Paper ID')

    # Search command
    search_parser = subparsers.add_parser('search', help='Search papers')
    search_parser.add_argument('query', help='Search query')

    # Stats command
    stats_parser = subparsers.add_parser('stats', help='Show database statistics')

    args = parser.parse_args()

    if args.command == 'list':
        list_papers(
            title=args.title,
            author=args.author,
            tag=args.tag,
            year=args.year,
            min_importance=args.min_importance,
            sort_by=args.sort,
            limit=args.limit,
            detailed=args.detailed
        )
    elif args.command == 'show':
        show_paper(args.id)
    elif args.command == 'search':
        search_papers(args.query)
    elif args.command == 'stats':
        stats()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
