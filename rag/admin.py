from django.contrib import admin
from rag.models import Document, QueryHistory

admin.site.register(Document)
admin.site.register(QueryHistory)

# Register your models here.
