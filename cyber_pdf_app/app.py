import os
import uuid
import time
import shutil
from threading import Thread
from werkzeug.utils import secure_filename
from flask import Flask, request, jsonify, render_template, send_from_directory

app = Flask(__name__)

# Configuration
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['OUTPUT_FOLDER'] = os.path.join(os.path.dirname(__file__), 'outputs')
app.config['MAX_CONTENT_LENGTH'] = 32 * 1024 * 1024  # 32 MB upload limit
app.config['ALLOWED_EXTENSIONS'] = {
    'pdf', 'png', 'jpg', 'jpeg', 'docx', 'doc', 'pptx', 'ppt', 'xlsx', 'xls', 'html'
}

# Ensure folders exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

# Background file cleanup daemon
def file_cleanup_daemon():
    while True:
        now = time.time()
        for folder_name in ['UPLOAD_FOLDER', 'OUTPUT_FOLDER']:
            folder_path = app.config[folder_name]
            if os.path.exists(folder_path):
                for filename in os.listdir(folder_path):
                    file_path = os.path.join(folder_path, filename)
                    try:
                        # Skip special system files if any
                        if filename.startswith('.'):
                            continue
                        # If file is older than 900 seconds (15 minutes), delete it
                        if os.stat(file_path).st_mtime < now - 900:
                            if os.path.isdir(file_path):
                                shutil.rmtree(file_path)
                            else:
                                os.remove(file_path)
                    except Exception as e:
                        # Fail silently in background
                        pass
        time.sleep(300)  # Check every 5 minutes

# Start the cleanup daemon as a background thread
cleanup_thread = Thread(target=file_cleanup_daemon, daemon=True)
cleanup_thread.start()

# Helpers
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def get_unique_filename(filename):
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else 'bin'
    unique_id = uuid.uuid4().hex[:12]
    return f"{secure_filename(filename.rsplit('.', 1)[0])}_{unique_id}.{ext}"

def save_file(file):
    if file and allowed_file(file.filename):
        filename = get_unique_filename(file.filename)
        path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(path)
        return path
    raise ValueError("Invalid file or file type not allowed.")

# PDF Engine Import placeholder
import pdf_engine

# RENDER PAGES
@app.route('/')
def index():
    return render_template('dashboard.html')

@app.route('/organize')
def organize_page():
    return render_template('organize.html')

@app.route('/convert')
def convert_page():
    return render_template('convert.html')

@app.route('/edit')
def edit_page():
    return render_template('edit.html')

@app.route('/security')
def security_page():
    return render_template('security.html')

@app.route('/scan')
def scan_page():
    return render_template('scan.html')


# FILE DOWNLOAD ROUTE
@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(app.config['OUTPUT_FOLDER'], filename, as_attachment=True)


# API ENDPOINTS
@app.route('/api/organize', methods=['POST'])
def api_organize():
    try:
        action = request.form.get('action')
        if not action:
            return jsonify({'error': 'No action specified'}), 400

        output_filename = f"result_{uuid.uuid4().hex[:8]}.pdf"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

        if action == 'merge':
            files = request.files.getlist('files')
            if not files or len(files) < 2:
                return jsonify({'error': 'At least 2 files required for merging'}), 400
            file_paths = [save_file(f) for f in files]
            pdf_engine.merge_pdfs(file_paths, output_path)
            return jsonify({'download_url': f'/download/{output_filename}'})

        elif action == 'split':
            file = request.files.get('file')
            ranges = request.form.get('ranges')  # Expected format: "1-3,5,8-10"
            if not file or not ranges:
                return jsonify({'error': 'Missing file or page ranges'}), 400
            file_path = save_file(file)
            result = pdf_engine.split_pdf(file_path, ranges, app.config['OUTPUT_FOLDER'])
            # result could be a zip filename if multiple files were generated, or a single pdf
            return jsonify({'download_url': f'/download/{os.path.basename(result)}'})

        elif action == 'remove':
            file = request.files.get('file')
            pages = request.form.get('pages')  # Expected format: "1,3,5"
            if not file or not pages:
                return jsonify({'error': 'Missing file or pages to remove'}), 400
            file_path = save_file(file)
            pdf_engine.remove_pages(file_path, pages, output_path)
            return jsonify({'download_url': f'/download/{output_filename}'})

        elif action == 'extract':
            file = request.files.get('file')
            pages = request.form.get('pages')  # Expected format: "2,4,6"
            as_zip = request.form.get('as_zip') == 'true'
            if not file or not pages:
                return jsonify({'error': 'Missing file or pages to extract'}), 400
            file_path = save_file(file)
            result = pdf_engine.extract_pages(file_path, pages, app.config['OUTPUT_FOLDER'], as_zip, output_path)
            return jsonify({'download_url': f'/download/{os.path.basename(result)}'})

        elif action == 'reorder':
            file = request.files.get('file')
            new_order = request.form.get('order')  # Expected format: JSON list e.g. "[2, 0, 1]"
            if not file or not new_order:
                return jsonify({'error': 'Missing file or page order list'}), 400
            import json
            order_list = json.loads(new_order)
            file_path = save_file(file)
            pdf_engine.reorder_pages(file_path, order_list, output_path)
            return jsonify({'download_url': f'/download/{output_filename}'})

        else:
            return jsonify({'error': f'Unsupported organization action: {action}'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/optimize', methods=['POST'])
def api_optimize():
    try:
        action = request.form.get('action')
        file = request.files.get('file')
        if not file:
            return jsonify({'error': 'No file uploaded'}), 400

        file_path = save_file(file)
        output_filename = f"optimized_{uuid.uuid4().hex[:8]}.pdf"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

        if action == 'compress':
            level = request.form.get('level', 'regular')  # extreme, high, regular
            pdf_engine.compress_pdf(file_path, level, output_path)
            return jsonify({'download_url': f'/download/{output_filename}'})
        elif action == 'repair':
            pdf_engine.repair_pdf(file_path, output_path)
            return jsonify({'download_url': f'/download/{output_filename}'})
        else:
            return jsonify({'error': f'Unsupported optimization action: {action}'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/convert', methods=['POST'])
def api_convert():
    try:
        action = request.form.get('action')  # to_pdf, from_pdf
        target_format = request.form.get('format')  # docx, pptx, xlsx, jpg, pdfa, html
        file = request.files.get('file')
        url = request.form.get('url')

        if action == 'to_pdf':
            output_filename = f"converted_{uuid.uuid4().hex[:8]}.pdf"
            output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

            if target_format == 'html':
                if not url:
                    return jsonify({'error': 'URL is required for HTML to PDF'}), 400
                pdf_engine.html_to_pdf(url, output_path)
                return jsonify({'download_url': f'/download/{output_filename}'})
            
            if not file:
                return jsonify({'error': 'No file uploaded'}), 400
            file_path = save_file(file)

            if target_format == 'jpg':
                # Can be multiple image files
                files = request.files.getlist('file')
                file_paths = [save_file(f) for f in files]
                orientation = request.form.get('orientation', 'portrait')
                margin = int(request.form.get('margin', '0'))
                pdf_engine.jpg_to_pdf(file_paths, output_path, orientation, margin)
            elif target_format in ['docx', 'doc']:
                pdf_engine.docx_to_pdf(file_path, output_path)
            elif target_format in ['pptx', 'ppt']:
                pdf_engine.pptx_to_pdf(file_path, output_path)
            elif target_format in ['xlsx', 'xls']:
                pdf_engine.xlsx_to_pdf(file_path, output_path)
            else:
                return jsonify({'error': f'Unsupported conversion target format: {target_format}'}), 400

            return jsonify({'download_url': f'/download/{output_filename}'})

        elif action == 'from_pdf':
            if not file:
                return jsonify({'error': 'No file uploaded'}), 400
            file_path = save_file(file)

            if target_format in ['docx', 'doc']:
                output_filename = f"converted_{uuid.uuid4().hex[:8]}.docx"
                output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
                pdf_engine.pdf_to_docx(file_path, output_path)
                return jsonify({'download_url': f'/download/{output_filename}'})
            elif target_format in ['pptx', 'ppt']:
                output_filename = f"converted_{uuid.uuid4().hex[:8]}.pptx"
                output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
                pdf_engine.pdf_to_pptx(file_path, output_path)
                return jsonify({'download_url': f'/download/{output_filename}'})
            elif target_format in ['xlsx', 'xls']:
                output_filename = f"converted_{uuid.uuid4().hex[:8]}.xlsx"
                output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
                pdf_engine.pdf_to_xlsx(file_path, output_path)
                return jsonify({'download_url': f'/download/{output_filename}'})
            elif target_format == 'jpg':
                # Convert PDF pages to images. Will zip if multiple pages, else single image
                result = pdf_engine.pdf_to_jpg(file_path, app.config['OUTPUT_FOLDER'])
                return jsonify({'download_url': f'/download/{os.path.basename(result)}'})
            elif target_format == 'pdfa':
                output_filename = f"pdfa_{uuid.uuid4().hex[:8]}.pdf"
                output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
                pdf_engine.pdf_to_pdfa(file_path, output_path)
                return jsonify({'download_url': f'/download/{output_filename}'})
            else:
                return jsonify({'error': f'Unsupported conversion target format: {target_format}'}), 400
        else:
            return jsonify({'error': 'Invalid conversion action'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/edit', methods=['POST'])
def api_edit():
    try:
        action = request.form.get('action')
        file = request.files.get('file')
        if not file:
            return jsonify({'error': 'No PDF file uploaded'}), 400

        file_path = save_file(file)
        output_filename = f"edited_{uuid.uuid4().hex[:8]}.pdf"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

        if action == 'text_edit':
            search_text = request.form.get('search_text')
            replace_text = request.form.get('replace_text')
            if not search_text:
                return jsonify({'error': 'Search text is required for editing'}), 400
            pdf_engine.edit_pdf_text(file_path, search_text, replace_text, output_path)

        elif action == 'add_elements':
            import json
            elements_data = request.form.get('elements')  # JSON array containing items (images/shapes)
            if not elements_data:
                return jsonify({'error': 'Missing elements specification'}), 400
            elements = json.loads(elements_data)
            # Elements may contain temporary image uploads. We need to save those too if any.
            # E.g. {"type": "image", "file_idx": 0, "x": 10, "y": 20, ...}
            # The images can be passed as files in the multipart form, e.g. image_0, image_1...
            for element in elements:
                if element.get('type') == 'image' and 'file_key' in element:
                    image_file = request.files.get(element['file_key'])
                    if image_file:
                        element['image_path'] = save_file(image_file)
            pdf_engine.add_images_and_shapes(file_path, elements, output_path)

        elif action == 'annotate':
            import json
            annotations_data = request.form.get('annotations')
            if not annotations_data:
                return jsonify({'error': 'Missing annotations list'}), 400
            annotations = json.loads(annotations_data)
            pdf_engine.annotate_pdf(file_path, annotations, output_path)

        elif action == 'page_numbers':
            format_str = request.form.get('format', 'Page {page} of {total}')
            position = request.form.get('position', 'bottom_right') # bottom_left, bottom_center, bottom_right, top_left, etc.
            font_name = request.form.get('font_name', 'Courier')
            font_size = int(request.form.get('font_size', '10'))
            font_color = request.form.get('font_color', '#39ff14')  # default neon green
            pdf_engine.add_page_numbers(file_path, output_path, format_str, position, font_name, font_size, font_color)

        elif action == 'watermark':
            text = request.form.get('text', 'RESTRICTED')
            opacity = float(request.form.get('opacity', '0.3'))
            rotation = int(request.form.get('rotation', '45'))
            font_name = request.form.get('font_name', 'Helvetica-Bold')
            font_size = int(request.form.get('font_size', '48'))
            color = request.form.get('color', '#39ff14')
            pdf_engine.add_watermark(file_path, output_path, text, opacity, rotation, font_name, font_size, color)

        elif action == 'rotate':
            import json
            rotation_map = json.loads(request.form.get('rotation_map', '{}')) # e.g. {"0": 90, "1": 180}
            pdf_engine.rotate_pdf(file_path, rotation_map, output_path)

        elif action == 'crop':
            import json
            crop_data = json.loads(request.form.get('crop_data', '{}'))
            # Expected: {"page": 0, "x": 10, "y": 10, "w": 100, "h": 100} or list of crop rects
            pdf_engine.crop_pdf(file_path, crop_data, output_path)

        elif action == 'fill_form':
            import json
            field_data = json.loads(request.form.get('fields', '{}'))
            pdf_engine.fill_pdf_form(file_path, field_data, output_path)

        elif action == 'get_fields':
            fields = pdf_engine.get_pdf_form_fields(file_path)
            return jsonify({'fields': fields})

        elif action == 'bookmarks':
            import json
            bookmarks = json.loads(request.form.get('bookmarks', '[]'))
            # e.g. [{"title": "Chapter 1", "page": 0}, {"title": "Chapter 2", "page": 5}]
            pdf_engine.add_bookmarks(file_path, bookmarks, output_path)

        elif action == 'attachments':
            # Support attaching files into the PDF layer
            attachments = []
            files = request.files.getlist('attachments')
            for f in files:
                attachments.append(save_file(f))
            pdf_engine.insert_attachments(file_path, attachments, output_path)

        elif action == 'redact':
            import json
            redaction_areas = json.loads(request.form.get('redactions', '[]'))
            # e.g. [{"page": 0, "rect": [x0, y0, x1, y1]}, ...] or search term redaction
            pdf_engine.redact_pdf(file_path, redaction_areas, output_path)

        else:
            return jsonify({'error': f'Unsupported edit action: {action}'}), 400

        return jsonify({'download_url': f'/download/{output_filename}'})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/security', methods=['POST'])
def api_security():
    try:
        action = request.form.get('action')
        file = request.files.get('file')
        if not file:
            return jsonify({'error': 'No file uploaded'}), 400

        output_filename = f"sec_{uuid.uuid4().hex[:8]}.pdf"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

        if action == 'protect':
            password = request.form.get('password')
            if not password:
                return jsonify({'error': 'Password required for encryption'}), 400
            file_path = save_file(file)
            pdf_engine.protect_pdf(file_path, password, output_path)
            return jsonify({'download_url': f'/download/{output_filename}'})

        elif action == 'unlock':
            password = request.form.get('password', '') # empty if unencrypted
            file_path = save_file(file)
            pdf_engine.unlock_pdf(file_path, password, output_path)
            return jsonify({'download_url': f'/download/{output_filename}'})

        elif action == 'sign':
            # Signatures can be drawing data or image upload
            signature_file = request.files.get('signature_image')
            signature_path = None
            if signature_file:
                signature_path = save_file(signature_file)
            
            import json
            sig_meta = json.loads(request.form.get('meta', '{}'))
            # Expected meta: {"page": 0, "x": 100, "y": 200, "w": 150, "h": 50, "drawing_data": "..."}
            sig_meta['signature_path'] = signature_path
            
            file_path = save_file(file)
            pdf_engine.sign_pdf(file_path, sig_meta, output_path)
            return jsonify({'download_url': f'/download/{output_filename}'})

        elif action == 'compare':
            file2 = request.files.get('file2')
            if not file2:
                return jsonify({'error': 'Second PDF file is required for comparison'}), 400
            file1_path = save_file(file)
            file2_path = save_file(file2)
            
            # The comparison result is generated as an HTML text-diff page
            diff_filename = f"diff_{uuid.uuid4().hex[:8]}.html"
            diff_path = os.path.join(app.config['OUTPUT_FOLDER'], diff_filename)
            pdf_engine.compare_pdfs(file1_path, file2_path, diff_path)
            return jsonify({'download_url': f'/download/{diff_filename}'})

        else:
            return jsonify({'error': f'Unsupported security action: {action}'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/scan', methods=['POST'])
def api_scan():
    try:
        # Expect multiple image blobs representing scanned pages
        images = request.files.getlist('images')
        if not images:
            return jsonify({'error': 'No scanned frames uploaded'}), 400

        output_filename = f"scanned_{uuid.uuid4().hex[:8]}.pdf"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        
        file_paths = [save_file(img) for img in images]
        # Treat as JPG to PDF with 0 margins
        pdf_engine.jpg_to_pdf(file_paths, output_path, orientation='portrait', margin=0)
        
        return jsonify({'download_url': f'/download/{output_filename}'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
