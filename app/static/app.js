// LinkedIn Post Generator - Frontend Logic

document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const urlInput = document.getElementById('url-input');
    const toneSelect = document.getElementById('tone-select');
    const customTone = document.getElementById('custom-tone');
    const generateBtn = document.getElementById('generate-btn');
    const copyBtn = document.getElementById('copy-btn');
    const output = document.getElementById('output');
    const charCount = document.getElementById('char-count');
    const fileList = document.getElementById('file-list');
    const folderPath = document.getElementById('folder-path');
    const refreshFilesBtn = document.getElementById('refresh-files');
    const refineSection = document.getElementById('refine-section');
    const feedbackInput = document.getElementById('feedback-input');
    const refineBtn = document.getElementById('refine-btn');

    // State
    let selectedFiles = new Set();
    let generatedPost = '';
    let originalContent = '';  // Store original content for refinement context

    // Initialize
    loadFiles();
    loadTones();

    // Event Listeners
    toneSelect.addEventListener('change', () => {
        if (toneSelect.value === 'custom') {
            customTone.classList.remove('hidden');
        } else {
            customTone.classList.add('hidden');
        }
    });

    generateBtn.addEventListener('click', generatePost);
    copyBtn.addEventListener('click', copyToClipboard);
    refreshFilesBtn.addEventListener('click', loadFiles);
    refineBtn.addEventListener('click', refinePost);

    // Functions
    async function loadTones() {
        try {
            const response = await fetch('/api/tones');
            const data = await response.json();

            // Update select options with descriptions as titles
            data.tones.forEach(tone => {
                const option = toneSelect.querySelector(`option[value="${tone.id}"]`);
                if (option) {
                    option.title = tone.description;
                }
            });
        } catch (error) {
            console.error('Error loading tones:', error);
        }
    }

    async function loadFiles() {
        fileList.innerHTML = '<p class="loading">Loading files...</p>';

        try {
            const response = await fetch('/api/files');
            const data = await response.json();

            folderPath.textContent = data.folder;

            if (data.files.length === 0) {
                fileList.innerHTML = '<p class="no-files">No supported files found in the content folder.</p>';
                return;
            }

            fileList.innerHTML = '';
            data.files.forEach(file => {
                const item = createFileItem(file);
                fileList.appendChild(item);
            });
        } catch (error) {
            fileList.innerHTML = '<p class="error">Error loading files</p>';
            console.error('Error loading files:', error);
        }
    }

    function createFileItem(file) {
        const item = document.createElement('label');
        item.className = 'file-item';

        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.value = file.path;
        checkbox.addEventListener('change', () => {
            if (checkbox.checked) {
                selectedFiles.add(file.path);
                item.classList.add('selected');
            } else {
                selectedFiles.delete(file.path);
                item.classList.remove('selected');
            }
        });

        const icon = document.createElement('span');
        icon.className = 'file-icon';
        icon.textContent = getFileIcon(file.type);

        const name = document.createElement('span');
        name.className = 'file-name';
        name.textContent = file.name;

        const type = document.createElement('span');
        type.className = 'file-type';
        type.textContent = file.type;

        item.appendChild(checkbox);
        item.appendChild(icon);
        item.appendChild(name);
        item.appendChild(type);

        return item;
    }

    function getFileIcon(type) {
        const icons = {
            'pdf': '📄',
            'docx': '📝',
            'doc': '📝',
            'png': '🖼️',
            'jpg': '🖼️',
            'jpeg': '🖼️',
            'gif': '🖼️',
            'webp': '🖼️',
            'zip': '📦',
            'txt': '📃',
            'md': '📃'
        };
        return icons[type] || '📁';
    }

    async function generatePost() {
        // Validate input
        const urls = urlInput.value.trim().split('\n').filter(u => u.trim());
        const files = Array.from(selectedFiles);

        if (urls.length === 0 && files.length === 0) {
            showError('Please enter at least one URL or select a file.');
            return;
        }

        // Show loading state
        setLoading(true, 'generate');
        output.innerHTML = '<p class="loading">Generating your LinkedIn post...</p>';
        refineSection.classList.add('hidden');

        try {
            const requestBody = {
                urls: urls.length > 0 ? urls : null,
                files: files.length > 0 ? files : null,
                tone: toneSelect.value === 'custom' ? 'professional' : toneSelect.value,
                custom_tone: toneSelect.value === 'custom' ? customTone.value : null
            };

            const response = await fetch('/api/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(requestBody)
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to generate post');
            }

            const data = await response.json();

            generatedPost = data.post;
            // Store URLs/files info as original content reference
            originalContent = urls.join('\n') + '\n' + files.join('\n');

            output.textContent = generatedPost;
            updateCharCount(data.char_count);
            copyBtn.disabled = false;

            // Show refine section
            refineSection.classList.remove('hidden');
            feedbackInput.value = '';

        } catch (error) {
            output.innerHTML = `<p class="error">${error.message}</p>`;
            console.error('Error generating post:', error);
        } finally {
            setLoading(false, 'generate');
        }
    }

    async function refinePost() {
        const feedback = feedbackInput.value.trim();

        if (!feedback) {
            showToast('Please enter feedback first');
            return;
        }

        if (!generatedPost) {
            showToast('No post to refine');
            return;
        }

        // Show loading state
        setLoading(true, 'refine');

        try {
            const requestBody = {
                current_post: generatedPost,
                feedback: feedback,
                original_content: originalContent || null
            };

            const response = await fetch('/api/refine', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(requestBody)
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to refine post');
            }

            const data = await response.json();

            generatedPost = data.post;
            output.textContent = generatedPost;
            updateCharCount(data.char_count);
            feedbackInput.value = '';

            showToast('Post refined!');

        } catch (error) {
            showToast(error.message);
            console.error('Error refining post:', error);
        } finally {
            setLoading(false, 'refine');
        }
    }

    function updateCharCount(count) {
        charCount.textContent = `${count} / 3000`;
        charCount.classList.remove('warning', 'over');

        if (count > 3000) {
            charCount.classList.add('over');
        } else if (count > 2700) {
            charCount.classList.add('warning');
        }
    }

    async function copyToClipboard() {
        if (!generatedPost) return;

        try {
            await navigator.clipboard.writeText(generatedPost);
            showToast('Copied to clipboard!');
        } catch (error) {
            // Fallback for older browsers
            const textArea = document.createElement('textarea');
            textArea.value = generatedPost;
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            showToast('Copied to clipboard!');
        }
    }

    function setLoading(loading, type = 'generate') {
        const btn = type === 'generate' ? generateBtn : refineBtn;
        const btnText = btn.querySelector('.btn-text');
        const spinner = btn.querySelector('.spinner');

        btn.disabled = loading;

        if (loading) {
            btnText.textContent = type === 'generate' ? 'Generating...' : 'Refining...';
            spinner.classList.remove('hidden');
        } else {
            btnText.textContent = type === 'generate' ? 'Generate Post' : 'Refine Post';
            spinner.classList.add('hidden');
        }
    }

    function showError(message) {
        output.innerHTML = `<p class="error">${message}</p>`;
    }

    function showToast(message) {
        const toast = document.createElement('div');
        toast.className = 'success-toast';
        toast.textContent = message;
        document.body.appendChild(toast);

        setTimeout(() => {
            toast.remove();
        }, 2000);
    }
});
