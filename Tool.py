import streamlit as st
from youtubesearchpython import VideosSearch, Video
import pandas as pd
import re
import time

# --- Configuration ---
st.set_page_config(page_title="YouTube Docs & Sheets Crawler", layout="wide")

# --- Helper Function: Extract Google Links ---
def extract_drive_links(text):
    """
    Scans text for Google Drive, Docs, and Sheets links using Regex.
    """
    if not text:
        return []
    
    # Regex pattern to find docs, sheets, and drive links
    # It looks for https:// followed by docs, drive, or sheets .google.com
    pattern = r'(https?://(?:docs|drive|sheets)\.google\.com/[^\s]+)'
    
    links = re.findall(pattern, text)
    # Clean up links (remove trailing punctuation often captured by regex)
    clean_links = [link.rstrip('.,;)') for link in links]
    return list(set(clean_links)) # Return unique links only

# --- Main UI Layout ---
st.title("🎥 YouTube Resource Crawler")
st.markdown("""
This tool searches YouTube videos, reads the **full description**, and extracts links to 
**Google Sheets, Docs, and Drive files**.
""")

# Input Section
with st.sidebar:
    st.header("Search Settings")
    keyword = st.text_input("Enter Keyword", placeholder="e.g., 'Stock Portfolio Excel'")
    max_videos = st.slider("Number of videos to crawl", min_value=5, max_value=50, value=10)
    start_btn = st.button("Start Crawling", type="primary")

# Output Section
if start_btn and keyword:
    st.write(f"### 🔎 Searching for: '{keyword}'...")
    
    # Container for progress bar
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    results_data = []
    
    try:
        # 1. Perform the initial search
        videos_search = VideosSearch(keyword, limit=max_videos)
        search_results = videos_search.result()['result']
        
        total = len(search_results)
        
        # 2. Iterate through videos
        for i, video in enumerate(search_results):
            try:
                # Update progress
                status_text.text(f"Processing {i+1}/{total}: {video['title'][:40]}...")
                progress_bar.progress((i + 1) / total)
                
                video_id = video['id']
                channel_name = video['channel']['name']
                title = video['title']
                video_link = video['link']
                
                # 3. Fetch Full Video Details (to get the FULL description)
                # The search result often truncates the description. We need the full object.
                video_info = Video.get(video_id)
                full_description = video_info.get('description', '')
                
                # 4. Extract Links
                found_links = extract_drive_links(full_description)
                
                if found_links:
                    for link in found_links:
                        results_data.append({
                            "Channel Name": channel_name,
                            "Video Title": title,
                            "File Link": link,
                            "Video URL": video_link
                        })
                
                # Sleep briefly to prevent rate limiting
                time.sleep(0.5)
                
            except Exception as e:
                continue # Skip video if there's an error accessing details

        progress_bar.empty()
        status_text.empty()

        # 5. Display Results
        if results_data:
            st.success(f"Found {len(results_data)} files!")
            
            df = pd.DataFrame(results_data)
            
            # Display as an interactive table
            st.dataframe(
                df,
                column_config={
                    "File Link": st.column_config.LinkColumn("File Link"),
                    "Video URL": st.column_config.LinkColumn("Video URL")
                },
                use_container_width=True
            )
            
            # Download Button
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Results as CSV",
                data=csv,
                file_name=f'youtube_links_{keyword.replace(" ", "_")}.csv',
                mime='text/csv',
            )
        else:
            st.warning("No Google Docs/Sheets links found in these videos.")

    except Exception as e:
        st.error(f"An error occurred: {e}")

elif start_btn and not keyword:
    st.warning("Please enter a keyword to start.")
