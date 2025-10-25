#!/usr/bin/env python3
"""
Ingest a new paper into the Paper Intelligence System.
Extracts metadata, creates YAML file, and adds to database.
"""

import sqlite3
import os
import sys
import shutil
import yaml
import argparse
from pathlib import Path
from datetime import datetime

# Paths
BASE_DIR = Path(__file__).parent.parent
DB_PATH = BASE_DIR / "papers.db"
RAW_DIR = BASE_DIR / "raw"
METADATA_DIR = BASE_DIR / "metadata"


def extract_metadata_from_pdf(pdf_path):
    """
    Extract metadata from PDF.
    For now, this is a manual input function.
    Future: integrate with CrossRef, Semantic Scholar API, or PyPDF2.
    """
    print(f"\n📄 Processing: {pdf_path}")
    print("=" * 60)

    metadata = {}

    metadata['title'] = input("Title: ").strip()
    metadata['authors'] = input("Authors (comma-separated): ").strip()
    metadata['collaborators'] = input("Key collaborators (optional): ").strip()
    metadata['date_published'] = input("Publication date (YYYY-MM-DD): ").strip()
    metadata['summary'] = input("Summary/Abstract: ").strip()
    metadata['key_ideas'] = input("Key ideas (optional): ").strip()
    metadata['tags'] = input("Tags (comma-separated): ").strip()

    importance = input("Importance rating (1-10): ").strip()
    metadata['importance'] = int(importance) if importance else 5

    return metadata


def create_yaml_metadata(metadata, yaml_path):
    """Create a YAML file with paper metadata."""
    yaml_content = {
        'title': metadata['title'],
        'authors': metadata['authors'],
        'collaborators': metadata['collaborators'],
        'date_published': metadata['date_published'],
        'summary': metadata['summary'],
        'key_ideas': metadata['key_ideas'],
        'tags': metadata['tags'],
        'importance': metadata['importance'],
        'added_at': datetime.now().isoformat(),
        'notes': ''  # For personal notes
    }

    with open(yaml_path, 'w') as f:
        yaml.dump(yaml_content, f, default_flow_style=False, allow_unicode=True)

    print(f"✓ Created metadata file: {yaml_path}")


def insert_into_db(metadata, file_path, metadata_path):
    """Insert paper record into the database."""
    conn = sqlite3.connect(DB_PATH)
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
        str(file_path),
        str(metadata_path),
        datetime.now().isoformat()
    ))

    paper_id = cursor.lastrowid
    conn.commit()
    conn.close()

    print(f"✓ Added to database with ID: {paper_id}")
    return paper_id


def ingest_paper(pdf_path, auto_move=True):
    """
    Main ingestion function.

    Args:
        pdf_path: Path to the PDF file
        auto_move: If True, move PDF to raw/ folder. If False, copy.
    """
    pdf_path = Path(pdf_path)

    # Validate PDF exists
    if not pdf_path.exists():
        print(f"❌ Error: File not found: {pdf_path}")
        return

    if pdf_path.suffix.lower() != '.pdf':
        print(f"❌ Error: File must be a PDF")
        return

    # Extract metadata
    metadata = extract_metadata_from_pdf(pdf_path)

    # Generate filename from title (sanitize)
    safe_title = "".join(c if c.isalnum() or c in (' ', '_') else '_' for c in metadata['title'])
    safe_title = safe_title.replace(' ', '_').lower()[:80]  # Limit length

    # Create file paths
    new_filename = f"{safe_title}.pdf"
    yaml_filename = f"{safe_title}.yaml"

    new_pdf_path = RAW_DIR / new_filename
    yaml_path = METADATA_DIR / yaml_filename

    # Move or copy PDF to raw folder
    if auto_move:
        shutil.move(str(pdf_path), str(new_pdf_path))
        print(f"✓ Moved PDF to: {new_pdf_path}")
    else:
        shutil.copy(str(pdf_path), str(new_pdf_path))
        print(f"✓ Copied PDF to: {new_pdf_path}")

    # Create YAML metadata
    create_yaml_metadata(metadata, yaml_path)

    # Insert into database
    paper_id = insert_into_db(metadata, new_pdf_path, yaml_path)

    print("\n" + "=" * 60)
    print(f"✅ Paper ingested successfully!")
    print(f"   ID: {paper_id}")
    print(f"   Title: {metadata['title']}")
    print(f"   PDF: {new_pdf_path}")
    print(f"   Metadata: {yaml_path}")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(description='Ingest a new paper into the system')
    parser.add_argument('pdf_path', help='Path to the PDF file')
    parser.add_argument('--copy', action='store_true',
                       help='Copy file instead of moving it')

    args = parser.parse_args()

    ingest_paper(args.pdf_path, auto_move=not args.copy)


if __name__ == "__main__":
    main()
