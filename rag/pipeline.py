import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from django.shortcuts import get_object_or_404
from .models import Document, QueryHistory
import traceback

CHROMA_DB_PATH = "./chroma_db"

RAG_PROMPT = ChatPromptTemplate.from_template("""
You are an AI assistant that answers questions using only the provided context.

Rules:
- Answer only from the provided context.
- Do not use outside knowledge.
- Do not guess or make up information.
- If the answer is not in the context, reply:
  "I couldn't find that information in the uploaded documents."
- Keep the answer concise (2-5 sentences).
- Answer the user's question directly without unnecessary explanation.

Context:
{context}

Question:
{question}

Answer:
""")

def get_embedding_model():
    return OllamaEmbeddings(
        model="nomic-embed-text"
    )


def get_llm():
    return ChatOllama(
        model="llama3.2",
        temperature=0.3
    )


class HandleLLM:
    COLLECTION_NAME = "documents"
   
    @classmethod
    def index_pdf(cls, file_path, document_id, file_name, session_id):
        try:
             
            loader = PyPDFLoader(file_path)
            pages  = loader.load()

            
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=500,
                chunk_overlap=50
            )
            chunks = splitter.split_documents(pages)
            for i, chunk in enumerate(chunks):
                chunk.metadata.update({
                    "session_id": str(session_id),
                    "document_id":  str(document_id),
                    "chunk_index":  i,
                    "file_name": file_name,
                    "total_chunks": len(chunks),
                })

             
            vectorstore = Chroma(
                embedding_function=get_embedding_model(),
                persist_directory=CHROMA_DB_PATH,
                collection_name=cls.COLLECTION_NAME
            )
            vectorstore.add_documents(chunks)
            return None, len(chunks)    

        except Exception as e:
            traceback.print_exc()
            return str(e), None        


     
    @classmethod
    def query_document(cls, question, session_id):
        try:
            vectorstore = Chroma(
                persist_directory=CHROMA_DB_PATH,
                embedding_function=get_embedding_model(),
                collection_name=cls.COLLECTION_NAME
            )

            retriever = vectorstore.as_retriever(
            search_kwargs={
                "k": 3,
                "filter": {
                    "session_id": str(session_id)
                }
            }
            )

            def format_docs(docs):
                return "\n\n".join(doc.page_content for doc in docs)

            chain = (
                {
                    "context":  retriever | format_docs,
                    "question": RunnablePassthrough()
                }
                | RAG_PROMPT
                | get_llm()
                | StrOutputParser() 
            )

            answer      = chain.invoke(question)
            # formatted_response = answer.replace("\\n", "\n")
            # print("formatted_response====================>>", formatted_response)
            source_docs = retriever.invoke(question)

            return None, {
                "answer": answer,
            }

        except Exception as e:
            traceback.print_exc()
            return str(e), None