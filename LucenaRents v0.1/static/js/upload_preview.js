document.addEventListener('DOMContentLoaded', function () {
    const dropzone = document.getElementById('photoDropzone');
    const fileInput = document.getElementById('id_photos_input');
    const previewContainer = document.getElementById('newPhotoPreviewGrid');
    if (!dropzone || !fileInput || !previewContainer) return;

    dropzone.addEventListener('click', () => fileInput.click());
    dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('dragover'); });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
        if (e.dataTransfer.files && e.dataTransfer.files.length) {
            fileInput.files = e.dataTransfer.files;
            renderPreviews(fileInput.files);
        }
    });
    fileInput.addEventListener('change', () => renderPreviews(fileInput.files));

    function renderPreviews(fileList) {
        previewContainer.innerHTML = '';
        Array.from(fileList).forEach((file, index) => {
            if (!file.type.startsWith('image/')) return;
            const reader = new FileReader();
            reader.onload = (e) => {
                const div = document.createElement('div');
                div.className = 'preview-item';
                const sizeMB = (file.size / (1024 * 1024)).toFixed(2);
                const warning = file.size > 5 * 1024 * 1024 ? ' (Too Large >5MB!)' : '';
                div.innerHTML = `<img src="${e.target.result}" alt="Preview ${index + 1}"><span class="preview-tag">${index === 0 ? 'Cover • ' : ''}${sizeMB} MB${warning}</span>`;
                previewContainer.appendChild(div);
            };
            reader.readAsDataURL(file);
        });
    }
});
