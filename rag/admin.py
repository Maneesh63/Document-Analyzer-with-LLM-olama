from django.contrib import admin
from rag.models import Document, QueryHistory, TempSession

admin.site.register(Document)
admin.site.register(QueryHistory)
admin.site.register(TempSession)

# Register your models here.
