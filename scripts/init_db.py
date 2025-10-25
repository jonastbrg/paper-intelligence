#!/usr/bin/env python3
"""
Initialize the Paper Intelligence System database.
Creates the SQLite database with the required schema.
"""

import sqlite3
import os
from pathlib import Path

# Database path
DB_PATH = Path(__file__).parent.parent / "papers.db"


def init_database():
    """Initialize the database with the required schema."""

    # Check if database already exists
    if DB_PATH.exists():
        response = input(f"Database already exists at {DB_PATH}. Overwrite? (yes/no): ")
        if response.lower() not in ['yes', 'y']:
            print("Aborted.")
            return
        os.remove(DB_PATH)

    # Connect to database (creates file if it doesn't exist)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create papers table
    cursor.execute('''
        CREATE TABLE papers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            authors TEXT,
            collaborators TEXT,
            date_published TEXT,
            summary TEXT,
            key_ideas TEXT,
            tags TEXT,
            importance INTEGER CHECK(importance >= 1 AND importance <= 10),
            file_path TEXT,
            metadata_path TEXT,
            added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create embeddings table (optional, for semantic search)
    cursor.execute('''
        CREATE TABLE embeddings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id INTEGER NOT NULL,
            embedding BLOB,
            model TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
        )
    ''')

    # Create indexes for common queries
    cursor.execute('CREATE INDEX idx_papers_title ON papers(title)')
    cursor.execute('CREATE INDEX idx_papers_authors ON papers(authors)')
    cursor.execute('CREATE INDEX idx_papers_tags ON papers(tags)')
    cursor.execute('CREATE INDEX idx_papers_date ON papers(date_published)')
    cursor.execute('CREATE INDEX idx_papers_importance ON papers(importance)')
    cursor.execute('CREATE INDEX idx_embeddings_paper_id ON embeddings(paper_id)')

    # Commit changes
    conn.commit()
    conn.close()

    print(f"✓ Database initialized successfully at: {DB_PATH}")
    print(f"✓ Created tables: papers, embeddings")
    print(f"✓ Created indexes for optimized querying")


if __name__ == "__main__":
    init_database()
