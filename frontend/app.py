"""
Streamlit frontend for AI Content Generation POC.
Provides UI for chat, image generation, video generation, and brand management.
"""
import streamlit as st
import requests
from pathlib import Path
import time
from typing import Optional, Dict, List
import os
from dotenv import load_dotenv

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(
    page_title="AI Content Generator",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded"
)

def init_session_state():
    """Initialize session state variables."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "current_brand" not in st.session_state:
        st.session_state.current_brand = None
    if "brands" not in st.session_state:
        st.session_state.brands = []

def get_brands() -> List[Dict]:
    """Get all brands from the backend."""
    try:
        response = requests.get(f"{API_BASE_URL}/api/brands")
        if response.status_code == 200:
            return response.json().get("brands", [])
        return []
    except Exception as e:
        st.error(f"Error fetching brands: {e}")
        return []

def show_home_page():
    """Show home page with overview."""
    st.title("✨ AI Content Generator")
    st.markdown("### Welcome to your AI-powered content creation studio")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.info("💬 **Chat**\nAsk questions about your brands using RAG")
    
    with col2:
        st.info("🎨 **Generate Images**\nCreate brand-aligned images with AI")
    
    with col3:
        st.info("🎬 **Generate Videos**\nTransform images into dynamic videos")
    
    st.markdown("---")
    
    brands = get_brands()
    st.session_state.brands = brands
    
    if brands:
        st.success(f"📚 **{len(brands)} brand(s)** in knowledge base")
        for brand in brands:
            with st.expander(f"📖 {brand['brand']}"):
                st.write(f"**Documents:** {brand['total_documents']}")
                st.write(f"**Last updated:** {brand.get('last_ingested_at', 'Unknown')}")
    else:
        st.warning("No brands in knowledge base. Upload documents in the Brand Knowledge page.")
    
    st.markdown("---")
    st.markdown("**Quick Start:**")
    st.markdown("1. Upload brand documents in **Brand Knowledge** page")
    st.markdown("2. Chat with your brand data in **Chat** page")
    st.markdown("3. Generate images in **Generate** page")
    st.markdown("4. Create videos from images")

def show_chat_page():
    """Show chat page with RAG Q&A."""
    st.title("💬 Brand Chat")
    
    brands = get_brands()
    st.session_state.brands = brands
    
    if not brands:
        st.warning("No brands available. Please upload brand documents first.")
        return
    
    brand_options = ["All Brands"] + [b["brand"] for b in brands]
    selected_brand = st.selectbox("Select Brand", brand_options)
    
    if selected_brand != "All Brands":
        st.session_state.current_brand = selected_brand
    else:
        st.session_state.current_brand = None
    
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "sources" in message and message["sources"]:
                with st.expander("📚 Sources"):
                    for i, source in enumerate(message["sources"]):
                        st.markdown(f"**Source {i+1}** (relevance: {source['relevance']:.2f})")
                        st.text(source["text"][:200] + "...")
    
    if prompt := st.chat_input("Ask a question about your brand..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    response = requests.post(
                        f"{API_BASE_URL}/api/chat",
                        json={
                            "query": prompt,
                            "brand": st.session_state.current_brand
                        }
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        answer = result.get("answer", "No answer available")
                        sources = result.get("sources", [])
                        
                        st.markdown(answer)
                        
                        if sources:
                            with st.expander("📚 Sources"):
                                for i, source in enumerate(sources):
                                    st.markdown(f"**Source {i+1}** (relevance: {source['relevance']:.2f})")
                                    st.text(source["text"][:200] + "...")
                        
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": answer,
                            "sources": sources
                        })
                    else:
                        st.error(f"Error: {response.status_code}")
                
                except Exception as e:
                    st.error(f"Error: {e}")

def show_generate_page():
    """Show image and video generation page."""
    st.title("🎨 Generate Content")
    
    tab1, tab2 = st.tabs(["🖼️ Image Generation", "🎬 Video Generation"])
    
    with tab1:
        st.subheader("Generate Image")
        
        prompt = st.text_area("Prompt", placeholder="A professional product photo of...", height=100)
        
        col1, col2 = st.columns(2)
        with col1:
            steps = st.slider("Steps", 1, 10, 4)
        with col2:
            seed = st.number_input("Seed (-1 for random)", -1, 999999, -1)
        
        if st.button("🎨 Generate Image", type="primary"):
            if not prompt:
                st.error("Please enter a prompt")
            else:
                with st.spinner("Generating image..."):
                    try:
                        response = requests.post(
                            f"{API_BASE_URL}/api/image/generate",
                            json={
                                "prompt": prompt,
                                "steps": steps,
                                "seed": seed
                            }
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            image_path = result.get("image_path")
                            
                            if image_path and Path(image_path).exists():
                                st.success("Image generated successfully!")
                                st.image(image_path, caption=prompt)
                                
                                with open(image_path, "rb") as f:
                                    st.download_button(
                                        "📥 Download Image",
                                        f,
                                        file_name=Path(image_path).name,
                                        mime="image/png"
                                    )
                            else:
                                st.error("Image file not found")
                        else:
                            st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
                    
                    except Exception as e:
                        st.error(f"Error: {e}")
    
    with tab2:
        st.subheader("Generate Video from Image")
        
        uploaded_file = st.file_uploader("Upload Image", type=["png", "jpg", "jpeg"])
        
        if uploaded_file:
            st.image(uploaded_file, caption="Input Image", width=300)
            
            video_prompt = st.text_area("Video Prompt (optional)", placeholder="Camera zooms out slowly...", height=100)
            
            col1, col2 = st.columns(2)
            with col1:
                frames = st.slider("Frames", 10, 60, 30)
            with col2:
                fps = st.slider("FPS", 5, 30, 10)
            
            if st.button("🎬 Generate Video", type="primary"):
                import tempfile
                
                with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp_file:
                    tmp_file.write(uploaded_file.getvalue())
                    tmp_path = tmp_file.name
                
                with st.spinner("Generating video (this may take a minute)..."):
                    try:
                        response = requests.post(
                            f"{API_BASE_URL}/api/video/generate",
                            json={
                                "image_path": tmp_path,
                                "prompt": video_prompt,
                                "frames": frames,
                                "fps": fps
                            }
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            job_id = result.get("job_id")
                            
                            progress_bar = st.progress(0)
                            status_text = st.empty()
                            
                            max_attempts = 60
                            for attempt in range(max_attempts):
                                time.sleep(2)
                                
                                status_response = requests.get(
                                    f"{API_BASE_URL}/api/video/job/{job_id}"
                                )
                                
                                if status_response.status_code == 200:
                                    status_data = status_response.json()
                                    status = status_data.get("status")
                                    
                                    progress_bar.progress((attempt + 1) / max_attempts)
                                    status_text.text(f"Status: {status}")
                                    
                                    if status == "complete":
                                        video_path = status_data.get("video_path")
                                        
                                        if video_path and Path(video_path).exists():
                                            st.success("Video generated successfully!")
                                            st.video(video_path)
                                            
                                            with open(video_path, "rb") as f:
                                                st.download_button(
                                                    "📥 Download Video",
                                                    f,
                                                    file_name=Path(video_path).name,
                                                    mime="video/mp4"
                                                )
                                        break
                                    
                                    elif status == "failed":
                                        error = status_data.get("error", "Unknown error")
                                        st.error(f"Video generation failed: {error}")
                                        break
                            else:
                                st.warning("Video generation timed out. Please try again.")
                        
                        else:
                            st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
                    
                    except Exception as e:
                        st.error(f"Error: {e}")
                    
                    finally:
                        if Path(tmp_path).exists():
                            Path(tmp_path).unlink()

def show_brand_knowledge_page():
    """Show brand knowledge management page."""
    st.title("📚 Brand Knowledge")
    
    st.markdown("Upload brand documents to enable RAG-based chat.")
    
    brands = get_brands()
    st.session_state.brands = brands
    
    if brands:
        st.success(f"**{len(brands)} brand(s)** in knowledge base")
        for brand in brands:
            with st.expander(f"📖 {brand['brand']}"):
                st.write(f"**Documents:** {brand['total_documents']}")
                st.write(f"**Created:** {brand.get('created_at', 'Unknown')}")
                st.write(f"**Last updated:** {brand.get('last_ingested_at', 'Unknown')}")
    
    st.markdown("---")
    st.subheader("Upload Brand Document")
    
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=["csv", "xlsx", "pdf", "txt", "docx"],
        help="CSV/XLSX files should have a 'brand' column. For other formats, specify brand name below."
    )
    
    brand_name = st.text_input(
        "Brand Name (required for PDF/TXT/DOCX)",
        placeholder="e.g., Nike"
    )
    
    if st.button("📤 Upload & Ingest", type="primary"):
        if not uploaded_file:
            st.error("Please upload a file")
        elif uploaded_file.name.endswith(('.pdf', '.txt', '.docx')) and not brand_name:
            st.error("Please specify a brand name for this file type")
        else:
            with st.spinner("Uploading and ingesting document..."):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
                    data = {}
                    if brand_name:
                        data["brand"] = brand_name
                    
                    upload_response = requests.post(
                        f"{API_BASE_URL}/api/brands/upload",
                        files=files,
                        data=data
                    )
                    
                    if upload_response.status_code == 200:
                        upload_result = upload_response.json()
                        file_path = upload_result.get("file_path")
                        
                        ingest_data = {"file_path": file_path}
                        if brand_name:
                            ingest_data["brand"] = brand_name
                        
                        ingest_response = requests.post(
                            f"{API_BASE_URL}/api/brands/ingest",
                            data=ingest_data
                        )
                        
                        if ingest_response.status_code == 200:
                            ingest_result = ingest_response.json()
                            brands_added = ingest_result.get("brands", [])
                            total_chunks = ingest_result.get("total_chunks", 0)
                            
                            st.success(f"Successfully ingested {total_chunks} chunks for brands: {', '.join(brands_added)}")
                            st.rerun()
                        else:
                            st.error(f"Ingestion error: {ingest_response.json().get('detail', 'Unknown error')}")
                    else:
                        st.error(f"Upload error: {upload_response.json().get('detail', 'Unknown error')}")
                
                except Exception as e:
                    st.error(f"Error: {e}")

def show_library_page():
    """Show media library page."""
    st.title("📁 Media Library")
    
    try:
        response = requests.get(f"{API_BASE_URL}/api/media?limit=50")
        
        if response.status_code == 200:
            result = response.json()
            items = result.get("items", [])
            
            if not items:
                st.info("No media items yet. Generate some content to see it here!")
            else:
                st.success(f"**{len(items)} media item(s)**")
                
                for item in items:
                    with st.expander(f"{item['id'][:8]}... - {item['status']}"):
                        col1, col2 = st.columns([2, 1])
                        
                        with col1:
                            st.write(f"**Prompt:** {item.get('prompt', 'N/A')}")
                            st.write(f"**Model:** {item.get('model', 'N/A')}")
                            st.write(f"**Status:** {item['status']}")
                            st.write(f"**Created:** {item.get('timestamp', 'N/A')}")
                        
                        with col2:
                            file_path = item.get("file_path")
                            if file_path and Path(file_path).exists():
                                mime_type = item.get("mime_type", "")
                                
                                if "image" in mime_type:
                                    st.image(file_path, width=200)
                                elif "video" in mime_type:
                                    st.video(file_path)
        else:
            st.error(f"Error fetching media: {response.status_code}")
    
    except Exception as e:
        st.error(f"Error: {e}")

def main():
    """Main application."""
    init_session_state()
    
    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Go to",
        ["🏠 Home", "💬 Chat", "🎨 Generate", "📚 Brand Knowledge", "📁 Library"]
    )
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Settings")
    st.sidebar.text(f"API: {API_BASE_URL}")
    
    if page == "🏠 Home":
        show_home_page()
    elif page == "💬 Chat":
        show_chat_page()
    elif page == "🎨 Generate":
        show_generate_page()
    elif page == "📚 Brand Knowledge":
        show_brand_knowledge_page()
    elif page == "📁 Library":
        show_library_page()

if __name__ == "__main__":
    main()
