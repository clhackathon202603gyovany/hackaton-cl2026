from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

project_endpoint = "https://gsantos-project-resource.services.ai.azure.com/api/projects/gsantos-project"
project_client = AIProjectClient(
    credential=DefaultAzureCredential(),
    endpoint=project_endpoint
)


try:
    # Get an OpenAI-compatible client
    openai_client = project_client.get_openai_client()


    # Start with initial message
    conversation_history = [
        {"type": "message", "role": "user", "content": "What is machine learning?"}
    ]
    
    # First response
    response1 = openai_client.responses.create(
        model="gpt-5.2",
        input=conversation_history
    )
    
    print("Assistant:", response1.output_text)
    
    # Add assistant response to history
    conversation_history += response1.output
    
    # Add new user message
    conversation_history.append({
        "type": "message",
        "role": "user", 
        "content": "Can you give me an example?"
    })
    
    # Second response with full history
    response2 = openai_client.responses.create(
        model="gpt-5.2",
        input=conversation_history
    )
    
    print("Assistant:", response2.output_text)

except Exception as ex:
    print(f"Error: {ex}")