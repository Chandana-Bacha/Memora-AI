
import os
import json
import re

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

        self.groq = Groq(
            api_key=os.getenv("GROQ_API_KEY")
        )

        self.memory = MemoraMemory(bank_id=bank_id)
        self.memory.setup()

        self.ticket_manager = TicketManager()

        self.model = "openai/gpt-oss-120b"
        self.history = []

    # Check whether Groq is rate limited
    def is_rate_limited(self, error):

        message = str(error).lower()

        return (
            "429" in message
            or "rate_limit" in message
            or "requests per day" in message
        )

    # Parse JSON returned by AI
    def parse_json(self, result):

        result = result.strip()

        if result.startswith("```"):
            result = re.sub(r"^```(?:json)?\s*", "", result)
            result = re.sub(r"\s*```$", "", result)

        return json.loads(result)

    # Detect and create a new support ticket
    def detect_new_ticket(self, user_message):

        try:
            existing_tickets = self.ticket_manager.get_tickets(
                self.customer_id
            )

            active_tickets = [
                ticket for ticket in existing_tickets
                if ticket["status"] in ["Open", "In Progress"]
            ]

            active_context = "\n".join(
                f"Ticket: {ticket['ticket_id']} | "
                f"Issue: {ticket['issue']} | "
                f"Status: {ticket['status']}"
                for ticket in active_tickets
            )

            response = self.groq.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"""
Identify whether the customer's latest message reports
a new technical or product problem.

Existing active tickets:
{active_context or "No active tickets."}

Rules:
- Create a ticket for a clearly reported new problem.
- Do not create duplicates for issues already covered
  by an active ticket.
- A recurring problem may get a new ticket if its
  previous ticket is resolved.
- Do not create tickets for greetings, general questions,
  or answers to troubleshooting questions.
- Do not invent problems.

Return ONLY JSON:
{{
  "create_ticket": true,
  "issue": "Short issue description"
}}

If no ticket is needed:
{{
  "create_ticket": false,
  "issue": ""
}}
"""
                    },
                    {
                        "role": "user",
                        "content": user_message
                    }
                ],
                temperature=0
            )

            decision = self.parse_json(
                response.choices[0].message.content
            )

            issue = decision.get("issue", "")

            if (
                decision.get("create_ticket") is True
                and isinstance(issue, str)
                and issue.strip()
            ):

                ticket_id = self.ticket_manager.create_ticket(
                    self.customer_id,
                    issue.strip()
                )

                self.memory.save_memory(
                    f"Customer reported: {issue.strip()}. "
                    f"Ticket created: {ticket_id}. Status: Open."
                )

                return ticket_id, issue.strip()

        except Exception as e:
            print("Ticket detection error:", e)

        return None, None

    # Track troubleshooting without duplicates
    def track_troubleshooting(self, user_message):

        try:
            from difflib import SequenceMatcher

            tickets = self.ticket_manager.get_tickets(
                self.customer_id
            )

            active_tickets = [
                ticket for ticket in tickets
                if ticket["status"] in ["Open", "In Progress"]
            ]

            if not active_tickets:
                return

            ticket_context = "\n".join(
                f"""
Ticket ID: {ticket['ticket_id']}
Issue: {ticket['issue']}
Status: {ticket['status']}
Previous troubleshooting:
{ticket['troubleshooting'] or 'None'}
"""
                for ticket in active_tickets
            )

            response = self.groq.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"""
You identify useful troubleshooting information
from a customer's latest message.

ACTIVE CUSTOMER TICKETS:
{ticket_context}

RECENT CONVERSATION:
{json.dumps(self.history[-6:], ensure_ascii=False)}

Save useful factual details about:
- Device and software
- Symptoms
- Troubleshooting attempted
- Results
- Successful or failed solutions

Do not save guesses, unrelated messages or duplicates.
Do not mark tickets resolved.

Return ONLY JSON:
{{
  "save": true,
  "ticket_id": "EXACT_TICKET_ID",
  "note": "Useful factual information"
}}

If nothing should be saved:
{{
  "save": false,
  "ticket_id": "",
  "note": ""
}}
"""
                    },
                    {
                        "role": "user",
                        "content": user_message
                    }
                ],
                temperature=0
            )

            decision = self.parse_json(
                response.choices[0].message.content
            )

            if decision.get("save") is not True:
                return

            ticket_id = decision.get("ticket_id")
            note = decision.get("note")

            valid_ticket_ids = {
                ticket["ticket_id"] for ticket in active_tickets
            }

            if (
                ticket_id not in valid_ticket_ids
                or not isinstance(note, str)
                or not note.strip()
            ):
                return

            note = " ".join(note.split())

            ticket = self.ticket_manager.get_ticket(
                self.customer_id,
                ticket_id
            )

            if not ticket:
                return

            def normalize(value):
                value = value.casefold()
                value = re.sub(r"[^\w\s]", " ", value)
                return re.findall(r"\w+", value)

            new_words = normalize(note)
            old_words = normalize(
                ticket.get("troubleshooting", "")
            )

            if not new_words:
                return

            duplicate_found = False

            min_size = max(1, int(len(new_words) * 0.7))
            max_size = min(
                len(old_words),
                max(min_size, int(len(new_words) * 1.3) + 2)
            )

            for size in range(min_size, max_size + 1):

                for start in range(len(old_words) - size + 1):

                    old_window = old_words[start:start + size]

                    similarity = SequenceMatcher(
                        None,
                        " ".join(new_words),
                        " ".join(old_window)
                    ).ratio()

                    old_set = set(old_window)
                    new_set = set(new_words)

                    overlap = (
                        len(old_set.intersection(new_set))
                        / max(1, min(len(old_set), len(new_set)))
                    )

                    if similarity >= 0.78 or overlap >= 0.80:
                        duplicate_found = True
                        break

                if duplicate_found:
                    break

            if duplicate_found:
                print(
                    f"Duplicate troubleshooting skipped: {ticket_id}"
                )
                return

            saved = self.ticket_manager.add_troubleshooting(
                self.customer_id,
                ticket_id,
                note
            )

            if saved:
                self.memory.save_memory(
                    f"Troubleshooting update for ticket "
                    f"{ticket_id}: {note}"
                )

        except Exception as e:
            print("Troubleshooting tracking error:", e)

    # Extract long-term customer memories
    def extract_memories(self, user_message):

        try:
            response = self.groq.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": """
Extract useful long-term customer support facts.

Only extract facts explicitly provided by the customer.

Include:
- Technical environment
- Current or recurring issues
- Troubleshooting attempted
- Successful or failed solutions
- Explicit customer frustration or satisfaction

Never invent facts.
Never store passwords, API keys or payment details.
Ignore greetings and unrelated conversation.

Return ONLY a valid JSON array of strings.
If there are no useful facts, return [].
"""
                    },
                    {
                        "role": "user",
                        "content": user_message
                    }
                ],
                temperature=0
            )

            facts = self.parse_json(
                response.choices[0].message.content
            )

            if isinstance(facts, list):
                for fact in facts:
                    if isinstance(fact, str) and fact.strip():
                        self.memory.save_memory(fact.strip())

        except Exception as e:
            print("Memory extraction error:", e)

    # Detect confirmed ticket resolutions
    def detect_resolution(self, user_message):

        try:
            tickets = self.ticket_manager.get_tickets(
                self.customer_id
            )

            active_tickets = [
                ticket for ticket in tickets
                if ticket["status"] in ["Open", "In Progress"]
            ]

            if not active_tickets:
                return None, None

            ticket_context = "\n".join(
                f"""
Ticket ID: {ticket['ticket_id']}
Issue: {ticket['issue']}
Status: {ticket['status']}
Troubleshooting:
{ticket['troubleshooting']}
"""
                for ticket in active_tickets
            )

            response = self.groq.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"""
Identify confirmed customer support resolutions.

ACTIVE TICKETS:
{ticket_context}

RECENT CONVERSATION:
{json.dumps(self.history[-8:], ensure_ascii=False)}

LATEST CUSTOMER MESSAGE:
{user_message}

Only resolve a ticket if the customer clearly confirms
that the issue is fixed.

Do not resolve based only on a suggested or attempted step.
Never invent a resolution.
Select only an active ticket belonging to this customer.

Return ONLY JSON:
{{
  "resolved": true,
  "ticket_id": "EXACT_TICKET_ID",
  "resolution": "Confirmed successful solution"
}}

If there is no clear confirmation:
{{
  "resolved": false,
  "ticket_id": "",
  "resolution": ""
}}
"""
                    },
                    {
                        "role": "user",
                        "content": user_message
                    }
                ],
                temperature=0
            )

            decision = self.parse_json(
                response.choices[0].message.content
            )

            if decision.get("resolved") is not True:
                return None, None

            ticket_id = decision.get("ticket_id")
            resolution = decision.get("resolution")

            valid_ticket_ids = {
                ticket["ticket_id"] for ticket in active_tickets
            }

            if (
                ticket_id not in valid_ticket_ids
                or not isinstance(resolution, str)
                or not resolution.strip()
            ):
                return None, None

            success = self.ticket_manager.resolve_ticket(
                self.customer_id,
                ticket_id,
                resolution.strip()
            )

            if success:
                self.memory.save_memory(
                    f"Support ticket {ticket_id} was resolved. "
                    f"Successful solution: {resolution.strip()}"
                )

                return ticket_id, resolution.strip()

        except Exception as e:
            print("Resolution detection error:", e)

        return None, None

    # Retrieve customer ticket history
    def get_ticket_context(self):

        tickets = self.ticket_manager.get_tickets(
            self.customer_id
        )

        if not tickets:
            return "No previous support tickets found."

        ticket_details = []

        for ticket in tickets:

            details = f"""
Ticket ID: {ticket['ticket_id']}
Issue: {ticket['issue']}
Status: {ticket['status']}
Troubleshooting:
{ticket['troubleshooting'] or 'No troubleshooting recorded.'}
Resolution:
{ticket['resolution'] or 'Not resolved yet.'}
"""
            ticket_details.append(details)

        return "\n".join(ticket_details)

    # Main customer support chat
    def chat(self, user_message):

        # Retrieve ticket and memory information first
        try:
            memories = self.memory.search_memory(user_message)

            memory_context = "\n".join(
                item.text for item in memories.results
            )

        except Exception as e:
            print("Memory search error:", e)
            memory_context = "Memory temporarily unavailable."

        try:
            ticket_context = self.get_ticket_context()
        except Exception as e:
            print("Ticket retrieval error:", e)
            ticket_context = "Ticket history temporarily unavailable."

        # If Groq is unavailable, don't call it repeatedly.
        # Keep existing ticket and memory data accessible.
        try:
            new_ticket_id, new_ticket_issue = (
                self.detect_new_ticket(user_message)
            )

            resolved_ticket_id = None
            resolution = None

            if not new_ticket_id:
                resolved_ticket_id, resolution = (
                    self.detect_resolution(user_message)
                )

                if not resolved_ticket_id:
                    self.track_troubleshooting(user_message)

            ticket_notice = ""

            if new_ticket_id:
                ticket_notice = (
                    f"New ticket created: {new_ticket_id}. "
                    f"Issue: {new_ticket_issue}"
                )

            elif resolved_ticket_id:
                ticket_notice = (
                    f"Ticket resolved: {resolved_ticket_id}. "
                    f"Resolution: {resolution}"
                )

            messages = [
                {
                    "role": "system",
                    "content": f"""
You are Memora, a long-term-memory customer support agent.

Customer: {self.customer_id}

CUSTOMER LONG-TERM MEMORY:
{memory_context or "No relevant memories found."}

CUSTOMER SUPPORT TICKET HISTORY:
{ticket_context}

TICKET UPDATE:
{ticket_notice or "No ticket status change occurred."}

Rules:
- Never ask customers to repeat remembered information.
- Use relevant previous tickets and memories.
- Never invent customer history or results.
- Never reveal another customer's information.
- Never claim an action was completed without confirmation.
- Never claim an issue is resolved without confirmation.
- Never repeat failed troubleshooting without a reason.
- Ask only one diagnostic question when needed.
- Give only one troubleshooting action per response.
- Stop and wait for the customer's answer.
- Never recommend a driver download without identifying
  the adapter or laptop model.
- Be concise, friendly and professional.
"""
                }
            ]

            messages.extend(self.history)

            messages.append({
                "role": "user",
                "content": user_message
            })

            response = self.groq.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7
            )

            answer = response.choices[0].message.content

            self.history.append({
                "role": "user",
                "content": user_message
            })

            self.history.append({
                "role": "assistant",
                "content": answer
            })

            self.history = self.history[-10:]

            try:
                self.extract_memories(user_message)
            except Exception as e:
                print("Memory extraction error:", e)

            return answer

        except Exception as error:

            print("Chat processing error:", error)

            if self.is_rate_limited(error):
                return (
                    "Groq's daily API request limit has been reached. "
                    "I'm temporarily unable to generate an AI response. "
                    "Your existing support tickets and saved memories "
                    "are still available in their respective sections. "
                    "Please try the AI chat again after your quota resets."
                )

            return (
                "I'm temporarily unable to process your request due "
                "to a technical issue. Your existing support tickets "
                "and saved memories remain available."
            )

    # Close memory connection
    def close(self):
        self.memory.close()






