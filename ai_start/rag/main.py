from langchain_google_genai import GoogleGenerativeAIEmbeddings
from dotenv import load_dotenv
from langchain_qdrant import QdrantVectorStore
from google import genai
from google.genai import errors, types

load_dotenv()

client = genai.Client()

embedding_model = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001"
)

vector_store = QdrantVectorStore.from_existing_collection(
    url="http://localhost:6333/",
    collection_name="xpulse_210_user_manual",
    embedding=embedding_model,
)


user_query = input("Ask me: ")

search_results = vector_store.similarity_search(query=user_query)

context = "\n\n\n".join([f"Page Content: {result.page_content}\nPage Number: {result.metadata['page_label']}\nFile Location: {result.metadata['source']}" for result in search_results])

SYSTEM_PROMPT = f"""
You are a helpfull AI Assistant who answeres user query based on the available context retrieved from a PDF file along with page_contents and page number.

 You should only ans the user based on the following context and navigate the user to open the right page number to know more.

 Context:
 {context}
"""

chats = [
    types.Content(role="user", parts=[types.Part.from_text(text=user_query)]),
]

response = client.models.generate_content(
                model="gemini-3.5-flash-lite",  # or switch to "gemini-3.6-flash"
                contents=chats,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    temperature=0.2,
                ),
            )

chats.append(
    types.Content(role="model", parts=[types.Part.from_text(text=response.text)])
)

print(f"Hello, \n {response.text}")

print("\n--- Chat History ---")
for message in chats:
    for part in message.parts:
        print(f"{message.role.upper()}: {part.text}\n")