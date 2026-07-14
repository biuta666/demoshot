"""
DemoShot - Streamlit Web App
HuggingFace Spaces Deployment
Upload screenshots -> AI generates demo video -> Download MP4
"""
import os, sys, tempfile, shutil, json, time
from pathlib import Path

import streamlit as st

# Import engine
sys.path.insert(0, os.path.dirname(__file__))
from engine import make_demo

st.set_page_config(page_title="DemoShot - Screenshot to Demo Video", page_icon="🎬", layout="centered")

st.markdown("""
<style>
    .main-header { text-align:center; font-size:2.5rem; font-weight:800;
        background:linear-gradient(135deg,#667eea,#f472b6);
        -webkit-background-clip:text; -webkit-text-fill-color:transparent;
        margin-bottom:4px; }
    .sub-header { text-align:center; color:#94a3b8; font-size:1rem; margin-bottom:24px; }
    .stButton>button { background:linear-gradient(135deg,#667eea,#764ba2); color:white;
        border:none; font-size:1.1rem; font-weight:600; border-radius:12px; padding:8px 32px; }
    .price-card { background:#1a1a2e; border:1px solid #2d2d44; border-radius:16px; padding:20px; margin:8px; text-align:center; }
    .price { font-size:2rem; font-weight:800; color:#667eea; }
    footer { text-align:center; color:#64748b; font-size:0.8rem; margin-top:32px; }
    div[data-testid="stFileUploader"] { border:2px dashed #667eea; border-radius:16px; padding:16px; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-header">🎬 DemoShot</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Upload screenshots. Get a product demo video. No editing skills needed.</div>', unsafe_allow_html=True)

# ====== Upload Section ======
st.markdown("### 1. Upload Screenshots")
uploaded_files = st.file_uploader(
    "Drop your screenshots here (PNG/JPG, 2-10 images)",
    type=["png", "jpg", "jpeg", "webp"],
    accept_multiple_files=True,
    label_visibility="collapsed"
)

# ====== Options ======
st.markdown("### 2. Customize")
col1, col2 = st.columns(2)
with col1:
    per_shot = st.slider("Duration per screenshot (seconds)", 2.0, 8.0, 4.0, 0.5)
with col2:
    transition = st.slider("Transition duration (seconds)", 0.3, 1.5, 0.5, 0.1)

voiceover_file = st.file_uploader("Optional: Add voiceover (WAV/MP3)", type=["wav", "mp3"], label_visibility="collapsed")

# ====== Generate ======
generate = st.button("🎬 Generate Demo Video", use_container_width=True, type="primary")

if generate:
    if not uploaded_files or len(uploaded_files) < 1:
        st.error("Please upload at least 1 screenshot")
        st.stop()
    
    if len(uploaded_files) > 20:
        st.error("Maximum 20 screenshots")
        st.stop()
    
    # Save uploaded files
    temp_dir = tempfile.mkdtemp(prefix="demoshot_")
    screenshots = []
    
    try:
        for f in uploaded_files:
            path = os.path.join(temp_dir, f.name)
            with open(path, "wb") as fh:
                fh.write(f.read())
            screenshots.append(path)
        
        voiceover_path = None
        if voiceover_file:
            voiceover_path = os.path.join(temp_dir, voiceover_file.name)
            with open(voiceover_path, "wb") as fh:
                fh.write(voiceover_file.read())
        
        output_path = os.path.join(temp_dir, "output.mp4")
        
        # Progress bar
        progress = st.progress(0, text="Initializing...")
        status_text = st.empty()
        
        def callback(msg, pct):
            if pct is not None:
                progress.progress(min(pct, 100))
            status_text.text(msg)
        
        # Generate!
        start = time.time()
        result = make_demo(
            screenshots=screenshots,
            output=output_path,
            voiceover=voiceover_path,
            per_shot_duration=per_shot,
            transition_duration=transition,
            callback=callback
        )
        elapsed = time.time() - start
        
        progress.progress(100)
        status_text.text("Done!")
        
        # Show result
        st.success(f"✅ Video generated!")
        st.info(f"Duration: {result['duration_sec']}s | Size: {result['file_size']} | Time: {elapsed:.0f}s | Screenshots: {result['screenshots']}")
        
        with open(output_path, "rb") as f:
            st.download_button(
                "📥 Download MP4",
                f,
                file_name="demoshot_output.mp4",
                mime="video/mp4",
                use_container_width=True
            )
        
        # Preview
        st.video(output_path)
        
    except Exception as e:
        st.error(f"Error: {str(e)}")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

# ====== Info ======
with st.expander("About DemoShot", expanded=True):
    st.markdown("""
    **How it works:**
    1. Upload 2-20 screenshots of your product
    2. Set timing preferences
    3. AI generates a smooth demo video with Ken Burns zoom + crossfade
    4. Download your MP4 ready for YouTube, Twitter, or your website
    
    **Features:**
    - Ken Burns gentle zoom effect on each screenshot
    - Professional crossfade transitions
    - Optional voiceover support
    - 1920x1080 HD output
    - 100% private - files deleted after processing
    
    **Pricing:**
    - **Starter** - $9/mo: 10 videos, up to 5 screenshots
    - **Pro** - $19/mo: 50 videos, up to 20 screenshots + voiceover + BGM
    - **Lifetime** - $99: Unlimited everything
    """)

# Payment
st.markdown("---")
st.markdown("### 💳 Support DemoShot")
col_a, col_b, col_c = st.columns(3)
with col_a:
    st.markdown(f'<div class="price-card"><div class="price">$9</div><p>Starter<br>per month</p><a href="https://paypal.me/biuta666/9" target="_blank"><button style="background:#667eea;color:white;border:none;border-radius:8px;padding:8px 24px;cursor:pointer;width:100%">Subscribe</button></a></div>', unsafe_allow_html=True)
with col_b:
    st.markdown(f'<div class="price-card" style="border-color:#667eea"><div class="price">$19</div><p>Pro<br>per month</p><a href="https://paypal.me/biuta666/19" target="_blank"><button style="background:#764ba2;color:white;border:none;border-radius:8px;padding:8px 24px;cursor:pointer;width:100%">Subscribe</button></a></div>', unsafe_allow_html=True)
with col_c:
    st.markdown(f'<div class="price-card"><div class="price">$99</div><p>Lifetime<br>once</p><a href="https://paypal.me/biuta666/99" target="_blank"><button style="background:#667eea;color:white;border:none;border-radius:8px;padding:8px 24px;cursor:pointer;width:100%">Buy</button></a></div>', unsafe_allow_html=True)

st.markdown("<footer>Built with FFmpeg + Python | <a href='https://github.com/biuta666'>GitHub</a></footer>", unsafe_allow_html=True)
