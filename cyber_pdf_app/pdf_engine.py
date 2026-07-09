import os
import uuid
import zipfile
import math
from PIL import Image
import fitz  # PyMuPDF
import pypdf

# Helpers
def parse_ranges(ranges_str, total_pages):
    pages = []
    parts = ranges_str.replace(" ", "").split(",")
    for part in parts:
        if not part:
            continue
        if "-" in part:
            try:
                start, end = part.split("-")
                start = int(start) - 1
                end = int(end) - 1
                start = max(0, min(start, total_pages - 1))
                end = max(0, min(end, total_pages - 1))
                pages.extend(list(range(start, end + 1)))
            except:
                pass
        else:
            try:
                val = int(part) - 1
                if 0 <= val < total_pages:
                    pages.append(val)
            except:
                pass
    return sorted(list(set(pages)))

def hex_to_rgb(hex_str):
    if not hex_str:
        return (0.22, 1.0, 0.08)  # default matrix green
    hex_str = hex_str.lstrip('#')
    lv = len(hex_str)
    if lv == 3:
        rgb = tuple(int(hex_str[i:i+1]*2, 16) for i in range(3))
    else:
        rgb = tuple(int(hex_str[i:i+2], 16) for i in range(0, 6, 2))
    return tuple(c / 255.0 for c in rgb)


# 1. ORGANIZE & MANIPULATE
def merge_pdfs(file_paths, output_path):
    doc = fitz.open()
    for path in file_paths:
        with fitz.open(path) as sub_doc:
            doc.insert_pdf(sub_doc)
        try:
            os.remove(path)
        except:
            pass
    doc.save(output_path)
    doc.close()

def split_pdf(file_path, ranges_str, output_dir):
    doc = fitz.open(file_path)
    total_pages = len(doc)
    
    parts = ranges_str.replace(" ", "").split(",")
    generated_files = []
    
    if ranges_str.lower().strip() == 'all':
        parts = [f"{i+1}" for i in range(total_pages)]
        
    for part in parts:
        if not part:
            continue
        sub_doc = fitz.open()
        if "-" in part:
            try:
                start, end = part.split("-")
                start_idx = max(0, int(start) - 1)
                end_idx = min(total_pages - 1, int(end) - 1)
                sub_doc.insert_pdf(doc, from_page=start_idx, to_page=end_idx)
                filename = f"split_{start}_{end}.pdf"
            except:
                continue
        else:
            try:
                page_idx = int(part) - 1
                if 0 <= page_idx < total_pages:
                    sub_doc.insert_pdf(doc, from_page=page_idx, to_page=page_idx)
                    filename = f"split_page_{part}.pdf"
                else:
                    continue
            except:
                continue
        
        out_path = os.path.join(output_dir, filename)
        sub_doc.save(out_path)
        sub_doc.close()
        generated_files.append(out_path)
        
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass
        
    if not generated_files:
        raise ValueError("Invalid ranges provided for splitting.")
    if len(generated_files) == 1:
        return generated_files[0]
    else:
        zip_name = f"split_archive_{uuid.uuid4().hex[:8]}.zip"
        zip_path = os.path.join(output_dir, zip_name)
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for file in generated_files:
                zipf.write(file, os.path.basename(file))
                os.remove(file)
        return zip_path

def remove_pages(file_path, pages_str, output_path):
    doc = fitz.open(file_path)
    total_pages = len(doc)
    to_remove = parse_ranges(pages_str, total_pages)
    to_remove_set = set(to_remove)
    
    out_doc = fitz.open()
    for i in range(total_pages):
        if i not in to_remove_set:
            out_doc.insert_pdf(doc, from_page=i, to_page=i)
            
    out_doc.save(output_path)
    out_doc.close()
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def extract_pages(file_path, pages_str, output_dir, as_zip, output_path):
    doc = fitz.open(file_path)
    total_pages = len(doc)
    pages = parse_ranges(pages_str, total_pages)
    
    if not pages:
        doc.close()
        raise ValueError("Invalid pages requested for extraction.")
        
    if as_zip:
        generated_files = []
        for p in pages:
            sub_doc = fitz.open()
            sub_doc.insert_pdf(doc, from_page=p, to_page=p)
            filename = f"extracted_page_{p+1}.pdf"
            out_path = os.path.join(output_dir, filename)
            sub_doc.save(out_path)
            sub_doc.close()
            generated_files.append(out_path)
        
        zip_name = f"extracted_{uuid.uuid4().hex[:8]}.zip"
        zip_path = os.path.join(output_dir, zip_name)
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for file in generated_files:
                zipf.write(file, os.path.basename(file))
                os.remove(file)
        doc.close()
        try:
            os.remove(file_path)
        except:
            pass
        return zip_path
    else:
        out_doc = fitz.open()
        for p in pages:
            out_doc.insert_pdf(doc, from_page=p, to_page=p)
        out_doc.save(output_path)
        out_doc.close()
        doc.close()
        try:
            os.remove(file_path)
        except:
            pass
        return output_path

def reorder_pages(file_path, new_order, output_path):
    doc = fitz.open(file_path)
    out_doc = fitz.open()
    for page_idx in new_order:
        page_idx = int(page_idx)
        if 0 <= page_idx < len(doc):
            out_doc.insert_pdf(doc, from_page=page_idx, to_page=page_idx)
    out_doc.save(output_path)
    out_doc.close()
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass


# 2. OPTIMIZE PDFs
def compress_pdf(file_path, level, output_path):
    doc = fitz.open(file_path)
    if level in ['high', 'extreme']:
        dpi = 150 if level == 'high' else 72
        out_doc = fitz.open()
        for page in doc:
            pix = page.get_pixmap(dpi=dpi, colorspace=fitz.csGRAY if level == 'extreme' else fitz.csRGB)
            img_data = pix.tobytes("jpeg")
            rect = page.rect
            out_page = out_doc.new_page(width=rect.width, height=rect.height)
            out_page.insert_image(rect, stream=img_data)
        out_doc.save(output_path, garbage=4, deflate=True)
        out_doc.close()
    else:
        doc.save(output_path, garbage=3, deflate=True, clean=True)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def repair_pdf(file_path, output_path):
    doc = fitz.open(file_path)
    doc.save(output_path, clean=True, garbage=3, deflate=True)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass


# 3. CONVERT TO PDF
def jpg_to_pdf(image_paths, output_path, orientation='portrait', margin=0):
    pil_images = []
    for path in image_paths:
        img = Image.open(path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Adjust orientation
        if orientation == 'landscape' and img.width < img.height:
            img = img.rotate(90, expand=True)
        elif orientation == 'portrait' and img.width > img.height:
            img = img.rotate(270, expand=True)
            
        pil_images.append(img)
        
    if pil_images:
        # Save using Pillow PDF writer
        # Apply margin (simulated by placing image inside a canvas with margins)
        if margin > 0:
            bordered_images = []
            for img in pil_images:
                new_w = img.width + 2 * margin
                new_h = img.height + 2 * margin
                bordered = Image.new("RGB", (new_w, new_h), (255, 255, 255))
                bordered.paste(img, (margin, margin))
                bordered_images.append(bordered)
            bordered_images[0].save(output_path, save_all=True, append_images=bordered_images[1:])
        else:
            pil_images[0].save(output_path, save_all=True, append_images=pil_images[1:])
            
    for path in image_paths:
        try:
            os.remove(path)
        except:
            pass

def docx_to_pdf(file_path, output_path):
    # Windows Office Automation Attempt
    try:
        import pythoncom
        pythoncom.CoInitialize()
        import win32com.client
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc = word.Documents.Open(os.path.abspath(file_path))
        doc.SaveAs(os.path.abspath(output_path), FileFormat=17) # wdFormatPDF = 17
        doc.Close()
        word.Quit()
        try:
            os.remove(file_path)
        except:
            pass
        return
    except Exception as e:
        print(f"Office COM failed: {e}. Fallback triggered.")
        
    # Fallback
    from docx import Document
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    
    doc = Document(file_path)
    pdf_doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    for para in doc.paragraphs:
        if para.text.strip():
            story.append(Paragraph(para.text, styles['Normal']))
            story.append(Spacer(1, 6))
            
    pdf_doc.build(story)
    try:
        os.remove(file_path)
    except:
        pass

def pptx_to_pdf(file_path, output_path):
    # Windows Office Automation Attempt
    try:
        import pythoncom
        pythoncom.CoInitialize()
        import win32com.client
        powerpoint = win32com.client.Dispatch("PowerPoint.Application")
        pres = powerpoint.Presentations.Open(os.path.abspath(file_path), WithWindow=False)
        pres.SaveAs(os.path.abspath(output_path), 32) # ppSaveAsPDF = 32
        pres.Close()
        powerpoint.Quit()
        try:
            os.remove(file_path)
        except:
            pass
        return
    except Exception as e:
        print(f"Office COM failed: {e}. Fallback triggered.")
        
    # Fallback
    from pptx import Presentation
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet
    
    prs = Presentation(file_path)
    pdf_doc = SimpleDocTemplate(output_path, pagesize=landscape(letter))
    styles = getSampleStyleSheet()
    story = []
    
    for slide in prs.slides:
        story.append(Paragraph(f"Slide Elements", styles['Heading2']))
        story.append(Spacer(1, 10))
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                story.append(Paragraph(shape.text, styles['Normal']))
                story.append(Spacer(1, 6))
        story.append(PageBreak())
        
    pdf_doc.build(story[:-1])
    try:
        os.remove(file_path)
    except:
        pass

def xlsx_to_pdf(file_path, output_path):
    # Windows Office Automation Attempt
    try:
        import pythoncom
        pythoncom.CoInitialize()
        import win32com.client
        excel = win32com.client.Dispatch("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False
        wb = excel.Workbooks.Open(os.path.abspath(file_path))
        wb.ExportAsFixedFormat(0, os.path.abspath(output_path))
        wb.Close(False)
        excel.Quit()
        try:
            os.remove(file_path)
        except:
            pass
        return
    except Exception as e:
        print(f"Office COM failed: {e}. Fallback triggered.")
        
    # Fallback
    import openpyxl
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, PageBreak, Spacer, Paragraph
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    
    wb = openpyxl.load_workbook(file_path, data_only=True)
    pdf_doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        story.append(Paragraph(f"Sheet: {sheet_name}", styles['Heading2']))
        story.append(Spacer(1, 10))
        
        data = []
        for row in sheet.iter_rows(values_only=True):
            row_data = [str(cell) if cell is not None else "" for cell in row]
            if any(row_data):
                data.append(row_data)
        
        if data:
            t = Table(data)
            t.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.grey),
                ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0,0), (-1,0), 6),
                ('GRID', (0,0), (-1,-1), 0.5, colors.lightgrey),
            ]))
            story.append(t)
        story.append(PageBreak())
        
    pdf_doc.build(story[:-1])
    try:
        os.remove(file_path)
    except:
        pass

def html_to_pdf(url, output_path):
    import requests
    from bs4 import BeautifulSoup
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    
    response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    pdf_doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    title = soup.title.string if soup.title else "Web HTML Export"
    story.append(Paragraph(title, styles['Heading1']))
    story.append(Spacer(1, 15))
    
    for element in soup.find_all(['h1', 'h2', 'h3', 'p']):
        text = element.get_text().strip()
        if not text:
            continue
        if element.name in ['h1', 'h2']:
            story.append(Paragraph(text, styles['Heading2']))
        elif element.name == 'h3':
            story.append(Paragraph(text, styles['Heading3']))
        else:
            story.append(Paragraph(text, styles['Normal']))
        story.append(Spacer(1, 8))
        
    pdf_doc.build(story)


# 4. CONVERT FROM PDF
def pdf_to_docx(file_path, output_path):
    from pdf2docx import Converter
    cv = Converter(file_path)
    cv.convert(output_path, start=0, end=None)
    cv.close()
    try:
        os.remove(file_path)
    except:
        pass

def pdf_to_pptx(file_path, output_path):
    from pptx import Presentation
    from pptx.util import Inches
    
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)
    
    doc = fitz.open(file_path)
    blank_layout = prs.slide_layouts[6]
    
    for page in doc:
        pix = page.get_pixmap(dpi=150)
        temp_img_path = f"{output_path}_temp_page_{page.number}.png"
        pix.save(temp_img_path)
        
        slide = prs.slides.add_slide(blank_layout)
        slide.shapes.add_picture(temp_img_path, 0, 0, prs.slide_width, prs.slide_height)
        
        try:
            os.remove(temp_img_path)
        except:
            pass
            
    prs.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def pdf_to_xlsx(file_path, output_path):
    import openpyxl
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    
    doc = fitz.open(file_path)
    for i, page in enumerate(doc):
        ws = wb.create_sheet(title=f"Page {i+1}")
        tables = page.find_tables()
        if tables:
            row_offset = 1
            for table in tables:
                data = table.extract()
                for row_idx, row in enumerate(data):
                    for col_idx, cell in enumerate(row):
                        ws.cell(row=row_offset + row_idx, column=col_idx + 1, value=cell)
                row_offset += len(data) + 2
        else:
            blocks = page.get_text("blocks")
            blocks.sort(key=lambda b: (b[1], b[0]))
            for row_idx, block in enumerate(blocks):
                text = block[4].strip()
                if text:
                    ws.cell(row=row_idx + 1, column=1, value=text)
                    
    wb.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def pdf_to_jpg(file_path, output_dir):
    doc = fitz.open(file_path)
    generated_files = []
    for page in doc:
        pix = page.get_pixmap(dpi=150)
        filename = f"page_{page.number + 1}_{uuid.uuid4().hex[:4]}.jpg"
        out_path = os.path.join(output_dir, filename)
        pix.save(out_path)
        generated_files.append(out_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass
    
    if len(generated_files) == 1:
        return generated_files[0]
    else:
        zip_name = f"images_{uuid.uuid4().hex[:8]}.zip"
        zip_path = os.path.join(output_dir, zip_name)
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for file in generated_files:
                zipf.write(file, os.path.basename(file))
                os.remove(file)
        return zip_path

def pdf_to_pdfa(file_path, output_path):
    doc = fitz.open(file_path)
    doc.set_metadata({
        "format": "PDF/A-1b",
        "creator": "Cyberpunk PDF Engine",
        "producer": "PyMuPDF",
    })
    doc.save(output_path, clean=True, linear=True)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass


# 5. EDIT PDFs
def edit_pdf_text(file_path, search_text, replace_text, output_path):
    doc = fitz.open(file_path)
    for page in doc:
        rects = page.search_for(search_text)
        for rect in rects:
            page.add_redact_annot(rect)
            page.apply_redactions()
            page.insert_text(fitz.Point(rect.x0, rect.y1 - 1), replace_text, fontsize=10, fontname="helv")
    doc.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def add_images_and_shapes(file_path, elements, output_path):
    doc = fitz.open(file_path)
    for elem in elements:
        p_num = int(elem.get('page', 0))
        if p_num >= len(doc):
            continue
        page = doc[p_num]
        t = elem.get('type')
        
        if t == 'image' and 'image_path' in elem:
            rect = fitz.Rect(elem['x'], elem['y'], elem['x'] + elem['w'], elem['y'] + elem['h'])
            page.insert_image(rect, filename=elem['image_path'])
            try:
                os.remove(elem['image_path'])
            except:
                pass
        elif t == 'line':
            p1 = fitz.Point(elem['x0'], elem['y0'])
            p2 = fitz.Point(elem['x1'], elem['y1'])
            color = hex_to_rgb(elem.get('color', '#39ff14'))
            width = float(elem.get('width', 1))
            page.draw_line(p1, p2, color=color, width=width)
        elif t == 'rect':
            rect = fitz.Rect(elem['x'], elem['y'], elem['x'] + elem['w'], elem['y'] + elem['h'])
            color = hex_to_rgb(elem.get('color', '#39ff14'))
            fill = hex_to_rgb(elem['fill_color']) if elem.get('fill') else None
            width = float(elem.get('width', 1))
            page.draw_rect(rect, color=color, fill=fill, width=width)
        elif t == 'arrow':
            p1 = fitz.Point(elem['x0'], elem['y0'])
            p2 = fitz.Point(elem['x1'], elem['y1'])
            color = hex_to_rgb(elem.get('color', '#39ff14'))
            width = float(elem.get('width', 2))
            page.draw_line(p1, p2, color=color, width=width)
            angle = math.atan2(p2.y - p1.y, p2.x - p1.x)
            arrow_len = 10
            a1 = angle + math.pi - math.pi/6
            a2 = angle + math.pi + math.pi/6
            p3 = fitz.Point(p2.x + arrow_len * math.cos(a1), p2.y + arrow_len * math.sin(a1))
            p4 = fitz.Point(p2.x + arrow_len * math.cos(a2), p2.y + arrow_len * math.sin(a2))
            page.draw_line(p2, p3, color=color, width=width)
            page.draw_line(p2, p4, color=color, width=width)

    doc.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def annotate_pdf(file_path, annotations, output_path):
    doc = fitz.open(file_path)
    for ann in annotations:
        p_num = int(ann.get('page', 0))
        if p_num >= len(doc):
            continue
        page = doc[p_num]
        t = ann.get('type')
        rect = fitz.Rect(ann.get('x0', 0), ann.get('y0', 0), ann.get('x1', 0), ann.get('y1', 0))
        
        if t == 'highlight':
            annot = page.add_highlight_annot(rect)
        elif t == 'underline':
            annot = page.add_underline_annot(rect)
        elif t == 'strikeout':
            annot = page.add_strikeout_annot(rect)
        elif t == 'squiggly':
            annot = page.add_squiggly_annot(rect)
        elif t == 'drawing':
            points = ann.get('points', [])
            color = hex_to_rgb(ann.get('color', '#39ff14'))
            width = float(ann.get('width', 2))
            for i in range(len(points) - 1):
                p1 = fitz.Point(points[i][0], points[i][1])
                p2 = fitz.Point(points[i+1][0], points[i+1][1])
                page.draw_line(p1, p2, color=color, width=width)
            continue
        elif t == 'comment':
            annot = page.add_text_annot(fitz.Point(ann['x'], ann['y']), ann.get('text', ''))
            
        if 'color' in ann and t != 'drawing':
            annot.set_colors(stroke=hex_to_rgb(ann['color']))
            annot.update()
            
    doc.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def add_page_numbers(file_path, output_path, format_str, position, font_name, font_size, font_color):
    doc = fitz.open(file_path)
    color = hex_to_rgb(font_color)
    total = len(doc)
    
    for idx, page in enumerate(doc):
        rect = page.rect
        w, h = rect.width, rect.height
        text = format_str.replace("{page}", str(idx+1)).replace("{total}", str(total))
        
        pad = 30
        if position == 'bottom_left':
            pos = fitz.Point(pad, h - pad)
        elif position == 'bottom_center':
            pos = fitz.Point(w/2 - len(text)*font_size/4, h - pad)
        elif position == 'bottom_right':
            pos = fitz.Point(w - pad - len(text)*font_size/2, h - pad)
        elif position == 'top_left':
            pos = fitz.Point(pad, pad + font_size)
        elif position == 'top_center':
            pos = fitz.Point(w/2 - len(text)*font_size/4, pad + font_size)
        elif position == 'top_right':
            pos = fitz.Point(w - pad - len(text)*font_size/2, pad + font_size)
        else:
            pos = fitz.Point(w - pad - len(text)*font_size/2, h - pad)
            
        page.insert_text(pos, text, fontsize=font_size, fontname=font_name.lower()[:4], color=color)
        
    doc.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def add_watermark(file_path, output_path, text, opacity, rotation, font_name, font_size, color_hex):
    from reportlab.pdfgen import canvas
    from reportlab.lib.colors import HexColor
    import tempfile
    
    doc = fitz.open(file_path)
    first_page = doc[0]
    w, h = first_page.rect.width, first_page.rect.height
    
    temp_wm = tempfile.mktemp(suffix=".pdf")
    c = canvas.Canvas(temp_wm, pagesize=(w, h))
    
    rgb_color = HexColor(color_hex)
    c.setFillColor(rgb_color, alpha=opacity)
    
    c.saveState()
    c.translate(w/2, h/2)
    c.rotate(rotation)
    c.setFont(font_name, font_size)
    c.drawCentredString(0, 0, text)
    c.restoreState()
    c.save()
    
    wm_doc = fitz.open(temp_wm)
    for page in doc:
        page.show_pdf_page(page.rect, wm_doc, 0)
        
    doc.save(output_path)
    doc.close()
    wm_doc.close()
    
    try:
        os.remove(temp_wm)
    except:
        pass
    try:
        os.remove(file_path)
    except:
        pass

def rotate_pdf(file_path, rotation_map, output_path):
    doc = fitz.open(file_path)
    for page_str, angle in rotation_map.items():
        p_idx = int(page_str)
        if 0 <= p_idx < len(doc):
            doc[p_idx].set_rotation(int(angle))
    doc.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def crop_pdf(file_path, crop_data, output_path):
    doc = fitz.open(file_path)
    p_num = int(crop_data.get('page', 0))
    if 0 <= p_num < len(doc):
        page = doc[p_num]
        x, y, w, h = crop_data['x'], crop_data['y'], crop_data['w'], crop_data['h']
        rect = fitz.Rect(x, y, x + w, y + h)
        page.set_cropbox(rect)
    doc.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def get_pdf_form_fields(file_path):
    doc = fitz.open(file_path)
    fields = []
    for page in doc:
        for field in page.widgets():
            fields.append({
                "name": field.field_name,
                "type": field.field_type_string,
                "value": field.field_value,
                "rect": [field.rect.x0, field.rect.y0, field.rect.x1, field.rect.y1]
            })
    doc.close()
    return fields

def fill_pdf_form(file_path, field_data, output_path):
    doc = fitz.open(file_path)
    for page in doc:
        for field in page.widgets():
            name = field.field_name
            if name in field_data:
                field.field_value = str(field_data[name])
                field.update()
    doc.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def add_bookmarks(file_path, bookmarks, output_path):
    doc = fitz.open(file_path)
    toc = []
    for b in bookmarks:
        toc.append([int(b.get('level', 1)), b['title'], int(b['page']) + 1])
    doc.set_toc(toc)
    doc.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def insert_attachments(file_path, attachments, output_path):
    doc = fitz.open(file_path)
    for att in attachments:
        name = os.path.basename(att)
        with open(att, "rb") as f:
            data = f.read()
        doc.embfile_add(name, data, filename=name)
    doc.save(output_path)
    doc.close()
    for att in attachments:
        try:
            os.remove(att)
        except:
            pass
    try:
        os.remove(file_path)
    except:
        pass


# 6. PDF SECURITY & MANAGEMENT
def protect_pdf(file_path, password, output_path):
    doc = fitz.open(file_path)
    doc.save(output_path, encryption=fitz.PDF_ENCRYPT_AES_256, user_pw=password, owner_pw=password + "_owner")
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def unlock_pdf(file_path, password, output_path):
    doc = fitz.open(file_path)
    if doc.is_encrypted:
        success = doc.authenticate(password)
        if not success:
            raise ValueError("Authentication failed. Invalid password.")
    doc.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def sign_pdf(file_path, sig_meta, output_path):
    doc = fitz.open(file_path)
    p_num = int(sig_meta.get('page', 0))
    if p_num < len(doc):
        page = doc[p_num]
        rect = fitz.Rect(sig_meta['x'], sig_meta['y'], sig_meta['x'] + sig_meta['w'], sig_meta['y'] + sig_meta['h'])
        sig_path = sig_meta.get('signature_path')
        
        if sig_path and os.path.exists(sig_path):
            page.insert_image(rect, filename=sig_path)
            try:
                os.remove(sig_path)
            except:
                pass
        elif 'drawing_data' in sig_meta:
            strokes = sig_meta['drawing_data']
            color = hex_to_rgb(sig_meta.get('color', '#39ff14'))
            width = float(sig_meta.get('width', 2))
            for stroke in strokes:
                for i in range(len(stroke) - 1):
                    p1 = fitz.Point(stroke[i][0], stroke[i][1])
                    p2 = fitz.Point(stroke[i+1][0], stroke[i+1][1])
                    page.draw_line(p1, p2, color=color, width=width)
                    
    doc.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def redact_pdf(file_path, redaction_areas, output_path):
    doc = fitz.open(file_path)
    for area in redaction_areas:
        p_num = int(area.get('page', 0))
        if p_num < len(doc):
            page = doc[p_num]
            rect = fitz.Rect(area['rect'])
            page.add_redact_annot(rect, fill=(0, 0, 0))
            page.apply_redactions()
    doc.save(output_path)
    doc.close()
    try:
        os.remove(file_path)
    except:
        pass

def compare_pdfs(file1_path, file2_path, output_html_path):
    import difflib
    doc1 = fitz.open(file1_path)
    doc2 = fitz.open(file2_path)
    
    text1 = ""
    for page in doc1:
        text1 += page.get_text() + "\n"
        
    text2 = ""
    for page in doc2:
        text2 += page.get_text() + "\n"
        
    doc1.close()
    doc2.close()
    
    try:
        os.remove(file1_path)
        os.remove(file2_path)
    except:
        pass
        
    lines1 = text1.splitlines(keepends=True)
    lines2 = text2.splitlines(keepends=True)
    
    diff = difflib.HtmlDiff()
    html_content = diff.make_file(lines1, lines2, fromdesc="Original PDF", todesc="Compared PDF")
    
    cyberpunk_styles = """
    <style>
        body { background-color: #000000 !important; color: #39ff14 !important; font-family: 'Courier New', monospace !important; }
        table.diff { border: 1px solid #39ff14 !important; background-color: #0d0d0d !important; font-family: monospace !important; font-size: 13px !important; width: 100%; }
        .diff_header { background-color: #1a1a1a !important; color: #888 !important; text-align: right; width: 40px; }
        .diff_next { display: none !important; }
        .diff_add { background-color: #004400 !important; color: #39ff14 !important; }
        .diff_chg { background-color: #444400 !important; color: #ffeb3b !important; }
        .diff_sub { background-color: #440000 !important; color: #ff007f !important; }
        a { color: #00f0ff !important; }
        h1, h2, h3 { color: #39ff14 !important; text-shadow: 0 0 5px #39ff14; }
        td { padding: 4px !important; word-break: break-all; }
    </style>
    """
    html_content = html_content.replace("</head>", cyberpunk_styles + "</head>")
    
    with open(output_html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
