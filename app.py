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
st.subheader("Professional AI Video Editing Studio")

st.markdown("---")

st.header("📤 Upload Your Video")

video = st.file_uploader(
    "Upload your original video",
    type=["mp4", "mov", "avi", "mkv"]
)

if video:
    st.success("Video uploaded successfully!")
    st.video(video)

    st.write("File:", video.name)
    st.write("Size:", round(video.size / 1024 / 1024, 2), "MB")

    st.markdown("---")
    st.header("⚙️ Editing Settings")

    silence_duration = st.slider(
        "Remove silence longer than (seconds)",
        0.5, 5.0, 1.5, 0.5
    )

    keep_duration = st.slider(
        "Keep a little silence around cuts (seconds)",
        0.0, 1.0, 0.25, 0.05
    )

    if st.button("🚀 Remove Silence and Edit Video"):
        input_path = None
        output_path = None

        try:
            with tempfile.NamedTemporaryFile(
                delete=False, suffix=".mp4"
            ) as temp:
                temp.write(video.getbuffer())
                input_path = temp.name

            output_path = tempfile.mktemp(suffix=".mp4")
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

            progress = st.progress(0)
            status = st.empty()
            status.info("Analysing video audio...")

            command = [
                ffmpeg, "-hide_banner", "-i", input_path,
                "-vn", "-af",
                f"silencedetect=noise=-35dB:d={silence_duration}",
                "-f", "null", "-"
            ]

            result = subprocess.run(
                command, capture_output=True, text=True
            )

            log = result.stderr
            starts = [
                float(x) for x in re.findall(
                    r"silence_start:\s*([\d.]+)", log
                )
            ]
            ends = [
                float(x) for x in re.findall(
                    r"silence_end:\s*([\d.]+)", log
                )
            ]

            with VideoFileClip(input_path) as clip:
                duration = clip.duration
                intervals = []
                for i, start in enumerate(starts):
                    end = ends[i] if i < len(ends) else duration
                    intervals.append((start, end))

                segments = []
                cursor = 0.0

                for start, end in intervals:
                    cut_start = max(cursor, start + keep_duration)
                    if cut_start > cursor:
                        segments.append((cursor, cut_start))
                    cursor = min(duration, end - keep_duration)

                if cursor < duration:
                    segments.append((max(0, cursor), duration))

                if not segments:
                    segments = [(0, duration)]

                status.info("Rendering edited video...")
                progress.progress(40)

                parts = [
                    clip.subclipped(start, end)
                    for start, end in segments
                    if end - start > 0.1
                ]

                if len(parts) == 1:
                    edited = parts[0]
                else:
                    edited = concatenate_videoclips(
                        parts, method="compose"
                    )

                edited.write_videofile(
                    output_path,
                    codec="libx264",
                    audio_codec="aac",
                    preset="ultrafast",
                    logger=None
                )

                if len(parts) > 1:
                    edited.close()

            progress.progress(100)
            status.success("Video editing completed!")

            st.video(output_path)

            with open(output_path, "rb") as file:
                st.download_button(
                    "⬇️ Download Edited Video",
                    data=file,
                    file_name="Sai_Vignesh_Edited.mp4",
                    mime="video/mp4"
                )

        except Exception as error:
            st.error(f"Editing failed: {error}")

        finally:
            if input_path and os.path.exists(input_path):
                os.remove(input_path)

st.markdown("---")
st.caption("Sai Vignesh AI Editor | Built with ❤️")
