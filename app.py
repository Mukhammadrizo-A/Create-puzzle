import os
import uuid
import random
import re
import time
import glob
from flask import Flask, request, url_for, send_from_directory, abort
from markupsafe import escape
from PIL import Image, UnidentifiedImageError

Image.MAX_IMAGE_PIXELS = 10_000_000 
MAX_FILES_IN_DIR = 1000

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024 

SITES_DIR = 'created_sites'
IMAGES_DIR = os.path.join(SITES_DIR, 'images')
os.makedirs(IMAGES_DIR, exist_ok=True)

STYLE = """
<style>
    body { background: #1a1a1a; color: white; font-family: sans-serif; display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 100vh; margin: 0; }
    .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; width: 90vw; max-width: 600px; }
    .puzzle-piece { 
        aspect-ratio: 3 / 2; 
        border: 2px solid #e74c3c; 
        border-radius: 5px; 
        cursor: pointer; 
        background-repeat: no-repeat;
        transition: transform 0.3s;
    }
    .upload-box { border: 2px dashed #e74c3c; padding: 30px; border-radius: 15px; background: #222; text-align: center; }
</style>
"""

def cleanup_old_sites():
    now = time.time()
    seven_days = 604800 
    for folder in [SITES_DIR, IMAGES_DIR]:
        for f in glob.glob(os.path.join(folder, "*.*")):
            try:
                if os.stat(f).st_mtime < now - seven_days:
                    os.remove(f)
            except: pass

@app.route('/')
def index():
    return f'<!DOCTYPE html><html><head><meta charset="UTF-8">{STYLE}</head><body><div class="upload-box"><h1>Конструктор Пазлов</h1><form action="/upload" method="post" enctype="multipart/form-data"><input type="file" name="photo" accept="image/*" required><br><br><button type="submit" style="background:#e74c3c; color:white; border:none; padding:10px 20px; cursor:pointer; border-radius:5px;">СОЗДАТЬ</button></form></div></body></html>'

@app.route('/upload', methods=['POST'])
def upload():
    if len(os.listdir(SITES_DIR)) > MAX_FILES_IN_DIR:
        return "Сервер переполнен. Попробуйте позже.", 503

    file = request.files.get('photo')
    if not file: return "Файл не выбран", 400

    try:
        img = Image.open(file.stream).convert('RGB')
        cleanup_old_sites()
        
        site_id = str(uuid.uuid4())[:8]
        img_filename = f"{site_id}.jpg"
        img.save(os.path.join(IMAGES_DIR, img_filename), "JPEG", quality=80)
        
        img_url = url_for('get_image', filename=img_filename)
        buttons_html = ""
        for r in range(2):
            for c in range(3):
                angle = random.choice([0, 90, 180, 270])
                pos_x, pos_y = c * 50, r * 100 
                buttons_html += f'<div class="puzzle-piece" onclick="rotate(this)" data-angle="{angle}" style="background-image: url({img_url}); background-size: 300% 200%; background-position: {pos_x}% {pos_y}%; transform: rotate({angle}deg);"></div>'

        final_site = f"""<!DOCTYPE html><html><head><meta charset="UTF-8">{STYLE}</head><body><h1>Собери пазл!</h1><div class="grid">{buttons_html}</div><script>function rotate(el){{let a=parseInt(el.getAttribute('data-angle')||0)+90;el.style.transform="rotate("+a+"deg)";el.setAttribute('data-angle',a);}}</script><h2 style="color:red;">By Cherry</h2></body></html>"""
        
        with open(os.path.join(SITES_DIR, f"site_{site_id}.html"), "w", encoding="utf-8") as f:
            f.write(final_site)
        
        share_url = url_for('view_site', site_id=site_id, _external=True)
        return f'<body style="background:#1a1a1a; color:white; text-align:center; padding-top:50px;"><h1>Готово!</h1><input type="text" value="{share_url}" style="width:80%; padding:10px;"><br><br><a href="{share_url}" style="color:#e74c3c;">ОТКРЫТЬ</a></body>'
    except Exception as e:
        return f"Ошибка: {escape(str(e))}", 500

@app.route('/view/<site_id>')
def view_site(site_id):
    if not re.match(r'^[a-f0-9]{8}$', site_id): abort(404)
    path = os.path.join(SITES_DIR, f"site_{site_id}.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f: return f.read()
    return "Не найдено", 404

@app.route('/img/<filename>')
def get_image(filename):
    return send_from_directory(IMAGES_DIR, filename)

if __name__ == '__main__':
    app.run(debug=False)