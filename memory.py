


import os
import requests

from types import SimpleNamespace
from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()


class MemoraMemory:

    def __init__(self, bank_id="memora"):
        self.bank_id = bank_id

        self.client = Hindsight(
            base_url=os.getenv("HINDSIGHT_BASE_URL"),
            api_key=os.getenv("HINDSIGHT_API_KEY")
        )

    # Create memory bank
    def setup(self):
        try:
            self.client.create_bank(
                bank_id=self.bank_id,
                name="Memora Long Term Memory"
            )
            print("Memory bank created!")

        except Exception as e:
            print("Bank setup:", e)

    # Save a memory
    def save_memory(self, text):
        return self.client.retain(
            bank_id=self.bank_id,
            content=text
        )

    # Search memories
    def search_memory(self, query):
        return self.client.recall(
            bank_id=self.bank_id,
            query=query
        )

    # Reflect on memories
    def reflect(self, query):
        return self.client.reflect(
            bank_id=self.bank_id,
            query=query
        )

    # List saved memories using REST API
    def list_memories(self):
        base_url = os.getenv("HINDSIGHT_BASE_URL").rstrip("/")
        api_key = os.getenv("HINDSIGHT_API_KEY")

        url = (
            f"{base_url}/v1/default/banks/"
            f"{self.bank_id}/memories/list"
        )

        headers = {
            "Authorization": f"Bearer {api_key}"
        }

        response = requests.get(
            url,
            headers=headers,
            params={
                "limit": 100,
                "offset": 0
            },
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        return SimpleNamespace(
            items=[
                SimpleNamespace(**item)
                for item in data.get("items", [])
            ]
        )

    # Invalidate a memory
    def invalidate_memory(self, memory_id, reason="Duplicate memory"):
        base_url = os.getenv("HINDSIGHT_BASE_URL").rstrip("/")
        api_key = os.getenv("HINDSIGHT_API_KEY")

        url = (
            f"{base_url}/v1/default/banks/"
            f"{self.bank_id}/memories/{memory_id}"
        )

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        response = requests.patch(
            url,
            headers=headers,
            json={
                "state": "invalidated",
                "reason": reason
            },
            timeout=30
        )

        response.raise_for_status()
        return response.json()

    # Edit a memory
    def edit_memory(self, memory_id, new_text):
        base_url = os.getenv("HINDSIGHT_BASE_URL").rstrip("/")
        api_key = os.getenv("HINDSIGHT_API_KEY")

        url = (
            f"{base_url}/v1/default/banks/"
            f"{self.bank_id}/memories/{memory_id}"
        )

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        response = requests.patch(
            url,
            headers=headers,
            json={
                "text": new_text,
                "reason": "Edited by user through Memora dashboard"
            },
            timeout=30
        )

        response.raise_for_status()
        return response.json()

    # Close client
    def close(self):
        self.client.close()
