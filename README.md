# EduSummAI: Intelligent YouTube Video Summarizer

An advanced AI-powered academic tool that provides deep insights into YouTube educational content through automated summarization, tone detection, and structured study notes.

## 🚀 Key Features

- **Multi-Length Summarization**: Choose between Short, Medium, or Detailed insights.
- **Time-Stamped Navigation**: Interactive summaries linked to specific video moments.
- **Emotion & Tone Detection**: Automatically classifies content as Educational, Informative, Motivational, or Critical.
- **Topic Extraction**: Visual tag clouds for quick subject overview.
- **Study Notes Mode**: Converts conversational transcripts into structured, exam-ready bullet points.
- **Video Comparison**: Side-by-side intelligence for comparing two different lectures or tutorials.

## 🛠️ Technical Stack

- **Frontend**: Vanilla Modern JS, CSS3 (Glassmorphism), HTML5.
- **Backend**: Python 3.x, Flask.
- **AI/NLP Engine**:
  - `BART` (Transformers) for high-quality summarization.
  - `Zero-Shot Classification` for tone/emotion analysis.
  - `KeyBERT` for semantic keyword extraction.
  - `YouTube Transcript API` for data retrieval.

## 📦 Installation & Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Application**:
   ```bash
   python app.py
   ```

3. **Access the UI**:
   Open `http://localhost:5001` in your browser.

## 📄 Academic Project Documentation
This project is designed as a modular demonstration of modern NLP application in education. Each module (Extraction, Segmentation, Summarization) is isolated for easy understanding and extension.
