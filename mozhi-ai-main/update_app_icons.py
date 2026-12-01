import os
from PIL import Image, ImageDraw

src_path = r"C:/Users/harin/.gemini/antigravity/brain/fde650bf-ca9b-429e-9e66-59368f7dfe81/.user_uploaded/media_1796011262201_8fed9277.jpg"
android_res = r"C:\Users\harin\OneDrive\Desktop\vinoth website\tamil app\Anbu-Tamil--main\mozhi-ai-main\frontend\android\app\src\main\res"
frontend_public = r"C:\Users\harin\OneDrive\Desktop\vinoth website\tamil app\Anbu-Tamil--main\mozhi-ai-main\frontend\public"

orig = Image.open(src_path).convert("RGBA")

# 1. Create a 1024x1024 square master icon with black background
square_1024 = Image.new("RGBA", (1024, 1024), (0, 0, 0, 255))
# Scale orig to fit nicely within square
aspect = orig.width / orig.height
new_w = 1024
new_h = int(new_w / aspect)
scaled = orig.resize((new_w, new_h), Image.Resampling.LANCZOS)
y_offset = (1024 - new_h) // 2
square_1024.paste(scaled, (0, y_offset))

# Create circular version
round_1024 = square_1024.copy()
mask = Image.new("L", (1024, 1024), 0)
draw = ImageDraw.Draw(mask)
draw.ellipse((0, 0, 1024, 1024), fill=255)
round_1024.putalpha(mask)

# Create adaptive foreground (padded so content is within the 72dp safe zone of 108dp)
fg_1024 = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
fg_w = int(1024 * 0.72)
fg_h = int(fg_w / aspect)
scaled_fg = orig.resize((fg_w, fg_h), Image.Resampling.LANCZOS)
fg_1024.paste(scaled_fg, ((1024 - fg_w) // 2, (1024 - fg_h) // 2))

# Mipmap sizes
mipmap_sizes = {
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192,
}

for folder, size in mipmap_sizes.items():
    dir_path = os.path.join(android_res, folder)
    if os.path.exists(dir_path):
        # ic_launcher.png
        icon = square_1024.resize((size, size), Image.Resampling.LANCZOS)
        icon.save(os.path.join(dir_path, "ic_launcher.png"), "PNG")

        # ic_launcher_round.png
        icon_round = round_1024.resize((size, size), Image.Resampling.LANCZOS)
        icon_round.save(os.path.join(dir_path, "ic_launcher_round.png"), "PNG")

        # ic_launcher_foreground.png
        fg_size = int(size * (108 / 48))
        fg_icon = fg_1024.resize((fg_size, fg_size), Image.Resampling.LANCZOS)
        fg_icon.save(os.path.join(dir_path, "ic_launcher_foreground.png"), "PNG")
        print(f"Updated {folder} ({size}x{size})")

# Update splash drawables
splash_dirs = [d for d in os.listdir(android_res) if "drawable" in d]
for sd in splash_dirs:
    target_splash = os.path.join(android_res, sd, "splash.png")
    if os.path.exists(target_splash):
        try:
            curr = Image.open(target_splash)
            cw, ch = curr.size
            splash_img = Image.new("RGBA", (cw, ch), (0, 0, 0, 255))
            # Fit scaled image into splash
            s_ratio = min(cw / orig.width, ch / orig.height) * 0.8
            sw = int(orig.width * s_ratio)
            sh = int(orig.height * s_ratio)
            scaled_sp = orig.resize((sw, sh), Image.Resampling.LANCZOS)
            splash_img.paste(scaled_sp, ((cw - sw) // 2, (ch - sh) // 2))
            splash_img.save(target_splash, "PNG")
            print(f"Updated splash in {sd} ({cw}x{ch})")
        except Exception as e:
            print(f"Error updating {target_splash}: {e}")

# Web assets
square_1024.resize((512, 512), Image.Resampling.LANCZOS).save(os.path.join(frontend_public, "pwa-icon-512.png"), "PNG")
square_1024.resize((192, 192), Image.Resampling.LANCZOS).save(os.path.join(frontend_public, "pwa-icon-192.png"), "PNG")
square_1024.resize((64, 64), Image.Resampling.LANCZOS).save(os.path.join(frontend_public, "favicon.png"), "PNG")
square_1024.resize((48, 48), Image.Resampling.LANCZOS).save(os.path.join(frontend_public, "favicon.ico"), "ICO")
orig.convert("RGB").save(os.path.join(frontend_public, "anbu-tamil-logo.png"), "PNG")
orig.convert("RGB").save(os.path.join(frontend_public, "brand-logo.jpg"), "JPEG", quality=95)
orig.convert("RGB").save(os.path.join(frontend_public, "og-image.png"), "PNG")
print("Updated frontend public branding images")
