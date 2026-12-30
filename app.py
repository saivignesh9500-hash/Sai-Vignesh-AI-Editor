
import streamlit as st
import tempfile
import os
import re
import subprocess
import imageio_ffmpeg
from moviepy import VideoFileClip, concatenate_videoclips

st.set_page_config(
    page_title="Sai Vignesh AI Editor",
    page_icon="🎬",
    layout="wide"
)

st.title("🎬 Sai Vignesh AI Editor")
st.subheader("Your All-in-One Video Editing Studio")

st.markdown("---")

video = st.file_uploader(
    "Upload your original video",
    type=["mp4", "mov", "avi", "mkv"]
)

if video:
    st.success("Video uploaded successfully!")
    st.video(video)

    st.write("Filename:", video.name)
    st.write("Size:", f"{video.size / 1024 / 1024:.1f} MB")

    st.markdown("---")
    st.header("Choose Your Editing Style")

    style = st.selectbox(
        "Editing mode",
        [
            "Cinematic Talking Video",
            "Professional Podcast",
            "Fast-Paced Instagram Reel",
            "YouTube Full Video"
        ]
    )

    subtitle_language = st.selectbox(
        "Subtitle language",
        ["English", "Tamil", "Tanglish", "No subtitles"]
    )

    output_format = st.selectbox(
        "Output format",
        ["Original Size", "Vertical 9:16", "Landscape 16:9"]
    )

    st.header("Silence Removal")

    silence_threshold = st.slider(
        "Silence duration to remove (seconds)",
        0.5, 5.0, 1.5, 0.5
    )

    padding = st.slider(
        "Keep natural pause around cuts (seconds)",
        0.0, 0.5, 0.15, 0.05
    )

    if st.button("🚀 Start Video Editing", type="primary"):

        input_path = None
        output_path = None
        clip = None
        edited = None
        parts = []

        try:
            with tempfile.NamedTemporaryFile(
                delete=False, suffix=".mp4"
            ) as temp:
                temp.write(video.getbuffer())
                input_path = temp.name

            output_file = tempfile.NamedTemporaryFile(
                delete=False, suffix=".mp4"
            )
            output_path = output_file.name
            output_file.close()

            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

            progress = st.progress(5)
            status = st.empty()
            status.info("Analysing audio for silence...")

            command = [
                ffmpeg, "-hide_banner",
                "-i", input_path,
                "-vn", "-af",
                f"silencedetect=noise=-35dB:d={silence_threshold}",
                "-f", "null", "-"
            ]

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=1800
            )

            log = result.stderr

            events = re.findall(
                r"silence_start:\s*([\d.]+)|silence_end:\s*([\d.]+)",
                log
            )

            silence_ranges = []
            silence_start = None

            for start, end in events:
                if start:
                    silence_start = float(start)
                elif end and silence_start is not None:
                    silence_ranges.append(
                        (silence_start, float(end))
                    )
                    silence_start = None

            progress.progress(25)

            status.info("Preparing video cuts...")

            clip = VideoFileClip(input_path)
            duration = clip.duration

            if silence_start is not None:
                silence_ranges.append((silence_start, duration))

            keep_ranges = []
            cursor = 0.0

            for start, end in silence_ranges:
                cut_start = max(cursor, start + padding)
                cut_end = min(duration, end - padding)

                if cut_start > cursor:
                    keep_ranges.append((cursor, cut_start))

                cursor = max(cursor, cut_end)

            if cursor < duration:
                keep_ranges.append((cursor, duration))

            if not keep_ranges:
                keep_ranges = [(0.0, duration)]

            keep_ranges = [
                (a, b) for a, b in keep_ranges if b - a > 0.1
            ]

            if not keep_ranges:
                raise ValueError("No usable video sections found.")

            status.info("Rendering your edited video...")

            for start, end in keep_ranges:
                parts.append(clip.subclipped(start, end))

            edited = concatenate_videoclips(
                parts, method="compose"
            )

            progress.progress(60)

            if output_format == "Vertical 9:16":
                w, h = edited.size
                target_ratio = 9 / 16
                current_ratio = w / h

                if current_ratio > target_ratio:
                    new_w = int(h * target_ratio)
                    x = (w - new_w) // 2
                    edited = edited.cropped(
                        x1=x, x2=x + new_w
                    )

                edited = edited.resized(height=1920)

            elif output_format == "Landscape 16:9":
                edited = edited.resized(width=1920)

            status.info("Exporting final video...")

            edited.write_videofile(
                output_path,
                codec="libx264",
                audio_codec="aac",
                preset="ultrafast",
                logger=None
            )

            progress.progress(100)
            status.success("Video export completed!")

            st.header("Your Edited Video")
            st.video(output_path)

            with open(output_path, "rb") as file:
                st.download_button(
                    "⬇️ Download Edited Video",
                    data=file,
                    file_name="Sai_Vignesh_Edited.mp4",
                    mime="video/mp4"
                )

            st.info(
                f"Editing mode: {style} | "
                f"Subtitle selection: {subtitle_language}"
            )

            st.caption(
                "Current engine performs silence removal and "
                "format conversion. AI subtitles, music and "
                "cinematic effects are future modules."
            )

        except Exception as error:
            st.error(f"Editing error: {error}")

        finally:
            if edited is not None:
                edited.close()

            for part in parts:
                part.close()

            if clip is not None:
                clip.close()

            if input_path and os.path.exists(input_path):
                os.remove(input_path)

            if output_path and os.path.exists(output_path):
                os.remove(output_path)

else:
    st.info("Upload a video to start editing.")

st.markdown("---")
st.caption("Sai Vignesh AI Editor | Built with ❤️")
