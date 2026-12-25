"""
SS4 Studios OmniTool Sovereign Suite - Brand Asset Generator
Architect: Saksham Singla
Brand: SS4 Studios

Procedurally generates Microsoft Store compliant graphics (Policy 10.1.1.1 compliant)
with custom high-resolution branding, cyber-gold and neon cyan gradients,
geometric sovereign insignia, and crisp vector-quality rasterization.
"""

import os
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def create_gradient_canvas(width, height, c1=(10, 14, 26), c2=(20, 26, 44), c3=(12, 18, 32)):
    """Create a rich radial/linear dark tech background."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)
    
    # Diagonal dark gradient
    for y in range(height):
        r_ratio = y / max(1, height)
        r = int(c1[0] + (c2[0] - c1[0]) * r_ratio)
        g = int(c1[1] + (c2[1] - c1[1]) * r_ratio)
        b = int(c1[2] + (c2[2] - c1[2]) * r_ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))
        
    return img

def draw_sovereign_symbol(draw, center_x, center_y, radius, primary_gold=(255, 204, 51), accent_cyan=(0, 229, 255)):
    """Draw the SS4 Studios Sovereign Insignia (Shield + Crown / Monogram + Orbit)."""
    # Outer shield polygon
    num_points = 6
    shield_pts = []
    for i in range(num_points):
        angle = math.radians(60 * i - 30)
        # Pull top slightly wider and bottom slightly pointed
        r = radius
        if i == 0 or i == 5:
            r = radius * 0.95
        elif i == 2 or i == 3:
            r = radius * 1.05
        px = center_x + r * math.cos(angle)
        py = center_y + r * math.sin(angle)
        shield_pts.append((px, py))
    
    # Shield glow / border
    draw.polygon(shield_pts, outline=accent_cyan + (240,), fill=(16, 24, 40, 230), width=max(2, int(radius * 0.08)))
    
    # Inner gold border
    inner_pts = []
    inner_rad = radius * 0.82
    for i in range(num_points):
        angle = math.radians(60 * i - 30)
        px = center_x + inner_rad * math.cos(angle)
        py = center_y + inner_rad * math.sin(angle)
        inner_pts.append((px, py))
    draw.polygon(inner_pts, outline=primary_gold + (220,), width=max(1, int(radius * 0.04)))

    # Sovereign Crown / Triple Peak above center
    crown_top = center_y - radius * 0.42
    crown_base = center_y - radius * 0.12
    crown_w = radius * 0.55
    crown_pts = [
        (center_x - crown_w, crown_base),
        (center_x - crown_w * 0.9, crown_top + radius * 0.1),
        (center_x - crown_w * 0.35, crown_base + radius * 0.05),
        (center_x, crown_top),
        (center_x + crown_w * 0.35, crown_base + radius * 0.05),
        (center_x + crown_w * 0.9, crown_top + radius * 0.1),
        (center_x + crown_w, crown_base),
        (center_x, crown_base + radius * 0.08)
    ]
    draw.polygon(crown_pts, fill=primary_gold + (255,), outline=(255, 235, 150, 255), width=max(1, int(radius * 0.03)))

    # Stylized 'SS4' core mark
    sw = max(2, int(radius * 0.09))
    
    # Letter S 1
    s1_x = center_x - radius * 0.32
    s1_y = center_y + radius * 0.15
    s_rad = radius * 0.22
    draw.arc([s1_x - s_rad, s1_y - s_rad, s1_x + s_rad, s1_y], start=180, end=360, fill=primary_gold + (255,), width=sw)
    draw.arc([s1_x - s_rad, s1_y, s1_x + s_rad, s1_y + s_rad], start=0, end=180, fill=primary_gold + (255,), width=sw)
    draw.line([(s1_x - s_rad, s1_y), (s1_x + s_rad, s1_y)], fill=primary_gold + (255,), width=sw)

    # Letter S 2
    s2_x = center_x
    s2_y = center_y + radius * 0.15
    draw.arc([s2_x - s_rad, s2_y - s_rad, s2_x + s_rad, s2_y], start=180, end=360, fill=accent_cyan + (255,), width=sw)
    draw.arc([s2_x - s_rad, s2_y, s2_x + s_rad, s2_y + s_rad], start=0, end=180, fill=accent_cyan + (255,), width=sw)
    draw.line([(s2_x - s_rad, s2_y), (s2_x + s_rad, s2_y)], fill=accent_cyan + (255,), width=sw)

    # Number 4
    num4_x = center_x + radius * 0.36
    num4_y = center_y + radius * 0.15
    draw.line([(num4_x - s_rad * 0.7, num4_y - s_rad * 0.7), (num4_x - s_rad * 0.7, num4_y + s_rad * 0.3)], fill=primary_gold + (255,), width=sw)
    draw.line([(num4_x - s_rad * 0.7, num4_y + s_rad * 0.3), (num4_x + s_rad * 0.7, num4_y + s_rad * 0.3)], fill=primary_gold + (255,), width=sw)
    draw.line([(num4_x + s_rad * 0.3, num4_y - s_rad * 0.9), (num4_x + s_rad * 0.3, num4_y + s_rad * 0.9)], fill=primary_gold + (255,), width=sw)

    # Orbit rings / tech nodes
    node_rad = max(2, int(radius * 0.05))
    draw.ellipse([center_x - radius - node_rad, center_y - node_rad, center_x - radius + node_rad, center_y + node_rad], fill=accent_cyan + (255,))
    draw.ellipse([center_x + radius - node_rad, center_y - node_rad, center_x + radius + node_rad, center_y + node_rad], fill=accent_cyan + (255,))

def generate_square_tile(size, output_path, include_subtext=False):
    """Generate high-res square tile for Windows / Store."""
    img = create_gradient_canvas(size, size)
    draw = ImageDraw.Draw(img)
    
    # Subdued subtle background grid
    grid_spacing = max(10, size // 10)
    for x in range(0, size, grid_spacing):
        draw.line([(x, 0), (x, size)], fill=(255, 255, 255, 12), width=1)
    for y in range(0, size, grid_spacing):
        draw.line([(0, y), (size, y)], fill=(255, 255, 255, 12), width=1)

    # Center emblem
    center_y = int(size * 0.46) if include_subtext else int(size * 0.5)
    radius = int(size * 0.36) if not include_subtext else int(size * 0.30)
    draw_sovereign_symbol(draw, size // 2, center_y, radius)

    if include_subtext and size >= 150:
        # Text at bottom
        text = "SS4 STUDIOS"
        # Simple raster text
        draw.text((size // 2 - 42, size - 26), text, fill=(230, 240, 255, 230))
        draw.text((size // 2 - 45, size - 14), "OMNITOOL SUITE", fill=(0, 229, 255, 210))

    img.save(output_path, "PNG")
    print(f"Generated: {output_path} ({size}x{size})")

def generate_wide_tile(w, h, output_path):
    """Generate 310x150 Wide Tile."""
    img = create_gradient_canvas(w, h)
    draw = ImageDraw.Draw(img)

    # Grid
    for x in range(0, w, 20):
        draw.line([(x, 0), (x, h)], fill=(255, 255, 255, 12), width=1)
    for y in range(0, h, 20):
        draw.line([(0, y), (w, y)], fill=(255, 255, 255, 12), width=1)

    # Draw emblem on left side
    emblem_x = int(w * 0.25)
    emblem_y = int(h * 0.5)
    radius = int(h * 0.36)
    draw_sovereign_symbol(draw, emblem_x, emblem_y, radius)

    # Brand typography on right side
    # Accent cyan divider
    draw.line([(w * 0.46, 25), (w * 0.46, h - 25)], fill=(0, 229, 255, 180), width=2)

    # Header text
    draw.text((int(w * 0.50), 32), "SS4 STUDIOS", fill=(255, 215, 64, 255))
    draw.text((int(w * 0.50), 54), "OMNITOOL", fill=(255, 255, 255, 255))
    draw.text((int(w * 0.50), 74), "SOVEREIGN SUITE", fill=(0, 229, 255, 255))
    draw.text((int(w * 0.50), 102), "100% Offline Master Suite", fill=(160, 180, 205, 200))

    img.save(output_path, "PNG")
    print(f"Generated: {output_path} ({w}x{h})")

def generate_splash_screen(w, h, output_path):
    """Generate Splash Screen."""
    img = create_gradient_canvas(w, h, c1=(8, 12, 22), c2=(16, 22, 38))
    draw = ImageDraw.Draw(img)

    # Ambient radial glow
    glow_rad = int(h * 0.4)
    glow_box = [w // 2 - glow_rad, h // 2 - glow_rad - 30, w // 2 + glow_rad, h // 2 + glow_rad - 30]
    draw.ellipse(glow_box, fill=(0, 160, 220, 25))

    # Center Emblem
    draw_sovereign_symbol(draw, w // 2, h // 2 - 35, int(h * 0.25))

    # Title & Subtitle
    draw.text((w // 2 - 120, h // 2 + 65), "SS4 STUDIOS OMNITOOL", fill=(255, 215, 64, 255))
    draw.text((w // 2 - 105, h // 2 + 88), "SOVEREIGN SUITE", fill=(0, 229, 255, 255))
    draw.text((w // 2 - 145, h // 2 + 115), "High-Performance Offline Master Workstation", fill=(170, 190, 215, 220))

    img.save(output_path, "PNG")
    print(f"Generated: {output_path} ({w}x{h})")

def generate_ico_file(base_img_path, ico_output_path):
    """Generate high quality multi-resolution .ico file."""
    base_img = Image.open(base_img_path)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    base_img.save(ico_output_path, format="ICO", sizes=sizes)
    print(f"Generated Multi-Size ICO: {ico_output_path}")

def build_all_store_assets(target_dir="store_assets"):
    """Build all mandatory assets for Microsoft Store Policy 10.1.1.1 compliance."""
    os.makedirs(target_dir, exist_ok=True)
    
    # 1. Square Tile (150x150)
    generate_square_tile(150, os.path.join(target_dir, "Square150x150Logo.png"), include_subtext=True)
    generate_square_tile(300, os.path.join(target_dir, "Square150x150Logo.scale-200.png"), include_subtext=True)

    # 2. Wide Tile (310x150)
    generate_wide_tile(310, 150, os.path.join(target_dir, "Wide310x150Logo.png"))
    generate_wide_tile(620, 300, os.path.join(target_dir, "Wide310x150Logo.scale-200.png"))

    # 3. Square Target Logo (44x44)
    generate_square_tile(44, os.path.join(target_dir, "Square44x44Logo.png"))
    generate_square_tile(88, os.path.join(target_dir, "Square44x44Logo.scale-200.png"))
    generate_square_tile(44, os.path.join(target_dir, "Square44x44Logo.targetsize-44.png"))
    generate_square_tile(256, os.path.join(target_dir, "Square44x44Logo.targetsize-256.png"))
    generate_square_tile(256, os.path.join(target_dir, "Square44x44Logo.altform-unplated_targetsize-256.png"))

    # 4. Store Logo (50x50)
    generate_square_tile(50, os.path.join(target_dir, "StoreLogo.png"))
    generate_square_tile(100, os.path.join(target_dir, "StoreLogo.scale-200.png"))

    # 5. App Badge (24x24)
    generate_square_tile(24, os.path.join(target_dir, "BadgeLogo.png"))
    generate_square_tile(48, os.path.join(target_dir, "BadgeLogo.scale-200.png"))

    # 6. Splash Screen (620x300 and 1240x600)
    generate_splash_screen(620, 300, os.path.join(target_dir, "SplashScreen.png"))
    generate_splash_screen(1240, 600, os.path.join(target_dir, "SplashScreen.scale-200.png"))

    # 7. Master App Icon & .ICO
    generate_square_tile(512, os.path.join(target_dir, "icon.png"), include_subtext=True)
    generate_ico_file(os.path.join(target_dir, "icon.png"), os.path.join(target_dir, "icon.ico"))

    print("\n[SUCCESS] All Microsoft Store & Application Brand Assets generated successfully.")

if __name__ == "__main__":
    build_all_store_assets()
