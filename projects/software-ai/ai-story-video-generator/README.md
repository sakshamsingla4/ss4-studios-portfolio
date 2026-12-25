# 🎬 AI Story Video Generator

Created by **SS4 Studios** and **Saksham**, Creator & Founder.

A powerful desktop application that creates short story videos using AI. Simply provide a prompt like "make a video of two boys that want to become doctors" and the app will generate a complete script and images for your video story.

This portfolio copy does not include generated images or scripts. Optional Google
image generation reads `GOOGLE_API_KEY` from the process environment; set it
locally if needed and never commit a real key. A placeholder is provided in
`.env.example`.

## ✨ Features

- **AI Script Generation**: Uses g4f (GPT4Free) to create engaging story scripts
- **AI Image Generation**: Generates scene images based on the script
- **Modern Desktop UI**: Built with Eel for a native desktop experience
- **Provider options**: Script generation can use free providers; optional
  Google image generation requires `GOOGLE_API_KEY`
- **Easy Workflow**: Complete integration with ElevenLabs and video editors
- **Download Support**: Download scripts and images for video creation

## 🚀 Quick Start

### Prerequisites

- Python 3.7 or higher
- Internet connection (for AI services)

### Installation

1. **Clone or download this project**
   ```bash
   cd AI-Story-Video-Generator
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

The application will open in a desktop window automatically!

## 📖 How to Use

### Step 1: Generate Content
1. Enter your story prompt (e.g., "Make a video of two boys that want to become doctors")
2. Click "Generate Story Video"
3. Wait for the AI to create your script and images

### Step 2: Convert Script to Voice
1. Copy the generated script
2. Go to [ElevenLabs.io](https://elevenlabs.io)
3. Paste your script
4. Choose a voice that fits your story
5. Generate and download the audio file

### Step 3: Download Images
1. Click "Download All Images" to get a zip file
2. Extract the images to your device

### Step 4: Create Your Video
1. Open **KineMaster** or another video editor
2. Import your downloaded images
3. Add the generated audio from ElevenLabs
4. Sync the images with the narration
5. Add transitions, effects, and music
6. Export your final video

## 🛠️ Technical Details

### Built With
- **Python**: Backend logic and AI integration
- **Eel**: Desktop application framework
- **g4f**: Free GPT-4 API access
- **HTML/CSS/JS**: Modern web-based UI
- **Pillow**: Image processing

### Project Structure
```
AI-Story-Video-Generator/
├── app.py                 # Main Python application
├── requirements.txt       # Python dependencies
├── README.md             # This file
└── web/                  # Frontend files
    ├── index.html        # Main UI
    ├── style.css         # Styling
    ├── script.js         # Frontend logic
    ├── generated_images/ # AI-generated images
    └── generated_scripts/# AI-generated scripts
```

## 🎯 Example Prompts

Try these example prompts to get started:

- "Make a video of two boys that want to become doctors"
- "Create a story about a girl who discovers she has magical powers"
- "Tell the story of a robot learning about friendship"
- "Make a video about a young chef opening their first restaurant"
- "Create a story about time travelers saving the world"

## 🔧 Customization

### Adding New AI Providers
You can modify the `providers` list in `app.py` to use different g4f providers:

```python
self.providers = [
    g4f.Provider.Bing,
    g4f.Provider.ChatgptAi,
    g4f.Provider.FreeGpt,
    # Add more providers here
]
```

### Styling Changes
Modify `web/style.css` to customize the appearance of the application.

### Script Templates
Edit the script generation prompt in `generate_script()` method to change the story format.

## 🎥 Video Creation Tips

### For Better Results:
1. **Script**: Keep scenes concise and visual
2. **Voice**: Choose voices that match your story's mood
3. **Images**: Use the generated images as keyframes
4. **Editing**: Add smooth transitions between scenes
5. **Music**: Add background music to enhance the story

### Recommended Video Editors:
- **KineMaster** (Mobile - Free with watermark)
- **DaVinci Resolve** (Desktop - Free)
- **OpenShot** (Desktop - Free)
- **Filmora** (Desktop - Paid)

## 🆓 Free Services Used

This project uses completely free services:

- **g4f**: Free access to GPT-4 models
- **ElevenLabs**: Free tier for voice generation
- **Eel**: Free desktop app framework
- **Video Editors**: Many free options available

## 🐛 Troubleshooting

### Common Issues:

1. **"Connection Error"**
   - Check your internet connection
   - Try running the app again

2. **"Failed to generate script"**
   - The AI service might be temporarily unavailable
   - Try a different prompt or wait a few minutes

3. **Images not loading**
   - Images are generated as placeholders initially
   - Check the `web/generated_images/` folder

4. **App won't start**
   - Make sure all dependencies are installed: `pip install -r requirements.txt`
   - Check that you're using Python 3.7+

### Getting Help:
- Check the console output for error messages
- Ensure all files are in the correct directories
- Restart the application if issues persist

## 📝 License

This project is open source and available under the MIT License.

## 🤝 Contributing

Feel free to contribute to this project by:
- Adding new AI providers
- Improving the UI/UX
- Adding new features
- Fixing bugs
- Improving documentation

## 🌟 Acknowledgments

- **g4f**: For providing free access to AI models
- **ElevenLabs**: For voice generation services
- **Eel**: For the desktop application framework

---

**Happy Story Creating! 🎬✨**

Create amazing videos with the power of AI and share your stories with the world!
