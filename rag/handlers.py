from rag.models import Document
from rag.pipeline import HandleLLM
from django.shortcuts import get_object_or_404
from rag.models import QueryHistory, TempSession
import traceback

class DocumentUploadHandler:

    def __init__(self, files):
        self.files = files

    def upload_and_embed(self):

        if not self.files:
            return "No file provided", None
        
        uploaded_documents = []
        
        session = TempSession.objects.create()
        for file in self.files:
            if not file.name.endswith('.pdf'):
                continue
            
            document = Document.objects.create(
                session=session,
                file=file,
                file_name=file.name,
                status=Document.processing
            )
            
            try:
    
                error, embed_file = HandleLLM.index_pdf(
                    document.file.path,
                    document.document_id,
                    document.file_name,
                    session.session_id
                )
                if error:
                    document.status = Document.failed
                    document.save()
                    continue
    
                document.status = Document.ready
                document.total_chunks = embed_file
                document.file_path= document.file.path        
                document.save()
                
                uploaded_documents.append({
                    "document_id": str(document.document_id),
                    "file_name": document.file_name,
                    "status": document.status,
                    "total_chunks": document.total_chunks
                })
                print("docccc", document.document_id, document.file_path, document.total_chunks)
                 
    
            except Exception as e:
                document.status = Document.failed
                document.save()
                return str(e), None
        
        return None,{
                      "documents": uploaded_documents,
                      "session_id": str(session.session_id)
                    }
        

class DocumentOperationHandler:
    
    def __init__(self, question=None, document_id=None, session_id=None):
        self.document_id = document_id
        self.question = question
        self.session_id = session_id

    def query_document(self):
        session = TempSession.objects.filter(session_id=self.session_id).first() if self.session_id else "Invalid session"
        error, result = HandleLLM.query_document(self.question, self.session_id)
        if error: 
            return "Error Interacting with LLM, Try again later", None
        
        try:
            QueryHistory.objects.create(
                session=session,
                question=self.question,
                answer=result["answer"]
            )

            return None, {
                "question": self.question,
                "answer": result['answer'],
            }
        
        except Exception as e:
            traceback.print_exc()
            return str(e), None
        
    
    def query_history(self):
        try:
            history = QueryHistory.objects.filter(session__session_id=self.session_id).order_by('-created_at')
            history_list = [
                {
                    "question": entry.question,
                    "answer": entry.answer,
                    "timestamp": entry.created_at
                }
                for entry in history
            ]
            return None, history_list
        
        except Exception as e:
            traceback.print_exc()
            return str(e), None

        

        

