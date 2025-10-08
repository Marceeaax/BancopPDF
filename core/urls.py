from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("merge/", views.merge_view, name="merge"),
    path("merge/process/", views.merge_pdfs, name="merge_pdfs"), # endpoint backend
    path("pdfaword/", views.pdf_to_word_view, name="pdf_to_word_view"),
    path("pdfaword/convert/", views.pdf_to_word, name="pdf_to_word"),  # POST
    path("compress/", views.compress_view, name="compress_view"),
    path("compress_pdf/", views.compress_pdf, name="compress_pdf"),
    path('split/', views.split_view, name='split_view'),   # página con la interfaz
    path('split_pdf/', views.split_pdf, name='split_pdf'), # endpoint que devuelve el ZIP
    path("pdf-to-ppt/", views.pdf_to_ppt_view, name="pdf_to_ppt_view"),
    path("pdf_to_ppt/", views.pdf_to_ppt, name="pdf_to_ppt"),

]
