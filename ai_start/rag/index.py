from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader


pdf_path = Path(__file__).parent / "xpulse_210_user_manual.pdf"

loader = PyPDFLoader(str(pdf_path))
docs = loader.load()

print(docs[5])