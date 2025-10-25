#!/usr/bin/env python3
"""
Summarize a paper using AI or extract key information.
This script can be extended to use local LLMs or APIs for summarization.
"""

import sqlite3
import argparse
import yaml
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent.parent
DB_PATH = BASE_DIR / "papers.db"
METADATA_DIR = BASE_DIR / "metadata"


def get_paper(paper_id):
    """Retrieve paper information from database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM papers WHERE id = ?", (paper_id,))
    paper = cursor.fetchone()
    conn.close()

    return paper


def update_paper_summary(paper_id, summary=None, key_ideas=None):
    """Update summary and key ideas for a paper."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    if summary:
        cursor.execute("UPDATE papers SET summary = ? WHERE id = ?", (summary, paper_id))
    if key_ideas:
        cursor.execute("UPDATE papers SET key_ideas = ? WHERE id = ?", (key_ideas, paper_id))

    conn.commit()
    conn.close()

    print(f"✓ Updated paper {paper_id}")


def update_metadata_yaml(metadata_path, summary=None, key_ideas=None, notes=None):
    """Update the YAML metadata file."""
    with open(metadata_path, 'r') as f:
        metadata = yaml.safe_load(f)

    if summary:
        metadata['summary'] = summary
    if key_ideas:
        metadata['key_ideas'] = key_ideas
    if notes:
        metadata['notes'] = notes

    with open(metadata_path, 'w') as f:
        yaml.dump(metadata, f, default_flow_style=False, allow_unicode=True)

    print(f"✓ Updated metadata: {metadata_path}")


def interactive_summarize(paper_id):
    """Interactive mode to add/edit summary and key ideas."""
    paper = get_paper(paper_id)

    if not paper:
        print(f"❌ Paper with ID {paper_id} not found.")
        return

    paper_id, title, authors, collaborators, date_pub, summary, key_ideas, tags, importance, file_path, metadata_path, added_at = paper

    print("\n" + "=" * 80)
    print(f"Paper ID: {paper_id}")
    print(f"Title: {title}")
    print(f"PDF: {file_path}")
    print("=" * 80)

    print(f"\nCurrent summary:\n{summary or 'None'}")
    print(f"\nCurrent key ideas:\n{key_ideas or 'None'}")

    print("\n" + "-" * 80)
    update_choice = input("\nWhat would you like to update? (summary/ideas/notes/all/cancel): ").strip().lower()

    new_summary = None
    new_ideas = None
    new_notes = None

    if update_choice in ['summary', 'all']:
        print("\nEnter new summary (press Ctrl+D or Ctrl+Z when done):")
        lines = []
        try:
            while True:
                line = input()
                lines.append(line)
        except EOFError:
            pass
        new_summary = '\n'.join(lines).strip()

    if update_choice in ['ideas', 'all']:
        print("\nEnter key ideas (press Ctrl+D or Ctrl+Z when done):")
        lines = []
        try:
            while True:
                line = input()
                lines.append(line)
        except EOFError:
            pass
        new_ideas = '\n'.join(lines).strip()

    if update_choice in ['notes', 'all']:
        print("\nEnter personal notes (press Ctrl+D or Ctrl+Z when done):")
        lines = []
        try:
            while True:
                line = input()
                lines.append(line)
        except EOFError:
            pass
        new_notes = '\n'.join(lines).strip()

    if update_choice == 'cancel':
        print("Cancelled.")
        return

    # Update database
    if new_summary or new_ideas:
        update_paper_summary(paper_id, new_summary, new_ideas)

    # Update YAML
    if metadata_path and Path(metadata_path).exists():
        update_metadata_yaml(metadata_path, new_summary, new_ideas, new_notes)

    print("\n✅ Paper updated successfully!")


def export_paper(paper_id, format='markdown'):
    """Export paper summary and notes to a file."""
    paper = get_paper(paper_id)

    if not paper:
        print(f"❌ Paper with ID {paper_id} not found.")
        return

    paper_id, title, authors, collaborators, date_pub, summary, key_ideas, tags, importance, file_path, metadata_path, added_at = paper

    # Read YAML for notes
    notes = ""
    if metadata_path and Path(metadata_path).exists():
        with open(metadata_path, 'r') as f:
            metadata = yaml.safe_load(f)
            notes = metadata.get('notes', '')

    if format == 'markdown':
        output = f"""# {title}

**Authors:** {authors or 'N/A'}
**Published:** {date_pub or 'N/A'}
**Tags:** {tags or 'N/A'}
**Importance:** {importance or 'N/A'}/10

## Summary

{summary or 'N/A'}

## Key Ideas

{key_ideas or 'N/A'}

## Personal Notes

{notes or 'N/A'}

---
*Added: {added_at}*
*PDF: {file_path}*
"""
        # Save to file
        safe_title = "".join(c if c.isalnum() or c in (' ', '_') else '_' for c in title)
        safe_title = safe_title.replace(' ', '_').lower()[:80]
        output_path = BASE_DIR / f"{safe_title}_export.md"

        with open(output_path, 'w') as f:
            f.write(output)

        print(f"✓ Exported to: {output_path}")

    else:
        print(f"❌ Format '{format}' not supported yet.")


def main():
    parser = argparse.ArgumentParser(description='Summarize and annotate papers')
    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Update command (interactive)
    update_parser = subparsers.add_parser('update', help='Update summary/notes interactively')
    update_parser.add_argument('id', type=int, help='Paper ID')

    # Export command
    export_parser = subparsers.add_parser('export', help='Export paper to file')
    export_parser.add_argument('id', type=int, help='Paper ID')
    export_parser.add_argument('--format', default='markdown', choices=['markdown'],
                              help='Export format')

    args = parser.parse_args()

    if args.command == 'update':
        interactive_summarize(args.id)
    elif args.command == 'export':
        export_paper(args.id, args.format)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
