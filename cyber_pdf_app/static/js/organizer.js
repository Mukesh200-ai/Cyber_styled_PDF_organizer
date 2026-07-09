// Organizer modules controller
let currentTab = 'merge';
let selectedFilesMerge = [];
let fileToRemovePages = null;
let fileToExtractPages = null;
let fileToReorderPages = null;

let selectedRemovePages = new Set();
let selectedExtractPages = new Set();

function logMsg(msg, isError = false, isSuccess = false) {
    const consoleBox = document.getElementById('organize-log');
    const p = document.createElement('p');
    p.innerText = `[${new Date().toLocaleTimeString()}] ${msg}`;
    if (isError) p.className = 'stdout-error';
    if (isSuccess) p.className = 'stdout-success';
    consoleBox.appendChild(p);
    consoleBox.scrollTop = consoleBox.scrollHeight;
}

function switchSubTab(tabName) {
    currentTab = tabName;
    document.querySelectorAll('.subtab-content').forEach(el => el.style.display = 'none');
    document.getElementById(`subtab-${tabName}`).style.display = 'block';
    logMsg(`Switched command scope to: ${tabName.toUpperCase()}`);
}

// Drag & Drop visual events binder
const dropzones = ['merge-dropzone', 'split-dropzone', 'remove-dropzone', 'extract-dropzone', 'reorder-dropzone'];
dropzones.forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener('dragover', (e) => { e.preventDefault(); el.classList.add('dragover'); });
    el.addEventListener('dragleave', () => { el.classList.remove('dragover'); });
    el.addEventListener('drop', (e) => {
        e.preventDefault();
        el.classList.remove('dragover');
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleUploadedFiles(id, files);
        }
    });
});

// File input handlers
document.getElementById('merge-input').addEventListener('change', function() { handleUploadedFiles('merge-dropzone', this.files); });
document.getElementById('split-input').addEventListener('change', function() { handleUploadedFiles('split-dropzone', this.files); });
document.getElementById('remove-input').addEventListener('change', function() { handleUploadedFiles('remove-dropzone', this.files); });
document.getElementById('extract-input').addEventListener('change', function() { handleUploadedFiles('extract-dropzone', this.files); });
document.getElementById('reorder-input').addEventListener('change', function() { handleUploadedFiles('reorder-dropzone', this.files); });

function handleUploadedFiles(zoneId, files) {
    if (zoneId === 'merge-dropzone') {
        for (let f of files) {
            if (f.type === 'application/pdf') {
                selectedFilesMerge.push(f);
                logMsg(`Queued file: ${f.name} (${(f.size/1024/1024).toFixed(2)} MB)`);
            } else {
                logMsg(`Skipped file ${f.name}: Not a PDF`, true);
            }
        }
        renderMergeQueue();
    } else if (zoneId === 'split-dropzone') {
        const file = files[0];
        if (file && file.type === 'application/pdf') {
            logMsg(`Loaded document for split: ${file.name}`);
            document.getElementById('split-settings').style.display = 'block';
            renderPDFPreviews(file, 'split-preview');
        }
    } else if (zoneId === 'remove-dropzone') {
        fileToRemovePages = files[0];
        if (fileToRemovePages && fileToRemovePages.type === 'application/pdf') {
            logMsg(`Loaded document for dissection: ${fileToRemovePages.name}`);
            selectedRemovePages.clear();
            document.getElementById('remove-settings').style.display = 'block';
            renderPDFPreviews(fileToRemovePages, 'remove-preview', (item, idx) => {
                if (selectedRemovePages.has(idx)) {
                    selectedRemovePages.delete(idx);
                    item.style.borderColor = 'var(--border-color)';
                    item.style.boxShadow = 'var(--neon-green-glow)';
                } else {
                    selectedRemovePages.add(idx);
                    item.style.borderColor = 'var(--neon-pink)';
                    item.style.boxShadow = 'var(--neon-pink-glow)';
                }
                logMsg(`Removal queue status: Selected ${selectedRemovePages.size} pages.`);
            });
        }
    } else if (zoneId === 'extract-dropzone') {
        fileToExtractPages = files[0];
        if (fileToExtractPages && fileToExtractPages.type === 'application/pdf') {
            logMsg(`Loaded document for harvesting: ${fileToExtractPages.name}`);
            selectedExtractPages.clear();
            document.getElementById('extract-settings').style.display = 'block';
            renderPDFPreviews(fileToExtractPages, 'extract-preview', (item, idx) => {
                if (selectedExtractPages.has(idx)) {
                    selectedExtractPages.delete(idx);
                    item.style.borderColor = 'var(--border-color)';
                    item.style.boxShadow = 'var(--neon-green-glow)';
                } else {
                    selectedExtractPages.add(idx);
                    item.style.borderColor = 'var(--neon-cyan)';
                    item.style.boxShadow = 'var(--neon-cyan-glow)';
                }
                logMsg(`Extraction harvest status: Selected ${selectedExtractPages.size} pages.`);
            });
        }
    } else if (zoneId === 'reorder-dropzone') {
        fileToReorderPages = files[0];
        if (fileToReorderPages && fileToReorderPages.type === 'application/pdf') {
            logMsg(`Loaded document for restructuring: ${fileToReorderPages.name}`);
            document.getElementById('reorder-settings').style.display = 'block';
            renderPDFPreviews(fileToReorderPages, 'reorder-preview', null, true);
        }
    }
}

// Render Merge Queue with Drag-Reorder
function renderMergeQueue() {
    const list = document.getElementById('merge-file-list');
    list.innerHTML = '';
    
    if (selectedFilesMerge.length > 0) {
        document.getElementById('merge-files-container').style.display = 'block';
        document.getElementById('execute-merge-btn').style.display = 'inline-block';
    }
    
    selectedFilesMerge.forEach((file, index) => {
        const item = document.createElement('div');
        item.className = 'file-item';
        item.dataset.fileIndex = index;
        item.setAttribute('draggable', 'true');
        
        // Drag Events
        item.addEventListener('dragstart', function(e) {
            e.dataTransfer.setData('text/plain', index);
            this.style.opacity = '0.5';
        });
        item.addEventListener('dragover', (e) => e.preventDefault());
        item.addEventListener('drop', function(e) {
            e.preventDefault();
            const sourceIndex = parseInt(e.dataTransfer.getData('text/plain'));
            const targetIndex = parseInt(this.dataset.fileIndex);
            
            // Swap files in array
            const temp = selectedFilesMerge[sourceIndex];
            selectedFilesMerge.splice(sourceIndex, 1);
            selectedFilesMerge.splice(targetIndex, 0, temp);
            
            renderMergeQueue();
        });
        item.addEventListener('dragend', function() {
            this.style.opacity = '1.0';
        });

        const thumb = document.createElement('div');
        thumb.className = 'page-thumbnail';
        thumb.innerText = `[PDF ${index+1}]`;
        
        const label = document.createElement('div');
        label.className = 'file-name';
        label.innerText = file.name;
        
        const remove = document.createElement('button');
        remove.className = 'remove-btn';
        remove.innerText = 'X';
        remove.onclick = (e) => {
            e.stopPropagation();
            selectedFilesMerge.splice(index, 1);
            logMsg(`Removed from queue: ${file.name}`);
            renderMergeQueue();
        };

        item.appendChild(thumb);
        item.appendChild(label);
        item.appendChild(remove);
        list.appendChild(item);
    });

    if (selectedFilesMerge.length === 0) {
        document.getElementById('merge-files-container').style.display = 'none';
        document.getElementById('execute-merge-btn').style.display = 'none';
    }
}

// Render Page Previews using PDF.js
async function renderPDFPreviews(file, containerId, onClickCallback = null, enableDragAndDrop = false) {
    const fileReader = new FileReader();
    logMsg(`Generating vector thumbnails for ${file.name}...`);
    
    fileReader.onload = async function() {
        try {
            const typedarray = new Uint8Array(this.result);
            const pdf = await pdfjsLib.getDocument(typedarray).promise;
            const container = document.getElementById(containerId);
            container.innerHTML = '';
            
            for (let pageNum = 1; pageNum <= pdf.numPages; pageNum++) {
                const page = await pdf.getPage(pageNum);
                const viewport = page.getViewport({ scale: 0.2 });
                
                const canvas = document.createElement('canvas');
                canvas.width = viewport.width;
                canvas.height = viewport.height;
                const ctx = canvas.getContext('2d');
                
                await page.render({ canvasContext: ctx, viewport: viewport }).promise;
                
                const item = document.createElement('div');
                item.className = 'file-item';
                item.dataset.pageIndex = pageNum - 1;
                
                if (enableDragAndDrop) {
                    item.setAttribute('draggable', 'true');
                    item.addEventListener('dragstart', handlePageDragStart);
                    item.addEventListener('dragover', (e) => e.preventDefault());
                    item.addEventListener('drop', handlePageDrop);
                    item.addEventListener('dragend', handlePageDragEnd);
                }
                
                const thumb = document.createElement('div');
                thumb.className = 'page-thumbnail';
                thumb.appendChild(canvas);
                
                const label = document.createElement('div');
                label.className = 'file-name';
                label.innerText = `Page ${pageNum}`;
                
                item.appendChild(thumb);
                item.appendChild(label);
                
                if (onClickCallback) {
                    item.addEventListener('click', () => onClickCallback(item, pageNum - 1));
                }
                
                container.appendChild(item);
            }
            logMsg(`Successfully rendered ${pdf.numPages} page thumbnails.`, false, true);
        } catch (err) {
            logMsg(`Error rendering PDF thumbnails: ${err.message}`, true);
        }
    };
    fileReader.readAsArrayBuffer(file);
}

// Page Drag and Drop
let dragSrcPage = null;
function handlePageDragStart(e) {
    dragSrcPage = this;
    this.style.opacity = '0.4';
    e.dataTransfer.effectAllowed = 'move';
}
function handlePageDragEnd() {
    this.style.opacity = '1.0';
}
function handlePageDrop(e) {
    e.preventDefault();
    if (dragSrcPage !== this) {
        // Swap node placements inside parent container
        const parent = this.parentNode;
        const children = Array.from(parent.children);
        const srcIdx = children.indexOf(dragSrcPage);
        const destIdx = children.indexOf(this);
        
        if (srcIdx < destIdx) {
            parent.insertBefore(dragSrcPage, this.nextSibling);
        } else {
            parent.insertBefore(dragSrcPage, this);
        }
    }
}

// AJAX EXECUTION
async function executeMerge() {
    if (selectedFilesMerge.length < 2) return logMsg("Error: Merge requires at least 2 files.", true);
    
    logMsg("Contacting secure PDF compiler API...");
    const formData = new FormData();
    formData.append('action', 'merge');
    selectedFilesMerge.forEach(file => formData.append('files', file));
    
    sendAjax('/api/organize', formData);
}

async function executeSplit() {
    const file = document.getElementById('split-input').files[0] || fileToSplit;
    const ranges = document.getElementById('split-ranges').value;
    if (!ranges) return logMsg("Error: Missing page ranges.", true);
    
    logMsg("Spinning up splitting subsystem...");
    const formData = new FormData();
    formData.append('action', 'split');
    formData.append('file', file);
    formData.append('ranges', ranges);
    
    sendAjax('/api/organize', formData);
}

async function executeRemove() {
    if (selectedRemovePages.size === 0) return logMsg("Error: Select at least one page to delete.", true);
    
    logMsg("Formatting page removal matrix...");
    const sortedPages = Array.from(selectedRemovePages).map(idx => idx + 1).sort((a,b)=>a-b);
    const formData = new FormData();
    formData.append('action', 'remove');
    formData.append('file', fileToRemovePages);
    formData.append('pages', sortedPages.join(','));
    
    sendAjax('/api/organize', formData);
}

async function executeExtract() {
    if (selectedExtractPages.size === 0) return logMsg("Error: Select at least one page to harvest.", true);
    
    logMsg("Harvesting selected layers...");
    const sortedPages = Array.from(selectedExtractPages).map(idx => idx + 1).sort((a,b)=>a-b);
    const asZip = document.getElementById('extract-zip').checked;
    
    const formData = new FormData();
    formData.append('action', 'extract');
    formData.append('file', fileToExtractPages);
    formData.append('pages', sortedPages.join(','));
    formData.append('as_zip', asZip ? 'true' : 'false');
    
    sendAjax('/api/organize', formData);
}

async function executeReorder() {
    const previewList = document.getElementById('reorder-preview');
    const childNodes = Array.from(previewList.children);
    const newOrder = childNodes.map(node => parseInt(node.dataset.pageIndex));
    
    logMsg(`Re-compiling document. New order: [${newOrder.join(', ')}]`);
    
    const formData = new FormData();
    formData.append('action', 'reorder');
    formData.append('file', fileToReorderPages);
    formData.append('order', JSON.stringify(newOrder));
    
    sendAjax('/api/organize', formData);
}

// Universal AJAX sender
async function sendAjax(url, formData) {
    try {
        const response = await fetch(url, {
            method: 'POST',
            body: formData
        });
        const result = await response.json();
        
        if (response.ok && result.download_url) {
            logMsg(`Core execution [SUCCESS]. Output file compiled.`, false, true);
            
            // Generate a flashing download console link
            const downloadBtn = document.createElement('a');
            downloadBtn.href = result.download_url;
            downloadBtn.className = 'cyber-button';
            downloadBtn.style.borderColor = 'var(--neon-cyan)';
            downloadBtn.style.color = 'var(--neon-cyan)';
            downloadBtn.style.marginTop = '10px';
            downloadBtn.style.display = 'block';
            downloadBtn.innerText = `DOWNLOAD: ${result.download_url.split('/').pop()}`;
            
            document.getElementById('organize-log').appendChild(downloadBtn);
            document.getElementById('organize-log').scrollTop = document.getElementById('organize-log').scrollHeight;
        } else {
            logMsg(`Daemon error: ${result.error || 'Unknown server error'}`, true);
        }
    } catch (err) {
        logMsg(`Fatal network exception: ${err.message}`, true);
    }
}
