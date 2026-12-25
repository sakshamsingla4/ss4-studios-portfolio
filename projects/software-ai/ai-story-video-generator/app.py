import eel
import g4f
import asyncio
import os
import requests
import base64
import io
from PIL import Image
import zipfile
import json
import time
import threading
try:
    from dotenv import load_dotenv as _load_dotenv
    _load_dotenv()
    print("Loaded environment variables from .env if present.")
except Exception:
    pass
try:
    from google import genai
except Exception:
    genai = None

# Initialize Eel with the web folder
print(f"Current working directory: {os.getcwd()}")
print(f"Web folder exists: {os.path.exists('web')}")
print(f"Index.html exists: {os.path.exists('web/index.html')}")
print(f"Files in web folder: {os.listdir('web') if os.path.exists('web') else 'No web folder'}")

# Try absolute path
web_path = os.path.join(os.getcwd(), 'web')
print(f"Absolute web path: {web_path}")
print(f"Index.html absolute path exists: {os.path.exists(os.path.join(web_path, 'index.html'))}")

# Try initializing with absolute path
try:
    eel.init('web')
    print("Eel initialized successfully with 'web'")
except Exception as e:
    print(f"Error initializing with 'web': {e}")
    try:
        eel.init(web_path)
        print(f"Eel initialized successfully with absolute path: {web_path}")
    except Exception as e2:
        print(f"Error initializing with absolute path: {e2}")

# Create directories for storing generated content
os.makedirs('web/generated_images', exist_ok=True)
os.makedirs('web/generated_scripts', exist_ok=True)

class StoryVideoGenerator:
    def __init__(self):
        # Initialize Google GenAI client if available and API key is set
        self.google_client = None
        api_key = os.environ.get('GOOGLE_API_KEY')
        if api_key and genai is not None:
            try:
                self.google_client = genai.Client(api_key=api_key)
                print("Google GenAI client initialized for image generation.")
            except Exception as e:
                print(f"Failed to initialize Google GenAI client: {e}")
        else:
            if not api_key:
                print("GOOGLE_API_KEY not set. Falling back to placeholder images.")
            if genai is None:
                print("google-genai SDK not installed. Install 'google-genai' to enable real image generation.")
    
    async def generate_script(self, prompt):
        """Generate a story script using g4f"""
        try:
            script_prompt = f"""
            Create a detailed short story script based on this prompt: "{prompt}"
            
            Format the script as follows:
            - Title: [Story Title]
            - Scene 1: [Description of scene and dialogue]
            - Scene 2: [Description of scene and dialogue]
            - Scene 3: [Description of scene and dialogue]
            - Scene 4: [Description of scene and dialogue]
            - Scene 5: [Description of scene and dialogue]
            
            Make it engaging, emotional, and suitable for a 2-3 minute video.
            Include detailed visual descriptions for each scene.
            """
            
            response = await g4f.ChatCompletion.create_async(
                model=g4f.models.gpt_4,
                messages=[{"role": "user", "content": script_prompt}]
            )
            
            return response
        except Exception as e:
            print(f"Error generating script: {e}")
            return None
    
    async def generate_image_prompts(self, script):
        """Extract image prompts from the script"""
        try:
            prompt = f"""
            Based on this script, create 5 detailed image generation prompts for each scene.
            Make them cinematic, detailed, and visually appealing.
            
            Script: {script}
            
            Format as:
            Scene 1: [detailed image prompt]
            Scene 2: [detailed image prompt]
            Scene 3: [detailed image prompt]
            Scene 4: [detailed image prompt]
            Scene 5: [detailed image prompt]
            
            Each prompt should be highly detailed and include:
            - Character descriptions
            - Setting and environment
            - Lighting and mood
            - Camera angle suggestions
            """
            
            response = await g4f.ChatCompletion.create_async(
                model=g4f.models.gpt_4,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response
        except Exception as e:
            print(f"Error generating image prompts: {e}")
            return None
    
    async def generate_images(self, image_prompts):
        """Generate images using g4f image generation"""
        images = []
        prompts_list = image_prompts.split('\n')
        
        for i, prompt in enumerate(prompts_list):
            if prompt.strip() and 'Scene' in prompt:
                try:
                    # Clean the prompt
                    clean_prompt = prompt.split(':', 1)[1].strip() if ':' in prompt else prompt.strip()
                    
                    # Target output path
                    out_path = f"web/generated_images/scene_{i+1}.jpg"

                    # Prefer Google GenAI if available, otherwise fallback to placeholder
                    generated = False
                    if self.google_client is not None:
                        generated = self.generate_image_with_google(clean_prompt, out_path)

                    if not generated:
                        # Fallback to placeholder image to keep flow working
                        self.create_placeholder_image(clean_prompt, out_path, i+1)
                    
                    images.append({
                        'scene': i+1,
                        'prompt': clean_prompt,
                        'path': out_path
                    })
                    
                except Exception as e:
                    print(f"Error generating image for scene {i+1}: {e}")
                    continue
        
        return images

    def generate_image_with_google(self, prompt, path):
        """Generate a single image using Google's Imagen 3 API via google-genai SDK.
        Returns True if an image is generated and saved, otherwise False.
        """
        if self.google_client is None:
            return False
        try:
            # Model name may vary by region/availability; this is the public Imagen 3 generate endpoint.
            response = self.google_client.models.generate_image(
                model="imagen-3.0-generate-001",
                prompt=prompt,
            )

            # Attempt to extract image bytes from response in a robust way
            img_bytes = None
            if hasattr(response, 'generated_images') and response.generated_images:
                img_obj = response.generated_images[0]
                # Common possibilities depending on SDK version
                img_bytes = getattr(img_obj, 'image', None) or getattr(img_obj, 'bytes', None)
                if img_bytes is None and hasattr(img_obj, 'data') and isinstance(img_obj.data, str):
                    # Base64 encoded
                    img_bytes = base64.b64decode(img_obj.data)

            if img_bytes is None and hasattr(response, 'image'):
                img_bytes = response.image

            if not img_bytes:
                raise ValueError("No image bytes found in Google GenAI response")

            with open(path, 'wb') as f:
                f.write(img_bytes)
            return True
        except Exception as e:
            print(f"Google image generation failed: {e}")
            return False
    
    def create_placeholder_image(self, prompt, path, scene_number):
        """Create a visually appealing placeholder image for the scene"""
        from PIL import Image, ImageDraw, ImageFont, ImageFilter
        import random
        
        # Create a 1024x576 image (16:9 aspect ratio)
        # Use different background colors based on scene content
        if 'backyard' in prompt.lower() or 'outdoor' in prompt.lower():
            bg_color = (135, 206, 235)  # Sky blue
        elif 'hospital' in prompt.lower() or 'medical' in prompt.lower():
            bg_color = (240, 248, 255)  # Alice blue
        elif 'living room' in prompt.lower() or 'home' in prompt.lower():
            bg_color = (255, 248, 220)  # Cornsilk
        elif 'school' in prompt.lower() or 'classroom' in prompt.lower():
            bg_color = (245, 245, 220)  # Beige
        else:
            bg_color = (230, 230, 250)  # Lavender
        
        img = Image.new('RGB', (1024, 576), color=bg_color)
        draw = ImageDraw.Draw(img)
        
        # Add a gradient effect
        for i in range(576):
            alpha = i / 576
            color = tuple(int(c * (1 - alpha * 0.3)) for c in bg_color)
            draw.line([(0, i), (1024, i)], fill=color)
        
        # Try to use a better font
        try:
            title_font = ImageFont.truetype("arial.ttf", 32)
            text_font = ImageFont.truetype("arial.ttf", 18)
        except:
            title_font = ImageFont.load_default()
            text_font = ImageFont.load_default()
        
        # Add scene title
        scene_title = f"Scene {scene_number}"
        title_bbox = draw.textbbox((0, 0), scene_title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        draw.text(((1024 - title_width) // 2, 50), scene_title, fill='darkblue', font=title_font)
        
        # Add decorative elements based on content
        if 'boys' in prompt.lower():
            # Draw simple stick figures
            draw.ellipse([200, 200, 230, 230], fill='peachpuff', outline='black')  # Head 1
            draw.ellipse([300, 200, 330, 230], fill='peachpuff', outline='black')  # Head 2
            draw.line([215, 230, 215, 300], fill='black', width=3)  # Body 1
            draw.line([315, 230, 315, 300], fill='black', width=3)  # Body 2
        
        if 'medical' in prompt.lower() or 'doctor' in prompt.lower():
            # Draw a simple medical cross
            draw.rectangle([450, 180, 470, 220], fill='red')
            draw.rectangle([430, 195, 490, 205], fill='red')
        
        # Wrap and display the prompt text
        words = prompt.split()
        lines = []
        current_line = []
        max_chars = 60
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            if len(test_line) <= max_chars:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        # Draw text with better positioning
        y_start = 350
        for i, line in enumerate(lines[:6]):  # Limit to 6 lines
            text_bbox = draw.textbbox((0, 0), line, font=text_font)
            text_width = text_bbox[2] - text_bbox[0]
            x = (1024 - text_width) // 2
            y = y_start + (i * 25)
            
            # Add text shadow
            draw.text((x + 2, y + 2), line, fill='gray', font=text_font)
            draw.text((x, y), line, fill='black', font=text_font)
        
        # Add a border
        draw.rectangle([10, 10, 1014, 566], outline='darkblue', width=3)
        
        img.save(path)

generator = StoryVideoGenerator()

@eel.expose
def generate_story_video(prompt):
    """Generate story video content using g4f"""
    try:
        if not prompt:
            return {'error': 'No prompt provided'}
        
        # Generate script
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        script = loop.run_until_complete(generator.generate_script(prompt))
        
        if not script:
            return {'error': 'Failed to generate script'}
        
        # Save script
        script_filename = f"script_{int(time.time())}.txt"
        script_path = f"web/generated_scripts/{script_filename}"
        
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(script)
        
        # Generate image prompts
        image_prompts = loop.run_until_complete(generator.generate_image_prompts(script))
        
        if not image_prompts:
            return {'error': 'Failed to generate image prompts'}
        
        # Generate images
        images = loop.run_until_complete(generator.generate_images(image_prompts))
        
        loop.close()
        
        return {
            'success': True,
            'script': script,
            'script_file': script_path,
            'images': images,
            'instructions': {
                'voice': 'Use ElevenLabs to convert the script to voice',
                'video': 'Download the images and use KineMaster or another video editor to create your video'
            }
        }
        
    except Exception as e:
        return {'error': str(e)}

@eel.expose
def create_images_zip():
    """Create a zip file of all generated images"""
    try:
        timestamp = int(time.time())
        zip_path = f"web/images_{timestamp}.zip"
        
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for filename in os.listdir('web/generated_images'):
                if filename.endswith('.jpg') or filename.endswith('.png'):
                    zipf.write(f"web/generated_images/{filename}", filename)
        
        return {'success': True, 'zip_path': f"images_{timestamp}.zip"}
        
    except Exception as e:
        return {'error': str(e)}

@eel.expose
def get_generated_files():
    """Get list of generated files"""
    try:
        images = []
        scripts = []
        
        if os.path.exists('web/generated_images'):
            images = [f for f in os.listdir('web/generated_images') if f.endswith(('.jpg', '.png'))]
        
        if os.path.exists('web/generated_scripts'):
            scripts = [f for f in os.listdir('web/generated_scripts') if f.endswith('.txt')]
        
        return {'images': images, 'scripts': scripts}
        
    except Exception as e:
        return {'error': str(e)}

def start_app():
    """Start the Eel application"""
    try:
        # Change to the correct directory
        script_dir = os.path.dirname(os.path.abspath(__file__))
        os.chdir(script_dir)
        print(f"Changed to directory: {os.getcwd()}")
        
        eel.start('index.html', size=(1200, 800), port=8081, mode='chrome')
    except Exception as e:
        print(f"Error starting app on port 8081: {e}")
        # Try alternative ports if 8081 is also busy
        for port in [8082, 8083, 8084, 8085]:
            try:
                print(f"Trying port {port}...")
                eel.start('index.html', size=(1200, 800), port=port, mode='chrome')
                break
            except Exception as port_error:
                print(f"Port {port} also busy: {port_error}")
                continue

if __name__ == '__main__':
    start_app()
