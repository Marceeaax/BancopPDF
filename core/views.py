import io, os, tempfile, subprocess, zipfile
from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from PyPDF2 import PdfReader, PdfWriter, PdfMerger
from pdf2docx import Converter

# ============================================================
#  VISTAS PRINCIPALES
# ============================================================

def home(request):
    """Pantalla principal con todas las herramientas."""
    return render(request, "index.html")

def merge_view(request):
    """Pantalla para unir PDFs."""
    return render(request, "merge.html")

def pdf_to_word_view(request):
    """Pantalla de PDF a Word (drag & drop, opciones OCR)."""
    return render(request, "pdfaword.html")

def compress_view(request):
    """Pantalla para comprimir PDFs."""
    return render(request, "comprimir.html")

def split_view(request):
    """Pantalla para dividir PDFs."""
    return render(request, "dividir.html")

def pdf_to_ppt_view(request):
    """Pantalla de PDF a PowerPoint."""
    return render(request, "pdfapowerpoint.html")


# ============================================================
#  UNIR PDFS
# ============================================================

@csrf_exempt
@require_POST
def merge_pdfs(request):
    """
    Une los PDFs enviados en el orden indicado
    y respeta la rotación de cada archivo.
    """
    total = int(request.POST.get('total', 0))
    output_writer = PdfWriter()

    for i in range(total):
        pdf_file = request.FILES.get(f'pdf_{i}')
        rotation = int(request.POST.get(f'rotation_{i}', 0))

        reader = PdfReader(pdf_file)
        for page in reader.pages:
            if rotation:
                page.rotate(rotation)
            output_writer.add_page(page)

    merged_pdf = io.BytesIO()
    output_writer.write(merged_pdf)
    merged_pdf.seek(0)

    return FileResponse(
        merged_pdf,
        as_attachment=True,
        filename="BancopPDF_unido.pdf",
        content_type="application/pdf"
    )


# ============================================================
#  PDF -> WORD
# ============================================================

@csrf_exempt
def pdf_to_word(request):
    """
    Convierte uno o varios PDFs a un único archivo DOCX
    utilizando pdf2docx para mantener el formato.
    Si el usuario elige OCR, de momento solo se deja
    un placeholder (OCR real pendiente).
    """
    if request.method != "POST":
        return HttpResponse("Método no permitido", status=405)

    total = int(request.POST.get("total", 0))
    ocr = request.POST.get("ocr", "no")  # 'yes' o 'no'

    if ocr == "yes":
        return HttpResponse(
            "OCR pendiente de implementación. "
            "Para alta fidelidad con OCR, integrar pdf2image + pytesseract.",
            status=501
        )

    if total == 0:
        return HttpResponse("No se recibieron archivos", status=400)

    pdf_file = request.FILES.get("pdf_0")
    if not pdf_file:
        return HttpResponse("Archivo no válido", status=400)

    # Guardar temporalmente en carpeta files/
    tmp_in = os.path.join(settings.FILES_DIR, pdf_file.name)
    with open(tmp_in, "wb") as f:
        for chunk in pdf_file.chunks():
            f.write(chunk)

    tmp_out = tmp_in + ".docx"

    cv = Converter(tmp_in)
    cv.convert(tmp_out, start=0, end=None, layout_mode='exact')
    cv.close()

    final_docx = io.BytesIO()
    with open(tmp_out, "rb") as f:
        final_docx.write(f.read())

    # Limpiar temporales
    for path in (tmp_in, tmp_out):
        try:
            os.remove(path)
        except OSError:
            pass

    final_docx.seek(0)
    return FileResponse(
        final_docx,
        as_attachment=True,
        filename="BancopPDF_converted.docx",
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )


# ============================================================
#  COMPRIMIR PDFS
# ============================================================

@csrf_exempt
def compress_pdf(request):
    """
    Une PDFs y los comprime con Ghostscript.
    - PDFs con texto/vectores: mantiene texto y aplica compresión de imágenes.
    - PDFs escaneados: fuerza JPEG + resolución según nivel.
    """
    if request.method != "POST":
        return HttpResponse("Método no permitido", status=405)

    gs_exe = r"C:\Program Files\gs\gs10.06.0\bin\gswin64c.exe"
    total = int(request.POST.get("total", 0))
    level = request.POST.get("compression", "recommended")

    # Unir PDFs en un temporal en carpeta files/
    tmp_in = os.path.join(settings.FILES_DIR, "merge_input.pdf")
    with open(tmp_in, "wb") as out:
        merger = PdfMerger()
        for i in range(total):
            f = request.FILES.get(f"pdf_{i}")
            if f:
                merger.append(f)
        merger.write(out)
        merger.close()

    # Detectar si hay texto seleccionable
    has_text = False
    try:
        r = PdfReader(tmp_in)
        for p in r.pages:
            if (txt := p.extract_text()) and txt.strip():
                has_text = True
                break
    except Exception:
        has_text = False

    tmp_out = os.path.join(settings.FILES_DIR, "compressed_output.pdf")

    jpegq_map = {"extreme": 35, "recommended": 60, "less": 85}
    dpi_map   = {"extreme": 96, "recommended": 120, "less": 200}
    jpegq = str(jpegq_map.get(level, 60))
    dpi   = str(dpi_map.get(level, 120))

    if has_text:
        gs_command = [
            gs_exe, "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.4",
            "-dAutoFilterColorImages=false", "-dAutoFilterGrayImages=false",
            "-dColorImageFilter=/DCTEncode", "-dGrayImageFilter=/DCTEncode",
            f"-dJPEGQ={jpegq}",
            "-dDownsampleColorImages=true", "-dColorImageDownsampleType=/Average",
            "-dDownsampleGrayImages=true", "-dGrayImageDownsampleType=/Average",
            "-dColorImageDownsampleThreshold=1.0", "-dGrayImageDownsampleThreshold=1.0",
            "-dDetectDuplicateImages=true", "-dRemoveClippingPaths=true",
            "-dAutoRotatePages=/None", "-dNOPAUSE", "-dQUIET", "-dBATCH",
            f"-sOutputFile={tmp_out}", tmp_in
        ]
    else:
        gs_command = [
            gs_exe, "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.4",
            "-dAutoFilterColorImages=false", "-dAutoFilterGrayImages=false",
            "-dColorImageFilter=/DCTEncode", "-dGrayImageFilter=/DCTEncode",
            f"-dJPEGQ={jpegq}",
            "-dDownsampleColorImages=true", "-dColorImageDownsampleType=/Average",
            f"-dColorImageResolution={dpi}",
            "-dDownsampleGrayImages=true", "-dGrayImageDownsampleType=/Average",
            f"-dGrayImageResolution={dpi}",
            "-dDownsampleMonoImages=true", "-dMonoImageDownsampleType=/Subsample",
            "-dMonoImageResolution=300",
            "-dAutoFilterMonoImages=false", "-dMonoImageFilter=/CCITTFaxEncode",
            "-dColorImageDownsampleThreshold=1.0",
            "-dGrayImageDownsampleThreshold=1.0",
            "-dMonoImageDownsampleThreshold=1.0",
            "-dDetectDuplicateImages=true", "-dRemoveClippingPaths=true",
            "-dAutoRotatePages=/None", "-dNOPAUSE", "-dQUIET", "-dBATCH",
            f"-sOutputFile={tmp_out}", tmp_in
        ]

    subprocess.run(gs_command, check=True)

    return FileResponse(
        open(tmp_out, "rb"),
        as_attachment=True,
        filename="BancopPDF_compressed.pdf",
        content_type="application/pdf"
    )


# ============================================================
#  DIVIDIR PDFS
# ============================================================

def _parse_ranges(ranges_str: str, total_pages: int):
    """ '1-3,4-5,7' -> [(1,3),(4,5),(7,7)] con validaciones. """
    if not ranges_str.strip():
        raise ValueError("Ingresa al menos un rango o página.")
    out = []
    for part in [p.strip() for p in ranges_str.split(',') if p.strip()]:
        if part.isdigit():
            n = int(part)
            if not 1 <= n <= total_pages:
                raise ValueError(f"Página {n} fuera de 1–{total_pages}.")
            out.append((n, n))
        else:
            if '-' not in part:
                raise ValueError(f'Entrada inválida: "{part}". Usa "a-b" o "n".')
            a, b = map(int, part.split('-', 1))
            if a > b or not 1 <= a <= total_pages or not 1 <= b <= total_pages:
                raise ValueError(f"Rango inválido {part}.")
            out.append((a, b))
    return out

def _parse_pages(pages_str: str, total_pages: int):
    """ '1,3,5-8' -> [1,3,5,6,7,8] con validaciones. """
    if not pages_str.strip():
        raise ValueError("Ingresa al menos una página.")
    pages = set()
    for part in [p.strip() for p in pages_str.split(',') if p.strip()]:
        if part.isdigit():
            n = int(part)
            if not 1 <= n <= total_pages:
                raise ValueError(f"Página {n} fuera de 1–{total_pages}.")
            pages.add(n)
        else:
            if '-' not in part:
                raise ValueError(f'Entrada inválida: "{part}". Usa "a-b" o "n".')
            a, b = map(int, part.split('-', 1))
            if a > b or not 1 <= a <= total_pages or not 1 <= b <= total_pages:
                raise ValueError(f"Rango inválido {part}.")
            pages.update(range(a, b + 1))
    return sorted(pages)

@csrf_exempt
def split_pdf(request):
    """
    POST:
      mode = ranges | extract | equal
      pdf = archivo
      ranges = '1-3,4-5,7'  (si mode=ranges)
      pages  = '1,3,5-8'     (si mode=extract)
      parts  = 'N'           (si mode=equal)
    Respuesta: ZIP con los PDFs generados.
    """
    if request.method != "POST":
        return HttpResponse("Método no permitido", status=405)

    pdf_file = request.FILES.get('pdf')
    if not pdf_file:
        return HttpResponse("No se recibió ningún PDF.", status=400)

    reader = PdfReader(pdf_file)
    total_pages = len(reader.pages)
    if total_pages < 1:
        return HttpResponse("El PDF no contiene páginas.", status=400)

    mode = request.POST.get("mode")
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        try:
            if mode == "ranges":
                for i, (a, b) in enumerate(_parse_ranges(request.POST.get("ranges",""), total_pages), 1):
                    writer = PdfWriter()
                    for p in range(a-1, b):
                        writer.add_page(reader.pages[p])
                    buff = io.BytesIO()
                    writer.write(buff)
                    zf.writestr(f"rango_{i}__{a}-{b}.pdf", buff.getvalue())

            elif mode == "extract":
                pages = _parse_pages(request.POST.get("pages",""), total_pages)
                writer = PdfWriter()
                for p in pages:
                    writer.add_page(reader.pages[p-1])
                buff = io.BytesIO()
                writer.write(buff)
                zf.writestr(f"paginas_{'-'.join(map(str,pages))}.pdf", buff.getvalue())

            elif mode == "equal":
                n = int(request.POST.get("parts", "2"))
                if n < 2:
                    return HttpResponse("Debes indicar al menos 2 partes.", status=400)
                if n > total_pages:
                    return HttpResponse(f"No puedes crear más partes que páginas ({total_pages}).", status=400)
                base, remainder, start = total_pages // n, total_pages % n, 0
                for i in range(n):
                    size = base + (1 if i < remainder else 0)
                    writer = PdfWriter()
                    for p in range(start, start + size):
                        writer.add_page(reader.pages[p])
                    buff = io.BytesIO()
                    writer.write(buff)
                    zf.writestr(f"parte_{i+1}.pdf", buff.getvalue())
                    start += size
            else:
                return HttpResponse("Modo inválido.", status=400)

        except ValueError as ve:
            return HttpResponse(str(ve), status=400)

    zip_buffer.seek(0)
    return FileResponse(zip_buffer,
                        as_attachment=True,
                        filename="BancopPDF_splitted.zip",
                        content_type="application/zip")

# ============================================================
#  PDF A POWER POINT  (usando LibreOffice)
# ============================================================

import io, os
from django.conf import settings
from django.http import FileResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from pdf2image import convert_from_path
from pptx import Presentation
from pptx.util import Inches, Pt

@csrf_exempt
def pdf_to_ppt(request):
    """
    Convierte cada página del PDF a una diapositiva del PPTX,
    insertando la página como imagen completa.
    """
    if request.method != "POST":
        return HttpResponse("Método no permitido", status=405)

    pdf_file = request.FILES.get("pdf")
    if not pdf_file:
        return HttpResponse("No se recibió ningún PDF", status=400)

    # --- Guardar PDF en carpeta files ---
    os.makedirs(settings.FILES_DIR, exist_ok=True)
    pdf_path = os.path.join(settings.FILES_DIR, pdf_file.name)
    with open(pdf_path, "wb") as f:
        for chunk in pdf_file.chunks():
            f.write(chunk)

    # --- Convertir cada página a imagen ---
    try:
        # Ajusta dpi si quieres mayor o menor calidad (ej. 200)
        images = convert_from_path(pdf_path, dpi=150)
    except Exception as e:
        return HttpResponse(f"Error convirtiendo PDF a imágenes: {e}", status=500)

    if not images:
        return HttpResponse("El PDF no tiene páginas o no se pudo convertir.", status=400)

    # --- Crear presentación PPTX ---
    prs = Presentation()

    # Tamaño estándar 4:3 en pulgadas (puedes cambiar a 16:9 con 13.333x7.5)
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    for img in images:
        slide = prs.slides.add_slide(prs.slide_layouts[6])  # 6 = layout vacío
        # Guardar la imagen temporalmente en memoria
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        # Colocar la imagen a tamaño completo de la diapositiva
        slide.shapes.add_picture(img_bytes, 0, 0,
                                 width=prs.slide_width,
                                 height=prs.slide_height)

    # --- Guardar PPTX en memoria ---
    ppt_buffer = io.BytesIO()
    prs.save(ppt_buffer)
    ppt_buffer.seek(0)

    # --- Devolver al usuario ---
    return FileResponse(
        ppt_buffer,
        as_attachment=True,
        filename="BancopPDF_converted.pptx",
        content_type="application/vnd.openxmlformats-officedocument.presentationml.presentation"
    )
