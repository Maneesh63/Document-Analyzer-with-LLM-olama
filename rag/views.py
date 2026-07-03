from django.shortcuts import render
from rest_framework.views import APIView
from rag.handlers import DocumentUploadHandler, DocumentOperationHandler
from rest_framework.response import Response
from rest_framework import status
 
class UploadDocumentView(APIView):
    def post(self, request):
        
        files = request.FILES.getlist("files")
        print(len(files))
        handle_file = DocumentUploadHandler(files)
        error, documents = handle_file.upload_and_embed()
        if error:
            return Response(
                {"error": error},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return Response(documents, status=status.HTTP_200_OK)
    

class QueryDocumentView(APIView):

    def post(self, request):
        session_id = request.data.get("session_id")
        question = request.data.get("question")
        document_id = request.data.get("document_id", "")

        handler = DocumentOperationHandler(question, document_id, session_id)

        error, result = handler.query_document()

        if error:
            return Response(
                {"error": error},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            result,
            status=status.HTTP_200_OK
        )
    

class QueryHistoryApiview(APIView):

    def get(self, request):
        session_id = request.query_params.get("session_id")
        handler = DocumentOperationHandler(session_id=session_id)
        error, history = handler.query_history()

        if error:
            return Response(
                {"error": error},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            history,
            status=status.HTTP_200_OK
        )