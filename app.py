from flask import Flask, render_template, request, send_file, session
import cv2
import pytesseract
import os
from fpdf import FPDF
import requests
import unicodedata
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from PIL import Image
from PIL.ExifTags import TAGS
from dotenv import load_dotenv


app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY')
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["10 per minute","100 per hour"]
)

@app.route('/')
def home():
    return render_template('index.html')

def extract_text_from_image(image_path):
    pytesseract.pytesseract.tesseract_cmd = r"C:\Users\arthu\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"

    img = cv2.imread(image_path)

    if img is None:
        raise ValueError("Erro ao carregar a imagem")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    config = r'--oem 3 --psm 6'

    return pytesseract.image_to_string(gray,lang='por', config=config).strip()

def normalize_text(text):
    return unicodedata.normalize('NFKD', text).encode('ASCII', 'ignore').decode('ASCII')

def remove_metadata(image_file):
    image = Image.open(image_file)
    
    metadata = {
        "Filename": image_file.filename,
        "Image Size": image.size,
        "Image Format": image.format,
        "Image Mode": image.mode,
    }
    
    exif_data = image.info.get('exif')
    if exif_data:
        print("Metadados EXIF encontrados.")
        data = list(image.getdata())
        image_without_metadata = Image.new(image.mode, image.size)
        image_without_metadata.putdata(data)
    else:
        print("Nenhum metadado EXIF encontrado.")
    
    return True


@app.route('/extract_text', methods=['POST'])
def extract():
    file = request.files.get('image')

    if not file:
        return "Nenhuma imagem enviada", 400
    
    image_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(image_path)

    remove_metadata(file)

    try:
        resultado = extract_text_from_image(image_path)
    except Exception as e:
        return str(e), 500
    
    resultado = normalize_text(resultado)

    session['ocr_text'] = resultado

    return render_template('index.html', resultado=resultado)

@app.route('/download_pdf')
def download_pdf():
    text = session.get('ocr_text')

    if not text:
        return "Nenhum texto para gerar PDF", 400

    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("DejaVu", "", "C:\\Users\\arthu\\OneDrive\\Área de Trabalho\\ARQUIVOS AREA DE TRABALHO\\coisa\\dejaVuFont\\dejavu-fonts-ttf-2.37\\ttf\\DejaVuSans.ttf", uni=True)
    pdf.set_font("DejaVu", size=12)

    pdf.multi_cell(0, 8, text)

    pdf_path = "static/extracted_text.pdf"
    pdf.output(pdf_path)

    return send_file(pdf_path, as_attachment=True)
    
if __name__ == '__main__':
    app.run(debug=True)

