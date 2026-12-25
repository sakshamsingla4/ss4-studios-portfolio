"""
Module 4: DevForge Code & Utility Sandbox
SS4 Studios OmniTool Sovereign Suite
Architect: Saksham Singla
Brand: SS4 Studios

Offline developer workbench:
- Live RegEx tester with match highlighting, group extraction, and preset library
- JSON & YAML validator, formatter, minifier, and bidirectional converter
- In-memory SQL sandbox with pre-loaded relational dataset and query timing
- Searchable code snippet vault with one-click copy
"""

import re
import json
import sqlite3
import time
from typing import List, Dict, Any, Optional
import yaml

class DevForgeSandbox:
    """Core developer utility and sandbox engine."""

    def __init__(self):
        # In-memory SQLite database connection
        self.sql_conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.sql_conn.row_factory = sqlite3.Row
        self._seed_sample_database()

        # In-memory snippet storage (can be supplemented with presets)
        self.snippets: List[Dict[str, Any]] = [
            {
                "id": "snip-1",
                "title": "Python Robust File Read",
                "language": "python",
                "tags": ["python", "io"],
                "code": "def read_file_safely(path: str) -> str:\n    with open(path, 'r', encoding='utf-8') as f:\n        return f.read()"
            },
            {
                "id": "snip-2",
                "title": "SQL Common Table Expression (CTE)",
                "language": "sql",
                "tags": ["sql", "cte", "analytics"],
                "code": "WITH SalesSummary AS (\n    SELECT department, SUM(amount) AS total_sales\n    FROM orders\n    GROUP BY department\n)\nSELECT * FROM SalesSummary WHERE total_sales > 10000;"
            },
            {
                "id": "snip-3",
                "title": "JavaScript Async Debounce",
                "language": "javascript",
                "tags": ["javascript", "util"],
                "code": "function debounce(fn, ms = 300) {\n  let timer;\n  return (...args) => {\n    clearTimeout(timer);\n    timer = setTimeout(() => fn(...args), ms);\n  };\n}"
            }
        ]

    # --- REGEX TESTER ---
    @staticmethod
    def test_regex(pattern: str, text: str, flags_str: str = "gm") -> Dict[str, Any]:
        """Test regex pattern against input text and return match spans, captures, and groups."""
        if not pattern:
            return {"valid": True, "match_count": 0, "matches": []}

        re_flags = 0
        if "i" in flags_str.lower():
            re_flags |= re.IGNORECASE
        if "m" in flags_str.lower():
            re_flags |= re.MULTILINE
        if "s" in flags_str.lower():
            re_flags |= re.DOTALL

        try:
            compiled = re.compile(pattern, re_flags)
        except re.error as e:
            return {
                "valid": False,
                "error": str(e),
                "match_count": 0,
                "matches": []
            }

        matches_data = []
        for match in compiled.finditer(text):
            groups = match.groups()
            group_dict = match.groupdict()
            matches_data.append({
                "match": match.group(0),
                "start": match.start(),
                "end": match.end(),
                "groups": list(groups),
                "named_groups": group_dict
            })

        return {
            "valid": True,
            "match_count": len(matches_data),
            "matches": matches_data
        }

    # --- JSON / YAML FORMATTER & VALIDATOR ---
    @staticmethod
    def format_json(raw_text: str, indent: int = 2) -> Dict[str, Any]:
        """Validate and format JSON string."""
        try:
            parsed = json.loads(raw_text)
            formatted = json.dumps(parsed, indent=indent if indent > 0 else None)
            return {"valid": True, "formatted": formatted, "size": len(formatted)}
        except json.JSONDecodeError as e:
            return {
                "valid": False,
                "error": f"Line {e.lineno}, Col {e.colno}: {e.msg}",
                "lineno": e.lineno,
                "colno": e.colno
            }

    @staticmethod
    def format_yaml(raw_text: str) -> Dict[str, Any]:
        """Validate and format YAML string."""
        try:
            parsed = yaml.safe_load(raw_text)
            formatted = yaml.dump(parsed, sort_keys=False)
            return {"valid": True, "formatted": formatted, "size": len(formatted)}
        except yaml.YAMLError as e:
            return {"valid": False, "error": str(e)}

    @staticmethod
    def convert_json_to_yaml(json_text: str) -> Dict[str, Any]:
        """Convert valid JSON to YAML."""
        try:
            parsed = json.loads(json_text)
            converted = yaml.dump(parsed, sort_keys=False)
            return {"success": True, "result": converted}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @staticmethod
    def convert_yaml_to_json(yaml_text: str, indent: int = 2) -> Dict[str, Any]:
        """Convert valid YAML to JSON."""
        try:
            parsed = yaml.safe_load(yaml_text)
            converted = json.dumps(parsed, indent=indent)
            return {"success": True, "result": converted}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # --- SQL SANDBOX ---
    def _seed_sample_database(self) -> None:
        """Seed relational tables (users, products, orders)."""
        cursor = self.sql_conn.cursor()
        cursor.executescript("""
            DROP TABLE IF EXISTS orders;
            DROP TABLE IF EXISTS products;
            DROP TABLE IF EXISTS users;

            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE,
                role TEXT DEFAULT 'User',
                status TEXT DEFAULT 'Active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sku TEXT UNIQUE,
                name TEXT NOT NULL,
                category TEXT,
                price REAL NOT NULL,
                stock INTEGER DEFAULT 0
            );

            CREATE TABLE orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                product_id INTEGER,
                quantity INTEGER,
                total_amount REAL,
                order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            );

            INSERT INTO users (name, email, role, status) VALUES
            ('Saksham Singla', 'saksham@ss4studios.local', 'Lead Architect', 'Active'),
            ('Elena Vance', 'elena.v@example.com', 'Senior Dev', 'Active'),
            ('Marcus Aurelius', 'marcus@sovereign.local', 'Director', 'Active'),
            ('Chloe Price', 'chloe.p@arcadia.net', 'Designer', 'Inactive'),
            ('David Lightman', 'wopr@norad.mil', 'Analyst', 'Active');

            INSERT INTO products (sku, name, category, price, stock) VALUES
            ('SKU-101', 'Quantum Core Workstation', 'Hardware', 2499.00, 14),
            ('SKU-102', 'OmniTool Sovereign License', 'Software', 149.00, 999),
            ('SKU-103', 'Apex Encrypted Hardware Key', 'Security', 79.50, 48),
            ('SKU-104', 'Zero-Latency Mech Keyboard', 'Peripherals', 189.00, 32),
            ('SKU-105', 'Sovereign Studio Display 4K', 'Displays', 699.00, 18);

            INSERT INTO orders (user_id, product_id, quantity, total_amount) VALUES
            (1, 1, 1, 2499.00),
            (1, 2, 5, 745.00),
            (2, 3, 2, 159.00),
            (3, 2, 10, 1490.00),
            (5, 4, 1, 189.00);
        """)
        self.sql_conn.commit()

    def execute_sql(self, query: str) -> Dict[str, Any]:
        """Execute arbitrary SQL query against the in-memory database and return results."""
        clean_query = query.strip()
        if not clean_query:
            return {"success": False, "error": "Query cannot be empty."}

        start_time = time.perf_counter()
        cursor = self.sql_conn.cursor()

        try:
            cursor.execute(clean_query)
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

            if cursor.description:
                # SELECT or returning query
                columns = [col[0] for col in cursor.description]
                rows = [list(row) for row in cursor.fetchall()]
                return {
                    "success": True,
                    "columns": columns,
                    "rows": rows,
                    "row_count": len(rows),
                    "execution_time_ms": elapsed_ms
                }
            else:
                self.sql_conn.commit()
                return {
                    "success": True,
                    "columns": ["Status"],
                    "rows": [[f"Query OK, {cursor.rowcount} rows affected."]],
                    "row_count": cursor.rowcount,
                    "execution_time_ms": elapsed_ms
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": round((time.perf_counter() - start_time) * 1000, 2)
            }

    def reset_sql_database(self) -> Dict[str, Any]:
        """Reset the sample database to default seed state."""
        self._seed_sample_database()
        return {"success": True, "message": "Database reset to initial seed state."}

    # --- SNIPPET VAULT ---
    def list_snippets(self, query: str = "") -> List[Dict[str, Any]]:
        """Search and list code snippets."""
        if not query:
            return self.snippets
        q = query.lower()
        return [
            s for s in self.snippets
            if q in s["title"].lower() or q in s["language"].lower() or any(q in t.lower() for t in s.get("tags", []))
        ]

    def add_snippet(self, title: str, language: str, code: str, tags: Optional[List[str]] = None) -> Dict[str, Any]:
        """Store a new code snippet."""
        import uuid
        snip = {
            "id": f"snip-{uuid.uuid4().hex[:6]}",
            "title": title,
            "language": language.lower(),
            "code": code,
            "tags": tags or []
        }
        self.snippets.append(snip)
        return {"success": True, "snippet": snip}

    def delete_snippet(self, snippet_id: str) -> Dict[str, Any]:
        """Remove a snippet."""
        self.snippets = [s for s in self.snippets if s["id"] != snippet_id]
        return {"success": True, "deleted": snippet_id}
