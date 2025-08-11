#!/usr/bin/env python
import sys
import os
import cv2
import whisper
import datetime
import re

def get_video_duration(video_path):
    """
    Get the duration of a video file using OpenCV.
    """
    try:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise Exception(f"Could not open video file: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps
        
        cap.release()
        return duration
    except Exception as e:
        print(f"Error getting video duration: {e}")
        sys.exit(1)

def format_timestamp(seconds):
    """
    Format time in seconds to SRT timestamp format (HH:MM:SS,mmm)
    """
    time_obj = datetime.timedelta(seconds=seconds)
    hours, remainder = divmod(time_obj.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    milliseconds = time_obj.microseconds // 1000
    
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"

def generate_transcription(video_path):
    """
    Generate transcription with word timestamps using Whisper.
    """
    try:
        print(f"✨ Loading Whisper model... This might take a minute bestie!")
        model = whisper.load_model("medium")
        
        print(f"🎤 Transcribing video: {os.path.basename(video_path)}")
        result = model.transcribe(
            video_path, 
            language="en", 
            word_timestamps=True,
            verbose=False
        )
        
        return result
    except Exception as e:
        print(f"Error generating transcription: {e}")
        sys.exit(1)

def segment_transcription(transcription, max_words=6):
    """
    Break down the transcription into smaller segments.
    """
    segmented_subtitles = []
    current_segment = []
    current_segment_start = None
    
    for segment in transcription["segments"]:
        for word_idx, word_info in enumerate(segment["words"]):
            word = word_info["word"]
            start_time = word_info["start"]
            end_time = word_info["end"]
            
            # Initialize new segment if needed
            if current_segment_start is None:
                current_segment_start = start_time
            
            # Add current word to segment
            current_segment.append((word, start_time, end_time))
            
            # Check if we need to finalize this segment
            if len(current_segment) >= max_words:
                segment_text = "".join([w[0] for w in current_segment])
                segment_end = current_segment[-1][2]  # End time of last word
                
                segmented_subtitles.append({
                    "start_time": current_segment_start,
                    "end_time": segment_end,
                    "text": segment_text.strip()
                })
                
                # Reset for next segment
                current_segment = []
                current_segment_start = None
        
        # Don't forget to add any remaining words as a segment
        if current_segment:
            segment_text = "".join([w[0] for w in current_segment])
            segment_end = current_segment[-1][2]
            
            segmented_subtitles.append({
                "start_time": current_segment_start,
                "end_time": segment_end,
                "text": segment_text.strip()
            })
            
            current_segment = []
            current_segment_start = None
    
    return segmented_subtitles

def write_srt_file(segments, output_path):
    """
    Write segmented subtitles to an SRT file.
    """
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            for i, segment in enumerate(segments, 1):
                start_timestamp = format_timestamp(segment["start_time"])
                end_timestamp = format_timestamp(segment["end_time"])
                
                f.write(f"{i}\n")
                f.write(f"{start_timestamp} --> {end_timestamp}\n")
                f.write(f"{segment['text']}\n\n")
        
        print(f"💅 SRT file saved to: {output_path}")
    except Exception as e:
        print(f"Error writing SRT file: {e}")
        sys.exit(1)

def clean_text(text):
    """
    Clean up the transcription text.
    """
    # Remove multiple spaces
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def main():
    if len(sys.argv) != 2:
        print("Usage: python srt_segmenter.py <video_file.mp4>")
        sys.exit(1)
    
    video_path = sys.argv[1]
    if not os.path.exists(video_path):
        print(f"Video file not found: {video_path}")
        sys.exit(1)
    
    # Get base name for output file
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    output_dir = os.path.dirname(video_path)
    output_path = os.path.join(output_dir, f"{base_name}_segmented.srt")
    
    print(f"🎬 Processing video: {video_path}")
    
    # Get video duration for verification
    duration = get_video_duration(video_path)
    print(f"⏱️ Video duration: {duration:.2f} seconds")
    
    # Generate transcription with word timestamps
    transcription = generate_transcription(video_path)
    
    # Segment the transcription
    print("✂️ Breaking transcription into smaller segments...")
    segments = segment_transcription(transcription, max_words=6)
    
    # Write to SRT file
    write_srt_file(segments, output_path)
    
    print(f"✅ Slay! All done with {len(segments)} segments. You're totally gonna love these bite-sized subtitles, bestie!")

if __name__ == "__main__":
    main()

