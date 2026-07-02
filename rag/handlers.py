from rag.models import Document
from rag.pipeline import HandleLLM
from django.shortcuts import get_object_or_404
from rag.models import QueryHistory
import traceback

class DocumentUploadHandler:

    def __init__(self, files):
        self.files = files

    def upload_and_embed(self):

        if not self.files:
            return "No file provided", None
        
        uploaded_documents = []

        for file in self.files:
            if not file.name.endswith('.pdf'):
                continue

            document = Document.objects.create(
                file=file,
                file_name=file.name,
                status=Document.processing
            )

            try:
    
                error, embed_file = HandleLLM.index_pdf(
                    document.file.path,
                    document.document_id,
                    document.file_name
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
        
        return None, uploaded_documents
        

class DocumentOperationHandler:
    
    def __init__(self, question, document_id):
        self.document_id = document_id
        self.question = question

    def query_document(self):
        document = get_object_or_404(Document, document_id=self.document_id)
        print("document_id =============>",self.document_id)
        print("question ================>", self.question)
        if document.status != Document.ready:
           return "Document not ready yet", None
        
        error, result = HandleLLM.query_document(self.question, self.document_id)
        if error: 
            return "Error querying the document in DB", None
        
        try:
            QueryHistory.objects.create(
                document=document,
                question=self.question,
                answer=result["answer"]
            )

            return None, {
                "question": self.question,
                "answer": result['answer'],
                # "source_chunks": result['source_chunks']
            }
        
        except Exception as e:
            traceback.print_exc()
            return str(e), None

        

        

