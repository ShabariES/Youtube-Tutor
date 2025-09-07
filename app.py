import os
import time
import requests
import streamlit as st
from pytube import YouTube
from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
    CouldNotRetrieveTranscript
)

# --- Function to get the YouTube transcript ---
def get_youtube_transcript(url):
    """Fetches the transcript for a given YouTube video URL."""
    try:
        video_id = YouTube(url).video_id
        yt_api = YouTubeTranscriptApi()
        transcript_list = yt_api.fetch(video_id)
        transcript_text = " ".join([item.text for item in transcript_list])
        return transcript_text
    except TranscriptsDisabled:
        st.error("Error: Transcripts are disabled for this video.")
    except NoTranscriptFound:
        st.error("Error: No transcript found for this video.")
    except VideoUnavailable:
        st.error("Error: This video is unavailable.")
    except CouldNotRetrieveTranscript:
        st.error("Error: Could not retrieve transcript. It may not be available in your region.")
    except Exception as e:
        st.error(f"Unexpected error getting transcript: {e}")
    return None

# --- Streamlit UI ---
st.title("AI-Powered Tutor")
st.write("Ask questions from YouTube lecture transcripts.")

# Check for API key and set default if not found
if "api_key" not in st.session_state:
    st.session_state.api_key = os.getenv("GEMINI_API_KEY", "AIzaSyDJIFPv2V6ubBwN_aY7QC-YGQC75Fu-UAk")

if not st.session_state.api_key:
    st.error("API key is not available. Please set the 'GEMINI_API_KEY' environment variable or provide the key in the code.")
    st.stop()


video_url = st.text_input("Enter YouTube Video URL")

if st.button("Process Video"):
    if video_url:
        st.info("Processing video...")
        transcript = get_youtube_transcript(video_url)

        if transcript:
            st.session_state.transcript = transcript
            st.success("Transcript processed successfully! You can now ask questions.")
            st.write("Transcript excerpt:")
            st.text(transcript[:500] + "...") # Display a short excerpt
    else:
        st.warning("Please enter a valid YouTube URL.")

# --- Main application logic for questions ---
if "transcript" in st.session_state:
    user_question = st.text_input("Ask a question from the video transcript")

    if user_question:
        st.info("Thinking...")
        
        try:
            # Construct the prompt with the transcript as context
            user_query = f"Transcript: {st.session_state.transcript}\n\nQuestion: {user_question}"
            system_prompt = "You are an AI-powered tutor. Your goal is to answer a user's question about the provided lecture transcript. Only use the information from the transcript. If the information is not present, state that you cannot answer the question based on the text provided. Be concise and to the point."

            # API call to the generative model
            payload = {
                "contents": [{"parts": [{"text": user_query}]}],
                "systemInstruction": {"parts": [{"text": system_prompt}]},
            }

            api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-05-20:generateContent?key={st.session_state.api_key}"

            response = None
            retries = 0
            max_retries = 5
            base_delay = 1

            while retries < max_retries:
                try:
                    response = requests.post(api_url, json=payload)
                    if response.status_code != 429:
                        break
                    retries += 1
                    delay = base_delay * (2 ** (retries - 1))
                    time.sleep(delay)
                except requests.exceptions.RequestException as e:
                    retries += 1
                    delay = base_delay * (2 ** (retries - 1))
                    time.sleep(delay)
                    if retries == max_retries:
                        raise e

            if not response or not response.ok:
                raise Exception(f"API request failed with status {response.status_code}: {response.text}")

            result = response.json()
            answer = result.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', "Could not retrieve a valid answer.")
            
            st.write("**Answer:**", answer)

        except Exception as e:
            st.error(f"An error occurred while fetching the answer: {e}")
