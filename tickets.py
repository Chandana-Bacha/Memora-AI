
import sqlite3
import uuid
import re
from difflib import SequenceMatcher
from datetime import datetime


class TicketManager:

    def __init__(self, db_name="memora_tickets.db"):
        self.db_name = db_name
        self.setup_database()

    def connect(self):
        return sqlite3.connect(self.db_name)

    # ---------------- DATABASE SETUP ----------------

    def setup_database(self):
        with self.connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tickets (
                    ticket_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL,
                    issue TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Open',
                    troubleshooting TEXT DEFAULT '',
                    resolution TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

    # ---------------- TEXT NORMALIZATION ----------------

    def normalize(self, text):
        text = str(text or "").casefold()
        text = re.sub(r"[^\w\s]", " ", text)
        return " ".join(text.split())

    def is_duplicate(self, new_entry, old_entries):
        new_normalized = self.normalize(new_entry)

        if not new_normalized:
            return False

        for old_entry in old_entries:
            old_normalized = self.normalize(old_entry)

            if not old_normalized:
                continue

            # Exact duplicate
            if new_normalized == old_normalized:
                return True

            # Very similar wording
            similarity = SequenceMatcher(
                None,
                new_normalized,
                old_normalized
            ).ratio()

            if similarity >= 0.88:
                return True

            # Detect repeated router restart reports
            new_router_restart = bool(re.search(
                r"\b(router|modem)\b.*\b(restart|reboot)\w*\b"
                r"|\b(restart|reboot)\w*\b.*\b(router|modem)\b",
                new_normalized
            ))

            old_router_restart = bool(re.search(
                r"\b(router|modem)\b.*\b(restart|reboot)\w*\b"
                r"|\b(restart|reboot)\w*\b.*\b(router|modem)\b",
                old_normalized
            ))

            failure_words = (
                "still",
                "remains",
                "continues",
                "unstable",
                "disconnect",
                "drops",
                "no improvement",
                "not fixed"
            )

            new_failed = any(
                word in new_normalized for word in failure_words
            )

            old_failed = any(
                word in old_normalized for word in failure_words
            )

            if (
                new_router_restart
                and old_router_restart
                and new_failed
                and old_failed
            ):
                return True

        return False

    # ---------------- CREATE TICKET ----------------

    def create_ticket(self, customer_id, issue):
        ticket_id = "TKT-" + uuid.uuid4().hex[:8].upper()
        now = datetime.now().isoformat(timespec="seconds")

        with self.connect() as conn:
            conn.execute("""
                INSERT INTO tickets (
                    ticket_id, customer_id, issue,
                    status, created_at, updated_at
                )
                VALUES (?, ?, ?, 'Open', ?, ?)
            """, (
                ticket_id, customer_id, issue, now, now
            ))

        return ticket_id

    # ---------------- GET CUSTOMER TICKETS ----------------

    def get_tickets(self, customer_id):
        with self.connect() as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute("""
                SELECT *
                FROM tickets
                WHERE customer_id = ?
                ORDER BY created_at DESC
            """, (customer_id,)).fetchall()

        return [dict(row) for row in rows]

    # ---------------- GET ONE TICKET ----------------

    def get_ticket(self, customer_id, ticket_id):
        with self.connect() as conn:
            conn.row_factory = sqlite3.Row

            row = conn.execute("""
                SELECT *
                FROM tickets
                WHERE customer_id = ? AND ticket_id = ?
            """, (customer_id, ticket_id)).fetchone()

        return dict(row) if row else None

    # ---------------- UPDATE STATUS ----------------

    def update_status(self, customer_id, ticket_id, status):
        allowed_statuses = [
            "Open", "In Progress", "Resolved"
        ]

        if status not in allowed_statuses:
            raise ValueError("Invalid ticket status.")

        now = datetime.now().isoformat(timespec="seconds")

        with self.connect() as conn:
            cursor = conn.execute("""
                UPDATE tickets
                SET status = ?, updated_at = ?
                WHERE customer_id = ? AND ticket_id = ?
            """, (
                status, now, customer_id, ticket_id
            ))

        return cursor.rowcount > 0

    # ---------------- ADD TROUBLESHOOTING ----------------

    def add_troubleshooting(self, customer_id, ticket_id, step):

        step = str(step or "").strip()

        if not step:
            return False

        with self.connect() as conn:

            row = conn.execute("""
                SELECT troubleshooting
                FROM tickets
                WHERE customer_id = ? AND ticket_id = ?
            """, (
                customer_id, ticket_id
            )).fetchone()

            if not row:
                return False

            existing_history = row[0] or ""

            existing_entries = [
                entry.strip()
                for entry in existing_history.splitlines()
                if entry.strip()
            ]

            # Do not save duplicate troubleshooting
            if self.is_duplicate(step, existing_entries):
                return True

            if existing_history.strip():
                updated_history = (
                    existing_history.rstrip() + "\n" + step
                )
            else:
                updated_history = step

            now = datetime.now().isoformat(timespec="seconds")

            conn.execute("""
                UPDATE tickets
                SET troubleshooting = ?,
                    updated_at = ?
                WHERE customer_id = ? AND ticket_id = ?
            """, (
                updated_history,
                now,
                customer_id,
                ticket_id
            ))

        return True

    # ---------------- CLEAN OLD DUPLICATES ----------------

    def clean_duplicate_troubleshooting(
        self, customer_id, ticket_id=None
    ):
        tickets = self.get_tickets(customer_id)
        total_removed = 0

        for ticket in tickets:

            if ticket_id and ticket["ticket_id"] != ticket_id:
                continue

            history = ticket.get("troubleshooting", "")

            if not history.strip():
                continue

            entries = [
                entry.strip()
                for entry in history.splitlines()
                if entry.strip()
            ]

            unique_entries = []

            for entry in entries:
                if self.is_duplicate(entry, unique_entries):
                    total_removed += 1
                else:
                    unique_entries.append(entry)

            if len(unique_entries) != len(entries):

                cleaned_history = "\n".join(unique_entries)

                now = datetime.now().isoformat(timespec="seconds")

                with self.connect() as conn:
                    conn.execute("""
                        UPDATE tickets
                        SET troubleshooting = ?,
                            updated_at = ?
                        WHERE customer_id = ?
                        AND ticket_id = ?
                    """, (
                        cleaned_history,
                        now,
                        customer_id,
                        ticket["ticket_id"]
                    ))

        return total_removed

    # ---------------- RESOLVE TICKET ----------------

    def resolve_ticket(self, customer_id, ticket_id, resolution):

        now = datetime.now().isoformat(timespec="seconds")

        with self.connect() as conn:
            cursor = conn.execute("""
                UPDATE tickets
                SET resolution = ?,
                    status = 'Resolved',
                    updated_at = ?
                WHERE customer_id = ? AND ticket_id = ?
            """, (
                resolution, now, customer_id, ticket_id
            ))

        return cursor.rowcount > 0
