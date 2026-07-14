# Screenshot to Demo Video

CLI: `python engine.py --shots img1.png img2.png --output demo.mp4`
Python: `from engine import make_demo`

## Usage

```bash
# Basic: 3 screenshots, 4s each
python engine.py --shots shot1.png shot2.png shot3.png --output demo.mp4

# With voiceover
python engine.py --shots *.png --output demo.mp4 --voiceover narration.wav

# With voiceover + background music
python engine.py --shots *.png --output demo.mp4 --voiceover voice.wav --bgm music.mp3

# Custom durations
python engine.py --shots *.png --output demo.mp4 --duration 5.0 --transition 0.3
```

## Pipeline

```
screenshots → Ken Burns clips → crossfade → audio mix → MP4
```

## Requirements

- Python 3.8+
- FFmpeg (in PATH)
- Pillow (for test image generation)
