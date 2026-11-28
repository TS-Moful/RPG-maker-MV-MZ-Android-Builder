"""
Icon generator module for Android applications.
Generates launcher and round icons for standard Android densities.
"""
import os
from PIL import Image, ImageDraw


MIPMAP_SIZES = {
    'mipmap-mdpi': 48,
    'mipmap-hdpi': 72,
    'mipmap-xhdpi': 96,
    'mipmap-xxhdpi': 144,
    'mipmap-xxxhdpi': 192,
}


def make_round_icon(image: Image.Image) -> Image.Image:
    """Creates a circular masked version of the given square image."""
    size = image.size
    mask = Image.new('L', size, 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size[0], size[1]), fill=255)
    
    output = Image.new('RGBA', size, (0, 0, 0, 0))
    output.paste(image, (0, 0))
    output.putalpha(mask)
    return output


def generate_android_icons(source_icon_path: str, res_dir: str):
    """
    Generates standard Android launcher icons and round icons
    from a source image file into the res directory.
    """
    if not os.path.exists(source_icon_path):
        raise FileNotFoundError(f"Source icon not found: {source_icon_path}")
    
    with Image.open(source_icon_path) as src_img:
        # Convert to RGBA
        base_img = src_img.convert('RGBA')
        
        # Make square if needed by padding or cropping
        width, height = base_img.size
        if width != height:
            max_side = max(width, height)
            square_img = Image.new('RGBA', (max_side, max_side), (0, 0, 0, 0))
            offset = ((max_side - width) // 2, (max_side - height) // 2)
            square_img.paste(base_img, offset)
            base_img = square_img
        
        # 1. Save high-res drawable fallback
        drawable_dir = os.path.join(res_dir, 'drawable')
        os.makedirs(drawable_dir, exist_ok=True)
        highres = base_img.resize((512, 512), Image.Resampling.LANCZOS)
        highres.save(os.path.join(drawable_dir, 'app_icon.png'), 'PNG')
        
        # 2. Save mipmaps (standard and round)
        for folder_name, dimension in MIPMAP_SIZES.items():
            folder_path = os.path.join(res_dir, folder_name)
            os.makedirs(folder_path, exist_ok=True)
            
            resized = base_img.resize((dimension, dimension), Image.Resampling.LANCZOS)
            resized.save(os.path.join(folder_path, 'ic_launcher.png'), 'PNG')
            
            # Round variant
            round_variant = make_round_icon(resized)
            round_variant.save(os.path.join(folder_path, 'ic_launcher_round.png'), 'PNG')
