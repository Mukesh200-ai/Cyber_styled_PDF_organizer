// Editor Workspace controller
let activePdfFile = null;
let pdfDocInstance = null;
let currentEditPage = 0;
let viewportScale = 1.0;

let currentEditTab = 'text';

// Queued editing elements
let queuedAnnotations = [];
let queuedShapes = [];
let queuedBookmarks = [];

// Drawing state
let isDrawing = false;
let startX = 0;
let startY = 0;
let currentPath = [];

const renderCanvas = document.getElementById('pdf-render-canvas');
const drawCanvas = document.getElementById('overlay-drawing-canvas');
const drawCtx = drawCanvas.getContext('2d');

function logMsg(msg, isError = false, isSuccess = false) {
    const consoleBox = document.getElementById('edit-log');
    const p = document.createElement('p');
    p.innerText = `[${new Date().toLocaleTimeString()}] ${msg}`;
    if (isError) p.className = 'stdout-error';
    if (isSuccess) p.className = 'stdout-success';
    consoleBox.appendChild(p);
    consoleBox.scrollTop = consoleBox.scrollHeight;
}

function switchEditTab(tabName) {
    currentEditTab = tabName;
    document.querySelectorAll('.edit-tab-content').forEach(el => el.style.display = 'none');
    document.getElementById(`edittab-${tabName}`).style.display = 'block';
    logMsg(`Selected edit subroutine: ${tabName.toUpperCase()}`);
}

function switchMarkupTool() {
    const tool = document.getElementById('markup-tool').value;
    logMsg(`Selected markup tool: ${tool.toUpperCase()}`);
    
    const pinGroup = document.getElementById('comment-text-group');
    if (tool === 'comment') {
        pinGroup.style.display = 'block';
    } else {
        pinGroup.style.display = 'none';
    }
}

// Handle PDF selection and loading
document.getElementById('editor-pdf-file').addEventListener('change', async function() {
    activePdfFile = this.files[0];
    if (activePdfFile && activePdfFile.type === 'application/pdf') {
        logMsg(`Loading active document workspace: ${activePdfFile.name}`);
        
        const fileReader = new FileReader();
        fileReader.onload = async function() {
            try {
                const typedarray = new Uint8Array(this.result);
                pdfDocInstance = await pdfjsLib.getDocument(typedarray).promise;
                currentEditPage = 0;
                
                document.getElementById('pdf-page-indicator').style.display = 'inline-block';
                document.getElementById('total-pages-num').innerText = pdfDocInstance.numPages;
                document.getElementById('canvas-frame').style.display = 'block';
                document.getElementById('viewport-placeholder').style.display = 'none';
                
                await renderPage(currentEditPage);
                logMsg(`Workspace loaded. PDF pages: ${pdfDocInstance.numPages}`, false, true);
            } catch (err) {
                logMsg(`Failed parsing workspace: ${err.message}`, true);
            }
        };
        fileReader.readAsArrayBuffer(activePdfFile);
    }
});

// Render selected page
async function renderPage(pageNum) {
    if (!pdfDocInstance) return;
    logMsg(`Rendering layer map page ${pageNum + 1}...`);
    
    const page = await pdfDocInstance.getPage(pageNum + 1);
    
    // Auto-fit viewport size to wrapper container width
    const containerWidth = document.getElementById('viewport-wrapper').clientWidth - 40;
    const defaultViewport = page.getViewport({ scale: 1.0 });
    viewportScale = containerWidth / defaultViewport.width;
    
    const viewport = page.getViewport({ scale: viewportScale });
    
    renderCanvas.width = viewport.width;
    renderCanvas.height = viewport.height;
    
    drawCanvas.width = viewport.width;
    drawCanvas.height = viewport.height;
    
    const renderCtx = renderCanvas.getContext('2d');
    await page.render({ canvasContext: renderCtx, viewport: viewport }).promise;
    
    document.getElementById('current-page-num').innerText = pageNum + 1;
    clearOverlayCanvas();
}

function changeEditPage(offset) {
    if (!pdfDocInstance) return;
    const target = currentEditPage + offset;
    if (0 <= target && target < pdfDocInstance.numPages) {
        currentEditPage = target;
        renderPage(currentEditPage);
    }
}

function clearOverlayCanvas() {
    drawCtx.clearRect(0, 0, drawCanvas.width, drawCanvas.height);
}

// Mouse coordinates trackers for Drawing Overlay Canvas
drawCanvas.addEventListener('mousedown', startDrawing);
drawCanvas.addEventListener('mousemove', drawElement);
drawCanvas.addEventListener('mouseup', stopDrawing);

function startDrawing(e) {
    const tool = document.getElementById('markup-tool').value;
    if (tool === 'none') return;
    
    isDrawing = true;
    const rect = drawCanvas.getBoundingClientRect();
    startX = e.clientX - rect.left;
    startY = e.clientY - rect.top;
    
    currentPath = [[startX, startY]];
}

function drawElement(e) {
    if (!isDrawing) return;
    
    const rect = drawCanvas.getBoundingClientRect();
    const curX = e.clientX - rect.left;
    const curY = e.clientY - rect.top;
    
    const tool = document.getElementById('markup-tool').value;
    const color = document.getElementById('markup-color').value;
    
    // Clear canvas frame first and redraw previous items to prevent smear
    clearOverlayCanvas();
    drawCtx.strokeStyle = color;
    drawCtx.fillStyle = color + "44"; // transparent fill
    drawCtx.lineWidth = 2;
    
    if (tool === 'freehand') {
        currentPath.push([curX, curY]);
        drawCtx.beginPath();
        drawCtx.moveTo(currentPath[0][0], currentPath[0][1]);
        for (let pt of currentPath) {
            drawCtx.lineTo(pt[0], pt[1]);
        }
        drawCtx.stroke();
    } else if (tool === 'rect' || tool === 'redact' || tool === 'highlight' || tool === 'underline' || tool === 'strikeout') {
        const w = curX - startX;
        const h = curY - startY;
        
        if (tool === 'redact') drawCtx.fillStyle = "#000000"; // solid black redactions
        
        drawCtx.beginPath();
        drawCtx.rect(startX, startY, w, h);
        drawCtx.stroke();
        drawCtx.fill();
    } else if (tool === 'line') {
        drawCtx.beginPath();
        drawCtx.moveTo(startX, startY);
        drawCtx.lineTo(curX, curY);
        drawCtx.stroke();
    } else if (tool === 'arrow') {
        drawCtx.beginPath();
        drawCtx.moveTo(startX, startY);
        drawCtx.lineTo(curX, curY);
        drawCtx.stroke();
        
        // Draw head
        const angle = Math.atan2(curY - startY, curX - startX);
        const headlen = 10;
        drawCtx.beginPath();
        drawCtx.moveTo(curX, curY);
        drawCtx.lineTo(curX - headlen * Math.cos(angle - Math.PI / 6), curY - headlen * Math.sin(angle - Math.PI / 6));
        drawCtx.moveTo(curX, curY);
        drawCtx.lineTo(curX - headlen * Math.cos(angle + Math.PI / 6), curY - headlen * Math.sin(angle + Math.PI / 6));
        drawCtx.stroke();
    }
}

function stopDrawing(e) {
    if (!isDrawing) return;
    isDrawing = false;
    
    const rect = drawCanvas.getBoundingClientRect();
    const endX = e.clientX - rect.left;
    const endY = e.clientY - rect.top;
    
    const tool = document.getElementById('markup-tool').value;
    const color = document.getElementById('markup-color').value;
    
    // Save element, mapping screen coordinates to original PDF points (1/viewportScale)
    const scale = 1 / viewportScale;
    
    const pX0 = startX * scale;
    const pY0 = startY * scale;
    const pX1 = endX * scale;
    const pY1 = endY * scale;
    const pW = (endX - startX) * scale;
    const pH = (endY - startY) * scale;
    
    if (tool === 'freehand') {
        const scaledPoints = currentPath.map(pt => [pt[0] * scale, pt[1] * scale]);
        queuedAnnotations.push({
            type: 'drawing',
            points: scaledPoints,
            color: color,
            width: 2,
            page: currentEditPage
        });
        logMsg(`Queued Freehand brush stroke on Page ${currentEditPage + 1}.`);
    } else if (tool === 'highlight' || tool === 'underline' || tool === 'strikeout') {
        queuedAnnotations.push({
            type: tool,
            x0: pX0, y0: pY0, x1: pX1, y1: pY1,
            color: color,
            page: currentEditPage
        });
        logMsg(`Queued ${tool.toUpperCase()} box on Page ${currentEditPage + 1}.`);
    } else if (tool === 'comment') {
        const txt = document.getElementById('comment-text').value;
        if (!txt) return logMsg("Error: Comment pin requires text.", true);
        queuedAnnotations.push({
            type: 'comment',
            x: pX0, y: pY0,
            text: txt,
            page: currentEditPage
        });
        logMsg(`Queued comment pin at [${pX0.toFixed(0)}, ${pY0.toFixed(0)}] on Page ${currentEditPage + 1}.`);
        document.getElementById('comment-text').value = '';
    } else if (tool === 'redact') {
        // Redaction is mapped to its special array
        queuedShapes.push({
            type: 'redact',
            rect: [pX0, pY0, pX1, pY1],
            page: currentEditPage
        });
        logMsg(`Queued Redaction cover at [${pX0.toFixed(0)}, ${pY0.toFixed(0)}] on Page ${currentEditPage + 1}.`);
    } else if (tool === 'rect') {
        queuedShapes.push({
            type: 'rect',
            x: pX0, y: pY0, w: pW, h: pH,
            color: color,
            fill: false,
            page: currentEditPage
        });
        logMsg(`Queued Rectangle shape on Page ${currentEditPage + 1}.`);
    } else if (tool === 'line' || tool === 'arrow') {
        queuedShapes.push({
            type: tool,
            x0: pX0, y0: pY0, x1: pX1, y1: pY1,
            color: color,
            width: 2,
            page: currentEditPage
        });
        logMsg(`Queued ${tool.toUpperCase()} line on Page ${currentEditPage + 1}.`);
    }
}

function clearMarkupQueue() {
    queuedAnnotations = [];
    queuedShapes = [];
    clearOverlayCanvas();
    logMsg("Markup queue purged.");
}


// BACKEND TRANSMISSION OPERATIONS
async function executeTextReplace() {
    if (!activePdfFile) return logMsg("Error: Select PDF workspace document.", true);
    const search = document.getElementById('search-text').value;
    const replace = document.getElementById('replace-text').value;
    if (!search) return logMsg("Error: Search string cannot be empty.", true);

    logMsg(`Searching for '${search}' and replacing with '${replace}'...`);
    const formData = new FormData();
    formData.append('action', 'text_edit');
    formData.append('file', activePdfFile);
    formData.append('search_text', search);
    formData.append('replace_text', replace);
    
    sendAjax('/api/edit', formData);
}

async function saveMarkupElements() {
    if (!activePdfFile) return logMsg("Error: Load PDF first.", true);
    
    // We can merge queuedAnnotations (highlights, drawings) and shapes (rects, arrows, redact)
    // Redactions are posted under action='redact' if there are only redactions, or shapes are posted.
    // Let's check: if we have redactions, we call redaction endpoint. If shapes/images, add_elements.
    // If annotations, annotate.
    // To support compiling everything in one go, we can make sequential requests or support it.
    // Let's do it clean: process annotations, then shapes, then redactions.
    // If the queue has redactions, apply those.
    
    if (queuedAnnotations.length > 0) {
        logMsg(`Sending ${queuedAnnotations.length} annotations to PDF compiler...`);
        const formData = new FormData();
        formData.append('action', 'annotate');
        formData.append('file', activePdfFile);
        formData.append('annotations', JSON.stringify(queuedAnnotations));
        await sendAjax('/api/edit', formData, false);
    }
    
    // Extract redactions vs standard shapes
    const redactions = queuedShapes.filter(s => s.type === 'redact');
    const shapes = queuedShapes.filter(s => s.type !== 'redact');
    
    // Support image embedding in shapes
    const imageInput = document.getElementById('image-embed-file');
    const imageFile = imageInput.files[0];
    if (imageFile) {
        // Embed image centered on the page at scale 150x150
        const page = await pdfDocInstance.getPage(currentEditPage);
        const w = page.view[2];
        const h = page.view[3];
        shapes.push({
            type: 'image',
            file_key: 'image_embed_file_data',
            x: w/2 - 75, y: h/2 - 75, w: 150, h: 150,
            page: currentEditPage
        });
    }

    if (shapes.length > 0) {
        logMsg(`Sending ${shapes.length} shapes and images to PDF compiler...`);
        const formData = new FormData();
        formData.append('action', 'add_elements');
        formData.append('file', activePdfFile);
        formData.append('elements', JSON.stringify(shapes));
        if (imageFile) {
            formData.append('image_embed_file_data', imageFile);
        }
        await sendAjax('/api/edit', formData, false);
        imageInput.value = '';
    }
    
    if (redactions.length > 0) {
        logMsg(`Executing secure redaction block wipe...`);
        const formData = new FormData();
        formData.append('action', 'redact');
        formData.append('file', activePdfFile);
        formData.append('redactions', JSON.stringify(redactions));
        await sendAjax('/api/edit', formData, false);
    }
    
    clearMarkupQueue();
}

async function executeWatermark() {
    if (!activePdfFile) return logMsg("Error: Workspace document empty.", true);
    logMsg("Generating transparent watermark stamp...");
    
    const formData = new FormData();
    formData.append('action', 'watermark');
    formData.append('file', activePdfFile);
    formData.append('text', document.getElementById('wm-text').value);
    formData.append('opacity', document.getElementById('wm-opacity').value);
    formData.append('rotation', document.getElementById('wm-rotation').value);
    formData.append('color', document.getElementById('wm-color').value);
    
    sendAjax('/api/edit', formData);
}

async function executePageNumbers() {
    if (!activePdfFile) return logMsg("Error: Workspace document empty.", true);
    logMsg("Stamping numerical footers...");
    
    const formData = new FormData();
    formData.append('action', 'page_numbers');
    formData.append('file', activePdfFile);
    formData.append('format', document.getElementById('pn-format').value);
    formData.append('position', document.getElementById('pn-position').value);
    
    sendAjax('/api/edit', formData);
}

// FORM FIELD QUERY & FILL
async function queryFormFields() {
    if (!activePdfFile) return logMsg("Error: Load PDF document.", true);
    logMsg("Interrogating PDF form schemas...");
    
    const formData = new FormData();
    formData.append('action', 'get_fields');
    formData.append('file', activePdfFile);
    
    try {
        const response = await fetch('/api/edit', { method: 'POST', body: formData });
        const result = await response.json();
        
        if (response.ok && result.fields) {
            const container = document.getElementById('form-fields-container');
            container.innerHTML = '';
            
            if (result.fields.length === 0) {
                container.innerHTML = "<p style='color:#666;'>No active form fields detected.</p>";
                document.getElementById('save-form-fields-btn').style.display = 'none';
                return logMsg("Interrogation complete: 0 fields detected.");
            }
            
            result.fields.forEach(field => {
                const group = document.createElement('div');
                group.style.marginBottom = '10px';
                
                const label = document.createElement('label');
                label.innerText = `${field.name} (${field.type}):`;
                label.style.fontSize = '0.75rem';
                
                const input = document.createElement('input');
                input.type = 'text';
                input.className = 'form-field-input';
                input.dataset.fieldName = field.name;
                input.value = field.value || '';
                input.style.marginBottom = '0px';
                input.style.padding = '5px';
                
                group.appendChild(label);
                group.appendChild(input);
                container.appendChild(group);
            });
            
            document.getElementById('save-form-fields-btn').style.display = 'inline-block';
            logMsg(`Interrogation complete: Detected ${result.fields.length} form fields.`, false, true);
        }
    } catch (err) {
        logMsg(`Query error: ${err.message}`, true);
    }
}

async function executeFillForm() {
    const inputs = document.querySelectorAll('.form-field-input');
    const fields = {};
    inputs.forEach(input => {
        fields[input.dataset.fieldName] = input.value;
    });
    
    logMsg("Encoding form variables...");
    const formData = new FormData();
    formData.append('action', 'fill_form');
    formData.append('file', activePdfFile);
    formData.append('fields', JSON.stringify(fields));
    
    sendAjax('/api/edit', formData);
}

// BOOKMARKS QUEUE
function addBookmarkItem() {
    const title = document.getElementById('bookmark-title').value;
    const page = parseInt(document.getElementById('bookmark-page').value) - 1;
    if (!title || isNaN(page)) return logMsg("Error: Bookmark requires a title and valid page index.", true);
    
    queuedBookmarks.push({ title: title, page: page, level: 1 });
    
    const list = document.getElementById('bookmarks-queue-list');
    list.innerHTML = queuedBookmarks.map((b, i) => `<div>[${i+1}] "${b.title}" --&gt; Page ${b.page+1}</div>`).join('');
    
    document.getElementById('execute-bookmarks-btn').style.display = 'inline-block';
    logMsg(`Queued bookmark: "${title}" to target page ${page+1}`);
    
    document.getElementById('bookmark-title').value = '';
}

async function executeSaveBookmarks() {
    if (queuedBookmarks.length === 0) return;
    logMsg("Embedding bookmark nodes into PDF TOC outline...");
    
    const formData = new FormData();
    formData.append('action', 'bookmarks');
    formData.append('file', activePdfFile);
    formData.append('bookmarks', JSON.stringify(queuedBookmarks));
    
    sendAjax('/api/edit', formData);
    queuedBookmarks = [];
    document.getElementById('bookmarks-queue-list').innerHTML = '';
    document.getElementById('execute-bookmarks-btn').style.display = 'none';
}

// ATTACHMENTS
async function executeEmbedAttachment() {
    const attachInput = document.getElementById('attachment-input');
    const fileToEmbed = attachInput.files[0];
    if (!activePdfFile || !fileToEmbed) return logMsg("Error: load workspace PDF and choose a file to embed.", true);
    
    logMsg(`Embedding attachment '${fileToEmbed.name}' into PDF container layer...`);
    const formData = new FormData();
    formData.append('action', 'attachments');
    formData.append('file', activePdfFile);
    formData.append('attachments', fileToEmbed);
    
    sendAjax('/api/edit', formData);
    attachInput.value = '';
}

// Universal AJAX sender
async function sendAjax(url, formData, updateWorkspace = true) {
    try {
        const response = await fetch(url, {
            method: 'POST',
            body: formData
        });
        const result = await response.json();
        
        if (response.ok && result.download_url) {
            logMsg(`Core execution [SUCCESS]. Layer modification compiled.`, false, true);
            
            const btn = document.createElement('a');
            btn.href = result.download_url;
            btn.className = 'cyber-button';
            btn.style.borderColor = 'var(--neon-green)';
            btn.style.color = 'var(--neon-green)';
            btn.style.marginTop = '10px';
            btn.style.display = 'block';
            btn.innerText = `DOWNLOAD DOCUMENT: ${result.download_url.split('/').pop()}`;
            
            document.getElementById('edit-log').appendChild(btn);
            document.getElementById('edit-log').scrollTop = document.getElementById('edit-log').scrollHeight;
            
            if (updateWorkspace) {
                // Fetch the modified document so further edits build on top of it!
                const fileResponse = await fetch(result.download_url);
                const fileBlob = await fileResponse.blob();
                activePdfFile = new File([fileBlob], result.download_url.split('/').pop(), { type: 'application/pdf' });
                
                // Reload pdf instance in memory
                const fileReader = new FileReader();
                fileReader.onload = async function() {
                    pdfDocInstance = await pdfjsLib.getDocument(new Uint8Array(this.result)).promise;
                    renderPage(currentEditPage);
                };
                fileReader.readAsArrayBuffer(activePdfFile);
                logMsg("Workspace updated automatically to use compiled output.");
            }
        } else {
            logMsg(`Daemon error: ${result.error || 'Unknown server error'}`, true);
        }
    } catch (err) {
        logMsg(`Network execution failed: ${err.message}`, true);
    }
}

// Initialize on load
switchEditTab('text');
switchMarkupTool();
