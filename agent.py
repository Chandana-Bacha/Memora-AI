
import os
import json
import re
from difflib import SequenceMatcher

from dotenv import load_dotenv
from groq import Groq

from memory import MemoraMemory
from tickets import TicketManager

load_dotenv()


class MemoraAgent:

    def __init__(self, customer_id):

        customer_id = customer_id.strip().upper()

        if not re.fullmatch(r"[A-Z0-9_-]{1,40}", customer_id):
            raise ValueError("Invalid customer ID.")

        self.customer_id = customer_id
        bank_id = f"memora_{customer_id.lower()}"

        api_key = os.getenv("GROQ_API_KEY")
        self.groq = Groq(api_key=api_key) if api_key else None

        self.memory = MemoraMemory(bank_id=bank_id)
        self.memory.setup()

        self.ticket_manager = TicketManager()

        self.model = "openai/gpt-oss-20b"
        self.history = []

    # --------------------------------------------------
    # BASIC HELPERS
    # --------------------------------------------------

    def is_rate_limited(self, error):

        message = str(error).lower()

        return (
            "429" in message
            or "rate_limit" in message
            or "rate limit" in message
            or "requests per day" in message
            or "tokens per day" in message
            or "quota" in message
        )

    def parse_json(self, result):

        result = result.strip()

        if result.startswith("```"):
            result = re.sub(r"^```(?:json)?\s*", "", result)
            result = re.sub(r"\s*```$", "", result)

        try:
            return json.loads(result)

        except json.JSONDecodeError:

            start = result.find("{")
            end = result.rfind("}")

            if start != -1 and end > start:
                return json.loads(result[start:end + 1])

            raise

    def get_all_tickets(self):

        try:
            return self.ticket_manager.get_tickets(
                self.customer_id
            ) or []

        except Exception as error:
            print("Ticket retrieval error:", error)
            return []

    def get_ticket_context(self):

        tickets = self.get_all_tickets()

        if not tickets:
            return "No previous support tickets found."

        ticket_details = []

        for ticket in tickets:

            details = f"""
Ticket ID: {ticket['ticket_id']}
Issue: {ticket['issue']}
Status: {ticket['status']}
Troubleshooting:
{ticket.get('troubleshooting') or 'No troubleshooting recorded.'}
Resolution:
{ticket.get('resolution') or 'Not resolved yet.'}
"""

            ticket_details.append(details)

        return "\n".join(ticket_details)

    def get_memory_context(self, user_message):

        try:

            memories = self.memory.search_memory(user_message)
            results = getattr(memories, "results", [])

            return "\n".join(
                item.text
                for item in results
                if getattr(item, "text", None)
            )

        except Exception as error:

            print("Memory search error:", error)
            return "Memory temporarily unavailable."

    def save_memory_safely(self, fact):

        if not isinstance(fact, str) or not fact.strip():
            return

        try:
            self.memory.save_memory(fact.strip())

        except Exception as error:
            print("Memory save error:", error)

    # --------------------------------------------------
    # NORMALIZATION AND DUPLICATE DETECTION
    # --------------------------------------------------

    def normalize(self, value):

        value = str(value or "").casefold()
        value = re.sub(r"[^a-z0-9]+", " ", value)

        return re.sub(r"\s+", " ", value).strip()

    def action_category(self, note):

        text = self.normalize(note)

        patterns = {
            "router_restart": [
                "restart router",
                "restarted router",
                "router restarted",
                "reboot router",
                "rebooted router"
            ],

            "power_saving": [
                "power saving",
                "power management",
                "allow the computer to turn off",
                "turn off this device to save power"
            ],

            "hardware_acceleration": [
                "hardware acceleration"
            ]
        }

        for category, phrases in patterns.items():

            if any(
                self.normalize(phrase) in text
                for phrase in phrases
            ):
                return category

        return None

    def deduplicate_history(self, history):

        if not history:
            return "No troubleshooting recorded."

        entries = []
        seen = set()

        for line in str(history).splitlines():

            line = " ".join(line.split())

            if not line:
                continue

            normalized = self.normalize(line)

            if not normalized or normalized in seen:
                continue

            seen.add(normalized)
            entries.append(line)

        return "\n".join(entries) or "No troubleshooting recorded."

    def save_troubleshooting(
        self,
        ticket_id,
        note,
        active_tickets
    ):

        if not isinstance(ticket_id, str):
            return

        if not isinstance(note, str) or not note.strip():
            return

        valid_ids = {
            ticket["ticket_id"]
            for ticket in active_tickets
        }

        if ticket_id not in valid_ids:
            return

        note = " ".join(note.split())

        ticket = self.ticket_manager.get_ticket(
            self.customer_id,
            ticket_id
        )

        if not ticket:
            return

        old_text = ticket.get("troubleshooting") or ""

        old_entries = [
            " ".join(line.split())
            for line in old_text.splitlines()
            if line.strip()
        ]

        new_normalized = self.normalize(note)

        if not new_normalized:
            return

        for old_note in old_entries:

            old_normalized = self.normalize(old_note)

            if not old_normalized:
                continue

            if (
                new_normalized == old_normalized
                or new_normalized in old_normalized
                or old_normalized in new_normalized
            ):

                print("Duplicate troubleshooting entry skipped.")
                return

            if SequenceMatcher(
                None,
                old_normalized,
                new_normalized
            ).ratio() >= 0.85:

                print("Similar troubleshooting entry skipped.")
                return

        new_category = self.action_category(note)

        if new_category:

            for old_note in old_entries:

                if self.action_category(old_note) == new_category:

                    print(
                        "Repeated troubleshooting action skipped:",
                        new_category
                    )

                    return

        saved = self.ticket_manager.add_troubleshooting(
            self.customer_id,
            ticket_id,
            note
        )

        if saved:

            self.save_memory_safely(
                f"Troubleshooting update for ticket "
                f"{ticket_id}: {note}"
            )

    # --------------------------------------------------
    # TICKET AND MEMORY UPDATES
    # --------------------------------------------------

    def apply_ticket_updates(self, decision, active_tickets):

        notices = []

        create_ticket = decision.get("create_ticket") is True
        issue = decision.get("issue", "")

        if create_ticket and isinstance(issue, str) and issue.strip():

            active_issues = [
                ticket["issue"].casefold()
                for ticket in active_tickets
            ]

            proposed_issue = issue.strip().casefold()

            duplicate = any(
                proposed_issue in old_issue
                or old_issue in proposed_issue
                or SequenceMatcher(
                    None,
                    proposed_issue,
                    old_issue
                ).ratio() >= 0.82
                for old_issue in active_issues
            )

            if not duplicate:

                try:

                    ticket_id = self.ticket_manager.create_ticket(
                        self.customer_id,
                        issue.strip()
                    )

                    notices.append(
                        f"New support ticket created: "
                        f"{ticket_id} — {issue.strip()}."
                    )

                    self.save_memory_safely(
                        f"Customer reported: {issue.strip()}. "
                        f"Ticket created: {ticket_id}. Status: Open."
                    )

                except Exception as error:
                    print("Ticket creation error:", error)

        resolved = decision.get("resolved") is True
        ticket_id = decision.get("resolution_ticket_id")
        resolution = decision.get("resolution", "")

        valid_ids = {
            ticket["ticket_id"]
            for ticket in active_tickets
        }

        if (
            resolved
            and isinstance(ticket_id, str)
            and ticket_id in valid_ids
            and isinstance(resolution, str)
            and resolution.strip()
        ):

            try:

                success = self.ticket_manager.resolve_ticket(
                    self.customer_id,
                    ticket_id,
                    resolution.strip()
                )

                if success:

                    notices.append(
                        f"Ticket {ticket_id} has been marked resolved."
                    )

                    self.save_memory_safely(
                        f"Support ticket {ticket_id} was resolved. "
                        f"Successful solution: {resolution.strip()}"
                    )

            except Exception as error:
                print("Ticket resolution error:", error)

        troubleshooting = decision.get("troubleshooting", {})

        if isinstance(troubleshooting, dict):

            self.save_troubleshooting(
                troubleshooting.get("ticket_id", ""),
                troubleshooting.get("note", ""),
                active_tickets
            )

        facts = decision.get("memories", [])

        if isinstance(facts, list):

            for fact in facts[:5]:

                if isinstance(fact, str) and len(fact) <= 500:
                    self.save_memory_safely(fact)

        return notices

    # --------------------------------------------------
    # TICKET MATCHING
    # --------------------------------------------------

    def find_best_ticket(self, message, tickets):

        def words(value):

            value = str(value or "").lower()
            value = value.replace("wi-fi", "wifi")
            value = value.replace("wi fi", "wifi")

            result = set(
                re.findall(r"[a-z0-9]+", value)
            )

            stop_words = {
                "the", "is", "a", "an", "and", "or", "to",
                "my", "i", "it", "in", "on", "what", "how",
                "was", "were", "with", "for", "of", "do",
                "does", "did", "me", "you", "this", "that",
                "last", "time", "before", "worked", "problem",
                "laptop", "computer", "issue"
            }

            return result - stop_words

        message_words = words(message)

        best_ticket = None
        best_score = 0

        for ticket in tickets:

            issue_words = words(ticket.get("issue", ""))

            if not issue_words:
                continue

            common_words = message_words & issue_words

            score = len(common_words) / max(len(issue_words), 1)

            if score > best_score:

                best_score = score
                best_ticket = ticket

        return best_ticket if best_score > 0 else None

    # --------------------------------------------------
    # FALLBACK NEW-ISSUE DETECTION
    # --------------------------------------------------

    def looks_like_new_issue(self, message):

        text = message.casefold().strip()

        # Avoid creating tickets for questions.
        if re.match(
            r"^(what|how|why|when|where|who|can you|could you|"
            r"do you|does|is there|tell me)",
            text
        ):
            return False

        issue_indicators = [
            "draining quickly",
            "draining very quickly",
            "battery is draining",
            "battery draining very quickly",
            "battery is draining very quickly",
            "battery drains",
            "battery draining",
            "not charging",
            "won't charge",
            "will not charge",
            "overheating",
            "getting too hot",
            "keeps disconnecting",
            "keeps crashing",
            "not working",
            "doesn't work",
            "does not work",
            "very slow",
            "screen flickering",
            "blue screen",
            "error message",
            "cannot connect",
            "can't connect",
            "unable to connect",
            "not turning on"
        ]

        return any(
            phrase in text for phrase in issue_indicators
        )

    # --------------------------------------------------
    # FALLBACK MODE
    # --------------------------------------------------

    def fallback_response(self, user_message):

        tickets = self.get_all_tickets()
        message = user_message.lower()

        # Previous successful solution questions.

        asks_previous_solution = any(
            phrase in message
            for phrase in [
                "what worked last time",
                "what worked before",
                "previous solution",
                "last solution",
                "how did we fix",
                "how was it fixed",
                "what fixed it"
            ]
        )

        if asks_previous_solution:

            resolved_tickets = [
                ticket for ticket in tickets
                if ticket.get("status", "").casefold() == "resolved"
                and ticket.get("resolution")
            ]

            matching_ticket = self.find_best_ticket(
                user_message,
                resolved_tickets
            )

            if matching_ticket:

                return (
                    "I'm currently using Memora's fallback mode "
                    "because the AI service is unavailable.\n\n"
                    "I found a previous resolved support ticket:\n\n"
                    f"Ticket: {matching_ticket['ticket_id']}\n"
                    f"Issue: {matching_ticket['issue']}\n"
                    f"Successful solution: "
                    f"{matching_ticket['resolution']}\n\n"
                    "This solution worked previously, but it does "
                    "not guarantee the same fix will work for your "
                    "current issue."
                )

            return (
                "I'm currently using fallback mode because the "
                "AI service is unavailable.\n\n"
                "I couldn't find a matching resolved ticket in "
                "your support history."
            )

        active_tickets = [
            ticket for ticket in tickets
            if ticket.get("status", "").casefold()
            in ["open", "in progress"]
        ]

        matching_ticket = self.find_best_ticket(
            user_message,
            active_tickets
        )

        # No matching ticket: check for a new issue.

        if not matching_ticket:

            if self.looks_like_new_issue(user_message):

                issue = user_message.strip().rstrip(".!?")

                duplicate = any(
                    SequenceMatcher(
                        None,
                        self.normalize(issue),
                        self.normalize(ticket.get("issue", ""))
                    ).ratio() >= 0.75
                    for ticket in active_tickets
                )

                if not duplicate:

                    try:

                        new_ticket_id = self.ticket_manager.create_ticket(
                            self.customer_id,
                            issue
                        )

                        self.save_memory_safely(
                            f"Customer reported: {issue}. "
                            f"Ticket created: {new_ticket_id}. "
                            f"Status: Open."
                        )

                        return (
                            "I'm currently using Memora's fallback "
                            "mode because the AI service is unavailable.\n\n"
                            "I detected a new support issue and created "
                            "a ticket successfully.\n\n"
                            f"Ticket ID: {new_ticket_id}\n"
                            f"Issue: {issue}\n"
                            "Status: Open\n\n"
                            "Your issue has been recorded. AI-powered "
                            "troubleshooting is temporarily unavailable, "
                            "but your ticket is saved."
                        )

                    except Exception as error:

                        print(
                            "Fallback ticket creation error:",
                            error
                        )

            return (
                "Memora is currently in fallback mode because the "
                "AI service is unavailable.\n\n"
                "Your saved memories and support tickets are safe. "
                "I can still access your existing support history, "
                "but AI-powered troubleshooting is temporarily "
                "unavailable. Please try again when the AI service "
                "is available."
            )

        # Existing active ticket.

        history = matching_ticket.get("troubleshooting") or ""

        clean_history = self.deduplicate_history(history)

        history_normalized = self.normalize(history)

        driver_update_suggested = any(
            self.normalize(phrase) in history_normalized
            for phrase in [
                "suggested updating the wi-fi adapter driver",
                "suggested updating the wifi adapter driver",
                "suggested updating the driver",
                "update the wi-fi driver",
                "update the wifi driver",
                "updating the wi-fi driver",
                "updating the wifi driver"
            ]
        )

        driver_update_completed = any(
            self.normalize(phrase) in history_normalized
            for phrase in [
                "successfully updated the wi-fi driver",
                "successfully updated the wifi driver",
                "driver update completed",
                "updated the wi-fi adapter driver",
                "updated the wifi adapter driver"
            ]
        )

        agrees_to_update = any(
            phrase in message
            for phrase in [
                "yes",
                "let's update",
                "lets update",
                "update the driver",
                "update my driver",
                "proceed with the update",
                "go ahead",
                "sure",
                "okay",
                "ok"
            ]
        )

        if (
            driver_update_suggested
            and not driver_update_completed
            and agrees_to_update
        ):

            return (
                "I'm currently using Memora's fallback mode because "
                "the AI service is unavailable.\n\n"
                "Your previous Wi-Fi issue was resolved by updating "
                "the Wi-Fi adapter driver and reconnecting to the "
                "network.\n\n"
                "Before we proceed, could you share your laptop's "
                "manufacturer and model, or the Wi-Fi adapter name "
                "shown in Device Manager?\n\n"
                "I'll use that information to help identify the "
                "correct driver. We have not recorded a completed "
                "driver update on your current ticket."
            )

        if driver_update_suggested and not driver_update_completed:

            return (
                "I'm currently in fallback mode because the AI "
                "service is unavailable.\n\n"
                f"I found your active ticket: "
                f"{matching_ticket['ticket_id']} — "
                f"{matching_ticket['issue']}.\n\n"
                "Your previous Wi-Fi issue was resolved by updating "
                "the Wi-Fi adapter driver. In your current ticket, "
                "the recorded router restarts and power-saving "
                "setting change did not fix the problem.\n\n"
                "The next suggested step is to identify your Wi-Fi "
                "adapter before choosing a driver.\n\n"
                "Could you share your laptop manufacturer and model, "
                "or the Wi-Fi adapter name from Device Manager?\n\n"
                "No driver update has been recorded as completed."
            )

        return (
            "I'm currently in fallback mode because the AI "
            "service is unavailable.\n\n"
            f"I found your existing support ticket:\n"
            f"Ticket: {matching_ticket['ticket_id']}\n"
            f"Issue: {matching_ticket['issue']}\n"
            f"Status: {matching_ticket['status']}\n\n"
            "Previously recorded troubleshooting:\n"
            f"{clean_history}\n\n"
            "I won't ask you to repeat an action already recorded "
            "in your ticket. Your ticket and memory data are safe. "
            "AI-powered troubleshooting will resume when the "
            "AI service is available."
        )

    # --------------------------------------------------
    # MAIN CHAT
    # --------------------------------------------------

    def chat(self, user_message):

        if (
            not isinstance(user_message, str)
            or not user_message.strip()
        ):
            return "Please describe your support issue."

        user_message = user_message.strip()

        if self.groq is None:
            return self.fallback_response(user_message)

        try:

            memory_context = self.get_memory_context(user_message)
            ticket_context = self.get_ticket_context()

            all_tickets = self.get_all_tickets()

            active_tickets = [
                ticket for ticket in all_tickets
                if ticket.get("status", "").casefold()
                in ["open", "in progress"]
            ]

            active_ticket_context = "\n".join(
                f"{ticket['ticket_id']} | "
                f"{ticket['issue']} | "
                f"{ticket['status']}"
                for ticket in active_tickets
            ) or "No active tickets."

            system_prompt = f"""
You are Memora, a long-term-memory customer support agent.

CUSTOMER ID:
{self.customer_id}

CUSTOMER LONG-TERM MEMORY:
{memory_context or "No relevant memories found."}

CUSTOMER TICKET HISTORY:
{ticket_context}

CURRENT ACTIVE TICKETS:
{active_ticket_context}

YOUR TASK:
Generate the customer-facing answer AND support-management
decisions in one JSON response.

CUSTOMER SUPPORT RULES:
- Never ask customers to repeat remembered information.
- Use relevant past tickets and successful solutions.
- Distinguish attempted, failed, successful and unattempted steps.
- Never claim an action was completed unless confirmed.
- Never mark an issue resolved just because a step was suggested
  or attempted.
- Resolve only when the customer clearly confirms the issue is fixed.
- Never reveal another customer's information.
- Never create a duplicate ticket for an active issue.
- A recurring issue may get a new ticket if its previous ticket
  is resolved.
- Do not create tickets for greetings or general questions.
- Save troubleshooting only when the customer reports an action
  and its result.
- Do not invent customer facts or results.
- Ask at most ONE diagnostic question.
- Give at most ONE troubleshooting action per response.
- Stop and wait for the customer's answer.
- Do not repeat a failed troubleshooting action.
- Never recommend a driver download without identifying the
  adapter or laptop model.
- Be concise, friendly and professional.

RETURN ONLY VALID JSON:

{{
  "answer": "Your response to the customer",
  "create_ticket": false,
  "issue": "",
  "resolved": false,
  "resolution_ticket_id": "",
  "resolution": "",
  "troubleshooting": {{
    "ticket_id": "",
    "note": ""
  }},
  "memories": []
}}

DECISION RULES:
1. Create tickets only for clearly reported new issues.
2. Resolution requires clear customer confirmation.
3. Ticket IDs must exactly match an active ticket.
4. Troubleshooting must describe a real customer-reported action.
5. Memories must be explicit, useful long-term facts.
6. Use false, empty strings or [] when a field does not apply.
7. Do not include Markdown fences or text outside the JSON.
"""

            messages = [
                {
                    "role": "system",
                    "content": system_prompt
                }
            ]

            messages.extend(self.history[-8:])

            messages.append({
                "role": "user",
                "content": user_message
            })

            response = self.groq.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.2,
                max_completion_tokens=3000
            )

            raw_result = response.choices[0].message.content

            decision = self.parse_json(raw_result)

            if not isinstance(decision, dict):
                raise ValueError("AI returned an invalid response.")

            answer = decision.get("answer", "")

            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("AI did not return a customer response.")

            notices = self.apply_ticket_updates(
                decision,
                active_tickets
            )

            if notices:

                answer = (
                    answer.strip()
                    + "\n\n"
                    + "\n".join(notices)
                )

            self.history.append({
                "role": "user",
                "content": user_message
            })

            self.history.append({
                "role": "assistant",
                "content": answer
            })

            self.history = self.history[-10:]

            return answer

        except Exception as error:

            print("Chat processing error:", error)

            if self.is_rate_limited(error):
                return self.fallback_response(user_message)

            return (
                "I'm temporarily unable to process your request "
                "because of a technical issue.\n\n"
                "Your saved support tickets and memories remain "
                "available. Please try again shortly."
            )

    # --------------------------------------------------
    # CLEANUP
    # --------------------------------------------------

    def close(self):

        try:
            self.memory.close()

        except Exception as error:
            print("Memory close error:", error)



