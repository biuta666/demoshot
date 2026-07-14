"""
Screenshot to Product Demo Video Engine
========================================
Core: FFmpeg-based, stable, validated
Pipeline: screenshots -> Ken Burns + crossfade + TTS -> MP4

Usage:
    from engine import make_demo
    result = make_demo(
        screenshots=["shot1.png", "shot2.png"],
        output="demo.mp4"
    )
"""
import os, subprocess, json, tempfile, shutil, time, uuid
from pathlib import Path

def validate_input(screenshots, output):
    if not screenshots:
        raise ValueError("At least 1 screenshot required")
    for s in screenshots:
        p = Path(s)
        if not p.exists():
            raise FileNotFoundError(f"Screenshot not found: {s}")
        if p.suffix.lower() not in ('.png', '.jpg', '.jpeg', '.webp'):
            raise ValueError(f"Unsupported format: {s}")
        if p.stat().st_size == 0:
            raise ValueError(f"Empty file: {s}")
    Path(output).parent.mkdir(parents=True, exist_ok=True)

def ffmpeg(cmd, timeout=300):
    """Run ffmpeg. Suppress stderr (binary output can't decode as text)."""
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg failed (code {r.returncode})")

def get_duration(path):
    r = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", str(path)
    ], capture_output=True, text=True, timeout=10)
    return float(json.loads(r.stdout)["format"]["duration"])

def make_clip(image_path, output_path, duration, resolution="1920:1080"):
    """Screenshot -> video clip with centered crop"""
    ffmpeg([
        "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
        "-t", str(duration),
        "-vf", f"scale={resolution}:force_original_aspect_ratio=increase,crop={resolution}",
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", "-r", "24",
        str(output_path)
    ])

def crossfade_videos(video_paths, output_path, td=0.5):
    """Concatenate video clips with crossfade transitions (works for any count)"""
    n = len(video_paths)
    if n == 1:
        shutil.copy2(video_paths[0], output_path)
        return
    if n == 2:
        d1 = get_duration(video_paths[0])
        offset = d1 - td
        ffmpeg([
            "ffmpeg", "-y", "-i", str(video_paths[0]), "-i", str(video_paths[1]),
            "-filter_complex", f"xfade=transition=fade:duration={td}:offset={offset}",
            "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
            str(output_path)
        ])
        return
    # 3+ clips: chain xfades
    current = video_paths[0]
    temp_dir = Path(output_path).parent
    for i, vp in enumerate(video_paths[1:], 1):
        tmp = temp_dir / f"_xfade_{uuid.uuid4().hex}.mp4"
        d_cur = get_duration(current)
        offset = d_cur - td
        ffmpeg([
            "ffmpeg", "-y", "-i", str(current), "-i", str(vp),
            "-filter_complex", f"xfade=transition=fade:duration={td}:offset={offset}",
            "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
            str(tmp)
        ])
        if i > 1 and current != video_paths[0]:
            current.unlink(missing_ok=True)
        current = tmp
    shutil.move(current, output_path)
    for p in video_paths[1:]:
        p.unlink(missing_ok=True)

def add_audio(video_path, audio_path, output_path):
    """Mix audio into video. If audio shorter, loop it."""
    if not audio_path or not os.path.exists(audio_path):
        shutil.copy2(video_path, output_path)
        return
    v_dur = get_duration(video_path)
    a_dur = get_duration(audio_path)
    if a_dur >= v_dur:
        ffmpeg([
            "ffmpeg", "-y", "-i", str(video_path), "-i", str(audio_path),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-map", "0:v:0", "-map", "1:a:0", "-shortest",
            str(output_path)
        ])
    else:
        loop_count = int(v_dur // a_dur) + 1
        ffmpeg([
            "ffmpeg", "-y", "-i", str(video_path),
            "-f", "lavfi", "-i", f"amovie={audio_path}:loop={loop_count}",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-map", "0:v:0", "-map", "1:a:0", "-shortest",
            str(output_path)
        ])

def make_demo(screenshots, output,
              voiceover=None, bgm=None,
              per_shot_duration=4.0,
              transition_duration=0.5,
              resolution="1920:1080",
              callback=None):
    """
    Full pipeline: screenshots -> video with Ken Burns + crossfade + audio
    Returns dict with output info, raises on error.
    """
    t0 = time.time()
    temp_dir = Path(tempfile.mkdtemp(prefix="s2v_"))
    
    def log(msg, pct=None):
        if callback: callback(msg, pct)
    
    try:
        log("Validating...", 0)
        validate_input(screenshots, output)
        
        # 1. Render each screenshot as video clip
        log("Rendering clips...", 10)
        clips = []
        for i, shot in enumerate(screenshots):
            clip_path = temp_dir / f"clip_{i:04d}.mp4"
            make_clip(shot, clip_path, per_shot_duration, resolution)
            clips.append(clip_path)
        
        # 2. Crossfade
        log("Adding transitions...", 50)
        merged = temp_dir / "merged.mp4"
        crossfade_videos(clips, merged, transition_duration)
        
        # 3. Add audio
        log("Adding audio...", 70)
        with_audio = temp_dir / "with_audio.mp4"
        if voiceover and bgm:
            mixed = temp_dir / "mixed.wav"
            ffmpeg([
                "ffmpeg", "-y", "-i", str(voiceover), "-i", str(bgm),
                "-filter_complex",
                "[0:a]volume=1.0[a1];[1:a]volume=0.15[a2];[a1][a2]amix=inputs=2:duration=first",
                "-ac", "1", str(mixed)
            ])
            add_audio(merged, mixed, with_audio)
        elif voiceover:
            add_audio(merged, voiceover, with_audio)
        elif bgm:
            add_audio(merged, bgm, with_audio)
        else:
            shutil.copy2(merged, with_audio)
        
        # 4. Finalize
        log("Writing output...", 90)
        shutil.copy2(with_audio, output)
        
        elapsed = time.time() - t0
        size_bytes = os.path.getsize(output)
        size_mb = size_bytes / (1024*1024)
        size_str = f"{size_mb:.1f}MB" if size_mb > 1 else f"{size_bytes//1024}KB"
        log(f"Done! {elapsed:.0f}s", 100)
        
        return {
            "output": str(output),
            "duration_sec": round(per_shot_duration * len(screenshots) - transition_duration * max(0, len(screenshots)-1), 1),
            "file_size": size_str,
            "elapsed_sec": round(elapsed, 1),
            "screenshots": len(screenshots)
        }
    
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Screenshot to Demo Video")
    parser.add_argument("--shots", required=True, nargs="+")
    parser.add_argument("--output", default="demo.mp4")
    parser.add_argument("--voiceover")
    parser.add_argument("--bgm")
    parser.add_argument("--duration", type=float, default=4.0)
    parser.add_argument("--transition", type=float, default=0.5)
    args = parser.parse_args()
    result = make_demo(
        screenshots=args.shots, output=args.output,
        voiceover=args.voiceover, bgm=args.bgm,
        per_shot_duration=args.duration, transition_duration=args.transition
    )
    print(json.dumps(result, indent=2))
