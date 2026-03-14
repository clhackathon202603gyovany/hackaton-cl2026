from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

project_client = AIProjectClient(
    endpoint="https://gsantos-hackaton26-resource.services.ai.azure.com/api/projects/gsantos-hackaton26",
    credential=DefaultAzureCredential(),
)
openai_client = project_client.get_openai_client()

VECTOR_STORE_ID = "vs_khpppWF0g1W4aHwZYAykAMsH"

# Test: Direct model call with file_search + vector store (no agent_reference)
print("=== Test: Direct model + file_search + vector store ===")
response = openai_client.responses.create(
    model="gpt-4.1",
    input=[{"role": "user", "content": "What is in the Friday Finish newsletter? Summarize the content from the document."}],
    tools=[{"type": "file_search", "vector_store_ids": [VECTOR_STORE_ID]}],
)

print("Response:")
print(response.output_text)
print()
print("Output items:")
for item in response.output:
    item_type = getattr(item, "type", "unknown")
    print(f"  Type: {item_type}")
    if hasattr(item, "content"):
        for c in item.content:
            c_type = getattr(c, "type", "?")
            print(f"    Content type: {c_type}")
            if hasattr(c, "annotations"):
                for a in c.annotations:
                    print(f"    Annotation: {a}")
print()
print("Usage:", response.usage)
