
from memory import MemoraMemory

memory = MemoraMemory()

try:
    result = memory.list_memories()

    print("\nTotal memories:", result.total)
    print("\nSaved memory details:")

    for item in result.items:
        print(item)

finally:
    memory.close()
