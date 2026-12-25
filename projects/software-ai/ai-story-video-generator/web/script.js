// Global variables
let currentScript = '';
let currentImages = [];

// DOM elements
const generateBtn = document.getElementById('generateBtn');
const storyPrompt = document.getElementById('storyPrompt');
const loadingSection = document.getElementById('loadingSection');
const resultsSection = document.getElementById('resultsSection');
const errorSection = document.getElementById('errorSection');
const loadingText = document.getElementById('loadingText');
const scriptContent = document.getElementById('scriptContent');
const imagesGrid = document.getElementById('imagesGrid');
const downloadScriptBtn = document.getElementById('downloadScriptBtn');
const copyScriptBtn = document.getElementById('copyScriptBtn');
const downloadImagesBtn = document.getElementById('downloadImagesBtn');
const errorMessage = document.getElementById('errorMessage');

// Event listeners
generateBtn.addEventListener('click', generateStoryVideo);
downloadScriptBtn.addEventListener('click', downloadScript);
copyScriptBtn.addEventListener('click', copyScript);
downloadImagesBtn.addEventListener('click', downloadImages);

// Enter key support for textarea
storyPrompt.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && e.ctrlKey) {
        generateStoryVideo();
    }
});

async function generateStoryVideo() {
    const prompt = storyPrompt.value.trim();
    
    if (!prompt) {
        showError('Please enter a story prompt');
        return;
    }
    
    // Show loading
    showLoading();
    
    try {
        // Update loading text
        updateLoadingText('Creating script with AI...');
        
        // Call Python function through Eel
        const result = await eel.generate_story_video(prompt)();
        
        if (result.error) {
            showError(result.error);
            return;
        }
        
        // Store results
        currentScript = result.script;
        currentImages = result.images;
        
        // Display results
        displayResults(result);
        
    } catch (error) {
        console.error('Error:', error);
        showError('An unexpected error occurred. Please try again.');
    }
}

function showLoading() {
    hideAllSections();
    loadingSection.style.display = 'block';
    generateBtn.disabled = true;
}

function showResults() {
    hideAllSections();
    resultsSection.style.display = 'block';
    generateBtn.disabled = false;
}

function showError(message) {
    hideAllSections();
    errorSection.style.display = 'block';
    errorMessage.textContent = message;
    generateBtn.disabled = false;
}

function hideAllSections() {
    loadingSection.style.display = 'none';
    resultsSection.style.display = 'none';
    errorSection.style.display = 'none';
}

function updateLoadingText(text) {
    loadingText.textContent = text;
}

function displayResults(result) {
    // Display script
    scriptContent.textContent = result.script;
    
    // Display images
    imagesGrid.innerHTML = '';
    
    if (result.images && result.images.length > 0) {
        result.images.forEach((image, index) => {
            const imageItem = document.createElement('div');
            imageItem.className = 'image-item';
            
            imageItem.innerHTML = `
                <img src="${image.path}" alt="Scene ${image.scene}" onerror="this.src='data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTUwIiBoZWlnaHQ9IjEyMCIgdmlld0JveD0iMCAwIDE1MCAxMjAiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxyZWN0IHdpZHRoPSIxNTAiIGhlaWdodD0iMTIwIiBmaWxsPSIjRjdGQUZDIi8+CjxwYXRoIGQ9Ik03NSA0MEw5MCA2MEg2MEw3NSA0MFoiIGZpbGw9IiNFMkU4RjAiLz4KPHN2ZyB3aWR0aD0iMTUwIiBoZWlnaHQ9IjEyMCIgdmlld0JveD0iMCAwIDE1MCAxMjAiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxyZWN0IHdpZHRoPSIxNTAiIGhlaWdodD0iMTIwIiBmaWxsPSIjRjdGQUZDIi8+CjxjaXJjbGUgY3g9Ijc1IiBjeT0iNjAiIHI9IjIwIiBmaWxsPSIjRTJFOEYwIi8+Cjx0ZXh0IHg9Ijc1IiB5PSI5MCIgZm9udC1mYW1pbHk9IkFyaWFsIiBmb250LXNpemU9IjEyIiBmaWxsPSIjNzE4MDk2IiB0ZXh0LWFuY2hvcj0ibWlkZGxlIj5JbWFnZTwvdGV4dD4KPC9zdmc+'" />
                <div class="image-prompt">
                    <strong>Scene ${image.scene}:</strong> ${image.prompt}
                </div>
            `;
            
            imagesGrid.appendChild(imageItem);
        });
    } else {
        imagesGrid.innerHTML = '<p>No images generated. Please try again.</p>';
    }
    
    showResults();
}

function downloadScript() {
    if (!currentScript) {
        showError('No script to download');
        return;
    }
    
    const blob = new Blob([currentScript], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `story_script_${Date.now()}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

function copyScript() {
    if (!currentScript) {
        showError('No script to copy');
        return;
    }
    
    navigator.clipboard.writeText(currentScript).then(() => {
        // Show success feedback
        const originalText = copyScriptBtn.innerHTML;
        copyScriptBtn.innerHTML = '<i class="fas fa-check"></i> Copied!';
        copyScriptBtn.style.background = 'linear-gradient(135deg, #48bb78 0%, #38a169 100%)';
        
        setTimeout(() => {
            copyScriptBtn.innerHTML = originalText;
            copyScriptBtn.style.background = 'linear-gradient(135deg, #718096 0%, #4a5568 100%)';
        }, 2000);
    }).catch(() => {
        showError('Failed to copy script to clipboard');
    });
}

async function downloadImages() {
    try {
        updateLoadingText('Creating images zip file...');
        showLoading();
        
        const result = await eel.create_images_zip()();
        
        if (result.error) {
            showError(result.error);
            return;
        }
        
        // Create download link for the zip file
        const a = document.createElement('a');
        a.href = result.zip_path;
        a.download = result.zip_path;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        
        showResults();
        
    } catch (error) {
        console.error('Error downloading images:', error);
        showError('Failed to download images');
    }
}

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    console.log('AI Story Video Generator initialized');
    
    // Add some example prompts
    const examples = [
        "Make a video of two boys that want to become doctors",
        "Create a story about a girl who discovers she has magical powers",
        "Tell the story of a robot learning about friendship",
        "Make a video about a young chef opening their first restaurant",
        "Create a story about time travelers saving the world"
    ];
    
    // Add placeholder with random example
    const randomExample = examples[Math.floor(Math.random() * examples.length)];
    storyPrompt.placeholder = `e.g., ${randomExample}`;
});

// Add some utility functions
function formatScript(script) {
    // Add some basic formatting to the script
    return script
        .replace(/Title:/g, '\n📝 Title:')
        .replace(/Scene \d+:/g, (match) => `\n\n🎬 ${match}`)
        .replace(/\n\n\n/g, '\n\n')
        .trim();
}

// Error handling for Eel connection
window.addEventListener('error', (event) => {
    if (event.message.includes('eel')) {
        showError('Connection to backend lost. Please restart the application.');
    }
});

// Keyboard shortcuts
document.addEventListener('keydown', (e) => {
    // Ctrl+Enter to generate
    if (e.ctrlKey && e.key === 'Enter') {
        generateStoryVideo();
    }
    
    // Escape to hide error/results
    if (e.key === 'Escape') {
        hideAllSections();
        generateBtn.disabled = false;
    }
});
