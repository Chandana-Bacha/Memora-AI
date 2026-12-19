
from memory import MemoraMemory

memory = MemoraMemory()

try:
    result = memory.invalidate_memory(
        "b8fb0d45-4453-46f8-927c-6e5541a3171d",
        "Testing Memora memory management"
    )

    print("Memory invalidated successfully!")
    print(result)

except Exception as e:
    print("Error:", e)

finally:
    memory.close()
