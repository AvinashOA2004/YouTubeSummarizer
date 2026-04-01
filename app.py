from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
from nlp_engine import NLPEngine
from fpdf import FPDF
import io

app = Flask(__name__, template_folder='/Users/avi/Desktop/MINI PROJECT/templates', static_folder='/Users/avi/Desktop/MINI PROJECT/static')
CORS(app)

# Initialize the NLP Engine
# Note: In a production environment with many users, we'd use a task queue like Celery.
# For this academic project, we load it in-memory.
nlp = NLPEngine()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/summarize', methods=['POST'])
def summarize():
    data = request.json
    url1 = data.get('url1')
    url2 = data.get('url2')
    length_type = data.get('length', 'Medium')
    study_mode = data.get('study_mode', False)
    compare_mode = data.get('compare_mode', False)

    if not url1:
        return jsonify({"error": "No URL provided"}), 400

    print(f"Processing Request: Study={study_mode}, Compare={compare_mode}")
    result1 = nlp.process_video(url1, length_type, study_mode)
    
    if compare_mode:
        if not url2 or url2.strip() == "":
            return jsonify({"error": "Please provide a second video URL for Comparison Mode"}), 400
        
        result2 = nlp.process_video(url2, length_type, study_mode)
        return jsonify({
            "video1": result1,
            "video2": result2,
            "compare": True
        })
    
    return jsonify({
        "video1": result1,
        "compare": False
    })

@app.route('/export-pdf', methods=['POST'])
def export_pdf():
    data = request.json
    video_data = data.get('video_data', {})
    
    # Helper function to clean text for Latin-1 (Standard PDF Fonts)
    def clean_text(text):
        if not text:
            return ""
        # Replace common unicode characters with their latin-1 equivalents
        replacements = {
            '\u2013': '-', # en dash
            '\u2014': '-', # em dash
            '\u2018': "'", # left single quote
            '\u2019': "'", # right single quote
            '\u201a': "'", # low-9 single quote
            '\u201b': "'", # high-reversed-9 single quote
            '\u201c': '"', # left double quote
            '\u201d': '"', # right double quote
            '\u201e': '"', # low-9 double quote
            '\u201f': '"', # high-reversed-9 double quote
            '\u2026': '...', # ellipsis
            '\u2022': '*', # bullet
            '\u00a0': ' ', # non-breaking space
            '\u2122': '(TM)',
            '\u00ae': '(R)',
            '\u00a9': '(C)',
        }
        for char, replacement in replacements.items():
            text = text.replace(char, replacement)
        # Final safety: encode to latin-1 and ignore anything else
        return text.encode('latin-1', 'ignore').decode('latin-1')

    pdf = FPDF()
    pdf.add_page()
    
    # Use Helvetica instead of Arial (Standard PDF font)
    # Header
    pdf.set_font("Helvetica", 'B', 24)
    pdf.set_text_color(99, 102, 241) 
    pdf.cell(0, 20, "EduSummAI: Academic Report", ln=True, align='C')
    
    pdf.set_font("Helvetica", 'I', 10)
    pdf.set_text_color(128, 128, 128)
    pdf.cell(0, 10, "Generated Report", ln=True, align='C')
    pdf.ln(10)
    
    # Summary
    pdf.set_font("Helvetica", 'B', 16)
    pdf.set_text_color(30, 41, 59)
    pdf.cell(0, 10, "Executive Summary", ln=True)
    pdf.ln(2)
    
    pdf.set_font("Helvetica", '', 11)
    pdf.set_text_color(0, 0, 0)
    summary_text = clean_text(video_data.get('main_summary', 'No summary available.'))
    pdf.multi_cell(0, 7, summary_text)
    pdf.ln(10)
    
    # Keywords
    if video_data.get('keywords'):
        pdf.set_font("Helvetica", 'B', 14)
        pdf.cell(0, 10, "Key Concepts", ln=True)
        pdf.set_font("Helvetica", '', 11)
        pdf.cell(0, 10, ", ".join(video_data.get('keywords')), ln=True)
        pdf.ln(5)
        
    # Study Notes
    if video_data.get('study_notes'):
        pdf.set_font("Helvetica", 'B', 16)
        pdf.cell(0, 10, "Structured Study Notes", ln=True)
        pdf.ln(5)
        
        for section in video_data.get('study_notes'):
            pdf.set_font("Helvetica", 'B', 12)
            pdf.set_text_color(168, 85, 247) 
            heading = clean_text(section.get('heading', 'Key Point'))
            pdf.cell(0, 10, heading, ln=True)
            
            pdf.set_font("Helvetica", '', 11)
            pdf.set_text_color(0, 0, 0)
            for point in section.get('points', []):
                pdf.set_x(10)
                pdf.multi_cell(0, 7, f"- {clean_text(point)}")
            pdf.ln(5)
            
    # Time-stamped Insights
    pdf.add_page()
    pdf.set_font("Helvetica", 'B', 16)
    pdf.cell(0, 10, "Time-Stamped Index", ln=True)
    pdf.ln(5)
    
    for item in video_data.get('stamped_summaries', []):
        pdf.set_font("Helvetica", 'B', 10)
        pdf.set_text_color(99, 102, 241)
        pdf.cell(20, 10, f"[{item.get('time_display')}]", ln=False)
        
        pdf.set_font("Helvetica", '', 10)
        pdf.set_text_color(0, 0, 0)
        clean_item_text = clean_text(item.get('text', ''))
        pdf.multi_cell(0, 10, clean_item_text)
        pdf.ln(2)

    output = io.BytesIO()
    pdf_output = pdf.output()
    if isinstance(pdf_output, (bytes, bytearray)):
        output.write(pdf_output)
    else:
        # Fallback for older versions if it returns string
        output.write(pdf_output.encode('latin-1'))
    output.seek(0)
    
    return send_file(
        output,
        as_attachment=True,
        download_name=f"Summary_{video_data.get('video_id')}.pdf",
        mimetype='application/pdf'
    )

if __name__ == '__main__':
    print("Starting Flask server on http://0.0.0.0:5001")
    app.run(debug=True, host='0.0.0.0', port=5001)
