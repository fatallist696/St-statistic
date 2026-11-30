"""Dependency-free smoke tests for the generated project structure."""
from pathlib import Path
import ast
import re

ROOT = Path(__file__).resolve().parents[1]


def test_python_syntax():
    py_files = list((ROOT / 'backend').rglob('*.py')) + list((ROOT / 'frontend').rglob('*.py'))
    assert len(py_files) >= 12
    for path in py_files:
        ast.parse(path.read_text(encoding='utf-8'), filename=str(path))


def test_frontend_never_accesses_db_directly():
    text = '\n'.join(p.read_text(encoding='utf-8') for p in (ROOT / 'frontend').rglob('*.py'))
    assert not re.search(r'\b(?:import psycopg|psycopg\.connect|SELECT\s+\*\s+FROM)\b', text)


def test_schema_has_nine_tables():
    schema = (ROOT / 'database/schema.sql').read_text(encoding='utf-8')
    assert len(re.findall(r'CREATE TABLE IF NOT EXISTS', schema)) == 9
