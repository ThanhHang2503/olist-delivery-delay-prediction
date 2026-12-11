"""Replace the title and audio in the delivered MP4 while reusing the recorded scenes."""

import hashlib
import os
import re
import subprocess

from render_demo import BUILD, CUES, HERE, OUTPUT, ffmpeg_binary, subtitle_band, title_card, voice_track


def main():
    binary = ffmpeg_binary()
    audio = voice_track()
    if audio is None:
        raise FileNotFoundError("Chưa có lời thuyết minh mới.")
    intro = title_card()
    opening = BUILD / "opening.png"
    intro_frame = intro.copy()
    intro_frame.paste(subtitle_band(CUES[0][2]), (0, 952))
    intro_frame.save(opening)
    target = BUILD / "revised.mp4"
    graph = ("[0:v]trim=start_frame=450,setpts=PTS-STARTPTS,setsar=1[recorded];"
             "[1:v]format=yuv420p,setsar=1,fade=t=in:d=0.5:color=0x102b25,"
             "fade=t=out:st=14.6:d=0.4:color=0x102b25[title];"
             "[title][recorded]concat=n=2:v=1:a=0,fps=30,tpad=stop_mode=clone:stop=1[v]")
    command = [binary, "-hide_banner", "-y", "-i", str(OUTPUT),
               "-loop", "1", "-framerate", "30", "-t", "15", "-i", str(opening), "-i", str(audio),
               "-filter_complex", graph, "-map", "[v]", "-map", "2:a:0", "-t", "240",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(target)]
    with (BUILD / "voice-revision.log").open("w", encoding="utf-8") as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    verified = subprocess.run([binary, "-hide_banner", "-xerror", "-i", str(target),
                               "-map", "0:v:0", "-map", "0:a:0", "-af", "volumedetect",
                               "-f", "null", os.devnull], capture_output=True, text=True, check=True).stderr
    (BUILD / "voice-verification.txt").write_text(verified, encoding="utf-8")
    if not all(re.search(pattern, verified) for pattern in
               (r"Video: h264.*1920x1080.*30 fps", r"Duration: 00:04:00\.00",
                r"frame=\s*7200", r"Audio: aac")):
        raise ValueError("Tệp mới chưa đạt yêu cầu định dạng hoặc thời lượng.")
    intro.save(HERE / "intro.png")
    os.replace(target, OUTPUT)
    with OUTPUT.open("rb") as handle:
        print(f"{OUTPUT.name} · SHA-256 {hashlib.file_digest(handle, 'sha256').hexdigest()}")


if __name__ == "__main__":
    main()
