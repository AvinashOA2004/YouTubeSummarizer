import re
from youtube_transcript_api import YouTubeTranscriptApi
from transformers import pipeline
from keybert import KeyBERT
import torch

class NLPEngine:
    def __init__(self):
        print("Loading NLP models... This may take a moment.")
        # Device selection
        self.device = 0 if torch.cuda.is_available() else (-1 if not torch.backends.mps.is_available() else "mps")
        
        # Summarization model
        self.summarizer = pipeline("summarization", model="sshleifer/distilbart-cnn-12-6", device=self.device)
        
        # Zero-shot classification for Tone Detection
        self.classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli", device=self.device)
        
        # Keyword extraction
        self.kw_model = KeyBERT()
        
        self.tones = ["Educational", "Informative", "Motivational", "Critical"]
        print("Models loaded successfully.")

    def extract_video_id(self, url):
        video_id_match = re.search(r'(?:v=|\/)([0-9A-Za-z_-]{11}).*', url)
        return video_id_match.group(1) if video_id_match else None

    def get_transcript(self, video_id):
        try:
            api = YouTubeTranscriptApi()
            transcript_list = api.list(video_id)
            
            # Try to get English transcript, or any other if English is unavailable
            try:
                transcript = transcript_list.find_transcript(['en', 'en-US', 'en-GB'])
            except:
                # Fallback to the first available transcript
                transcript = next(iter(transcript_list))
                
            fetched = transcript.fetch()
            
            return [
                {'text': s.text, 'start': s.start, 'duration': s.duration}
                for s in fetched
            ]
        except Exception as e:
            error_msg = str(e).split('\n')[0] # Get first line of error
            print(f"Error fetching transcript for video {video_id}: {error_msg}")
            return {"error": f"Could not retrieve transcript: {error_msg}"}

    def segment_transcript(self, transcript, segment_size_seconds=180):
        """Segments transcript into chunks for time-stamped summaries."""
        segments = []
        current_segment = {"text": "", "start": 0}
        
        for entry in transcript:
            if not current_segment["text"]:
                current_segment["start"] = entry['start']
            
            current_segment["text"] += " " + entry['text']
            
            if entry['start'] - current_segment["start"] >= segment_size_seconds:
                segments.append(current_segment)
                current_segment = {"text": "", "start": 0}
        
        if current_segment["text"]:
            segments.append(current_segment)
            
        return segments

    def summarize_text(self, text, length_type="Medium"):
        # Adjust parameters based on length_type
        if length_type == "Short":
            max_l, min_l = 60, 20
            chunks = [text[:4000]]
        elif length_type == "Detailed":
            max_l, min_l = 180, 80
            # Take up to 4 chunks of 4000 characters each to cover more video content (~30-40 mins)
            chunks = [text[i:i+4000] for i in range(0, min(len(text), 16000), 4000)]
        else: # Medium
            max_l, min_l = 130, 50
            chunks = [text[:4000]]
            
        summaries = []
        for chunk in chunks:
            if len(chunk.strip()) > 100:
                try:
                    res = self.summarizer(chunk, max_length=max_l, min_length=min_l, do_sample=False)
                    summaries.append(res[0]['summary_text'])
                except Exception as e:
                    print(f"Chunk summarization error: {e}")
        
        if not summaries:
            return "Could not generate summary."
            
        return " ".join(summaries)

    def detect_tone(self, text):
        result = self.classifier(text[:2000], candidate_labels=self.tones)
        return result['labels'][0]

    def extract_keywords(self, text):
        keywords = self.kw_model.extract_keywords(text, keyphrase_ngram_range=(1, 1), stop_words='english', top_n=5)
        return [kw[0] for kw in keywords]

    def process_video(self, url, length_type="Medium", study_mode=False):
        video_id = self.extract_video_id(url)
        if not video_id:
            return {"error": "Invalid YouTube URL"}
        
        transcript_data = self.get_transcript(video_id)
        if isinstance(transcript_data, dict) and "error" in transcript_data:
            return transcript_data
        
        transcript = transcript_data
        if not transcript:
            return {"error": "Transcript is empty for this video."}
        
        full_text = " ".join([t['text'] for t in transcript]).strip()
        if not full_text:
            return {"error": "Transcript contains no readable text."}
        
        # 1. Main Summary
        try:
            main_summary = self.summarize_text(full_text, length_type)
        except Exception as e:
            print(f"Summarization error: {e}")
            main_summary = "Summarization failed, but you can still see the insights below."
        
        # 2. Segmented Time-stamped Summaries
        segments = self.segment_transcript(transcript)
        stamped_summaries = []
        for seg in segments:
            # We use a shorter summary for segments
            seg_summary = self.summarizer(seg['text'][:2000], max_length=40, min_length=10, do_sample=False)[0]['summary_text']
            stamped_summaries.append({
                "timestamp": int(seg['start']),
                "time_display": self.format_time(seg['start']),
                "text": seg_summary
            })
            
        # 3. Tone
        tone = self.detect_tone(full_text)
        
        # 4. Keywords
        keywords = self.extract_keywords(full_text)
        
        # 5. Study Notes formatting (if requested)
        notes = None
        if study_mode:
            notes = self.generate_study_notes(full_text, keywords)

        return {
            "video_id": video_id,
            "title": f"Video {video_id}", # Real title extraction would require pytube or youtube_dl, keeping it simple
            "main_summary": main_summary,
            "stamped_summaries": stamped_summaries,
            "tone": tone,
            "keywords": keywords,
            "study_notes": notes
        }

    def format_time(self, seconds):
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{mins}:{secs:02d}"

    def generate_study_notes(self, full_text, keywords):
        # Fallback for transcripts without punctuation
        text_with_fake_sentences = full_text
        if not any(char in full_text for char in '.!?'):
            # Split into chunks of approx 20 words to simulate sentences
            words = full_text.split()
            text_with_fake_sentences = ". ".join([" ".join(words[i:i+20]) for i in range(0, len(words), 20)])
            
        sections = []
        if not keywords:
            keywords = ["Overview", "Key Concepts"]

        for kw in keywords:
            # Look for context containing the keyword
            pattern = rf'[^.!?]*\b{kw}\b[^.!?]*'
            context = re.findall(pattern, text_with_fake_sentences, re.IGNORECASE)
            
            if context:
                points = [s.strip() for s in context if len(s.strip().split()) > 4][:3]
                if points:
                    sections.append({
                        "heading": kw.capitalize(),
                        "points": points
                    })
        
        if not sections:
            sections.append({
                "heading": "General Insights",
                "points": ["The video discusses topics related to " + ", ".join(keywords) + ".", "Main educational takeaways are covered in the summary above."]
            })
            
        return sections
