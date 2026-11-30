import time
from pathlib import Path
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_qdrant import QdrantVectorStore

load_dotenv()

pdf_path = Path(__file__).parent / "xpulse_210_user_manual.pdf"

loader = PyPDFLoader(str(pdf_path))
docs = loader.load()

text_splitter = RecursiveCharacterTextSplitter(chunk_size=2000, chunk_overlap=200)
chunks = text_splitter.split_documents(documents=docs)

embedding_model = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001"
)

batch_size = 80
print(f"Total chunks to index: {len(chunks)}")

# Index the first batch and create the collection
vector_store = QdrantVectorStore.from_documents(
    documents=chunks[:batch_size],
    embedding=embedding_model,
    url="http://localhost:6333/",
    collection_name="xpulse_210_user_manual",
)
print(f"Indexed chunks 0 to {min(batch_size, len(chunks))}")

# Index remaining batches with a cooldown
for i in range(batch_size, len(chunks), batch_size):
    print("Waiting 65 seconds for Gemini rate limit to reset...")
    time.sleep(65)
    batch = chunks[i : i + batch_size]
    vector_store.add_documents(batch)
    print(f"Indexed chunks {i} to {i + len(batch)}")

print("Indexing is done...")