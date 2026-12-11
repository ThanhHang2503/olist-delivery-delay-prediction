"""Compose the recorded browser footage, designed cards, subtitles and optional narration."""

import argparse
from bisect import bisect_right
import hashlib
import json
import shutil
import subprocess
import wave
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BUILD = HERE / ".build"
OUTPUT = HERE / "Olist_Analytics_Demo.mp4"
SIZE = (1920, 1080)
CONTENT_HEIGHT = 952
PALETTE = {"ink": "#eaf9ef", "green": "#122e28", "accent": "#91e2bc", "muted": "#bcdace",
           "paper": "#f2f7f2", "dark": "#132d27"}
TIMELINE = (
    (0, 15, "intro"), (15, 35, "overview"), (35, 106, "analysis"),
    (106, 120, "ablation"), (120, 150, "brazil_single"), (150, 170, "brazil_batch"),
    (170, 208, "vietnam"), (208, 214, "carrier"), (214, 230, "vietnam"), (230, 240, "outro"),
)
CUES = (
    (1, 14, "Olist Analytics · Dự báo nguy cơ giao hàng trễ",
     "Em xin trình bày đề tài dự báo nguy cơ giao hàng trễ trong thương mại điện tử. Mục tiêu là nhận biết sớm những đơn có nguy cơ trễ để người bán kịp kiểm tra tiến độ."),
    (16, 23, "Dữ liệu Olist Brazil · 96.470 đơn hàng",
     "Nghiên cứu sử dụng dữ liệu Ô-lít tại Bra-xin, với hơn chín mươi sáu nghìn đơn hàng."),
    (23, 34, "So sánh bốn thuật toán với mô hình cơ sở · Mô hình chính là Logistic Regression",
     "Nghiên cứu so sánh bốn thuật toán với mô hình cơ sở và chọn hồi quy lô-gít. Kết quả trên tập kiểm thử giảm so với tập xác thực."),
    (36, 44, "Chọn một yếu tố để xem tỷ lệ đơn được mô hình cảnh báo",
     "Ở trang Phân tích, em bắt đầu với khoảng cách từ nơi gửi đến nơi nhận."),
    (45, 58, "Chọn một cột để xem nhận xét và việc cần kiểm tra",
     "Khi chọn một cột, phần nhận xét cập nhật theo nhóm đơn tương ứng. Biểu đồ cho biết tỷ lệ đơn được cảnh báo có nguy cơ giao trễ."),
    (59, 71, "Kết hợp khoảng cách và phí vận chuyển",
     "Em chọn thêm phí vận chuyển. Mỗi cụm cột cho thấy mô hình cảnh báo như thế nào ở những mức phí khác nhau trong cùng nhóm khoảng cách."),
    (72, 88, "Cùng quãng đường, so sánh các mức phí · Cùng mức phí, so sánh các quãng đường",
     "Với nhóm đang chọn, ứng dụng lần lượt đối chiếu các mức phí trong cùng nhóm khoảng cách, rồi đối chiếu các quãng đường trong cùng nhóm phí."),
    (90, 105, "Cảnh báo của mô hình và kết quả giao hàng thực tế là hai thông tin riêng",
     "Khi đổi cột, đề xuất cũng đổi theo. Đơn được cảnh báo vẫn có thể giao đúng hạn. Nhân viên có thể kiểm tra trạng thái vận chuyển trước khi xử lý."),
    (107, 119, "Kết quả đã lưu · Bỏ nhóm vận chuyển làm điểm AP giảm nhiều nhất trên tập xác thực",
     "Đây là biểu đồ thực nghiệm đã lưu. Khi bỏ nhóm thông tin vận chuyển, khả năng xếp các đơn trễ lên đầu giảm nhiều nhất trong các phương án đã thử."),
    (121, 134, "Brazil · Tạo dữ liệu ngẫu nhiên và kiểm tra thông tin đơn",
     "Ở thị trường Bra-xin, em tạo một đơn mẫu ngẫu nhiên. Phí vận chuyển nhập theo đơn vị tiền tệ gốc của bộ dữ liệu."),
    (135, 149, "Dự báo từng đơn · Điểm nguy cơ, phân loại và giải thích",
     "Sau khi dự báo, ứng dụng hiển thị điểm nguy cơ và kết quả phân loại. Biểu đồ bên cạnh cho thấy các thông tin làm điểm tăng hoặc giảm."),
    (151, 160, "Brazil · Tải CSV và dự báo nhiều đơn",
     "Với nhiều đơn, em tải tệp mẫu lên để mô hình dự báo theo từng dòng."),
    (161, 169, "Chọn một dòng để xem giải thích, sau đó xuất CSV",
     "Em chọn một dòng để xem giải thích và xuất toàn bộ kết quả ra tệp."),
    (171, 184, "Việt Nam · Điền dữ liệu mẫu và chọn tỉnh gửi, tỉnh nhận",
     "Ở thị trường Việt Nam, em điền dữ liệu mẫu, chọn nơi nhận và kiểm tra khoảng cách địa lý tự động tính theo hai tỉnh."),
    (185, 199, "Nhập phí bằng VND · Dự báo và xem các yếu tố làm đổi điểm",
     "Em nhập phí vận chuyển bằng đồng Việt Nam. Đây là điểm mô phỏng từ mô hình huấn luyện trên dữ liệu Bra-xin, chưa có nhãn giao hàng Việt Nam để kiểm chứng."),
    (200, 208, "OSRM · Khoảng cách đường bộ, thời gian lái xe và hệ số vòng đường",
     "Ô ét rờ em ước tính thời gian lái xe. Giao hàng còn có khâu lấy hàng, trung chuyển và bàn giao."),
    (208, 214, "GHTK Express · Ví dụ biểu phí và điều kiện dịch vụ",
     "Đây là ví dụ tra cứu biểu phí của Giao Hàng Tiết Kiệm."),
    (214, 229, "Tham chiếu dịch vụ vận chuyển · Đổi phí và dự báo lại",
     "Có thể tra cứu thông tin dịch vụ vận chuyển. Khi sửa phí, kết quả cũ biến mất. Em dự báo lại để xem mô hình phản ứng với đầu vào mới."),
    (231, 239, "Phân tích dữ liệu · Nhận xét tự động · Dự báo nguy cơ giao trễ",
     "Video đến đây là kết thúc. Em trân trọng cảm ơn thầy và các bạn đã theo dõi."),
)


@lru_cache(maxsize=None)
def font(size, bold=False):
    return ImageFont.truetype(r"C:\Windows\Fonts\segoeui" + ("b" if bold else "") + ".ttf", size)


def write_cues():
    def srt_time(value):
        return f"{value // 3600:02}:{value % 3600 // 60:02}:{value % 60:02},000"
    entries = [f"{i}\n{srt_time(start)} --> {srt_time(end)}\n{caption}\n"
               for i, (start, end, caption, _) in enumerate(CUES, 1)]
    (HERE / "demo_subtitles.srt").write_text("\n".join(entries), encoding="utf-8")
    (BUILD / "narration.json").write_text(json.dumps(
        [{"start": start, "end": end, "text": voice} for start, end, _, voice in CUES],
        ensure_ascii=False), encoding="utf-8")
    narration = "\n\n".join(f"**{start // 60:02}:{start % 60:02}–{end // 60:02}:{end % 60:02}**  \n{voice}"
                            for start, end, _, voice in CUES)
    (HERE / "demo_script.md").write_text(
        "# Kịch bản demo Olist Analytics\n\n"
        "## Trình tự thao tác\n\n"
        "| Thời gian | Cảnh | Thao tác |\n|---|---|---|\n"
        "| 00:00–00:15 | Giới thiệu | Tên đề tài, mục tiêu và phạm vi minh họa. |\n"
        "| 00:15–00:35 | Tổng quan | Giới thiệu Olist, các thuật toán, mô hình chính và kết quả đánh giá khái quát. |\n"
        "| 00:35–01:46 | Phân tích | Chọn khoảng cách, chọn cột, thêm phí vận chuyển và đổi nhóm để đọc nhận xét. |\n"
        "| 01:46–02:00 | Kết quả đã lưu | Chèn hình Ablation của TASK 13. Đây là kết quả trên tập xác thực. |\n"
        "| 02:00–02:30 | Brazil một đơn | Đổi thị trường, tạo dữ liệu ngẫu nhiên, dự báo và đọc giải thích. |\n"
        "| 02:30–02:50 | Brazil CSV | Tải bảng mẫu, dự báo, chọn dòng và xuất CSV. |\n"
        "| 02:50–03:50 | Việt Nam | Điền mẫu, chọn tỉnh, đổi phí VND, đọc kết quả và OSRM. Chèn kết quả tra cứu GHTK đã lưu ở 03:28–03:34, rồi quay lại thao tác đổi phí và dự báo lại. |\n"
        "| 03:50–04:00 | Kết thúc | Tóm tắt ba chức năng và cảm ơn. |\n\n"
        "## Lời thuyết minh\n\n" + narration + "\n", encoding="utf-8")


def background():
    image = Image.new("RGB", SIZE, PALETTE["green"])
    pen = ImageDraw.Draw(image)
    for x in range(1130, 1870, 34):
        for y in range(125, 865, 34):
            pen.ellipse((x, y, x+3, y+3), fill="#3f6f60")
    for width, color, points in (
        (5, "#437468", [(1220, 620), (1360, 475), (1515, 530), (1700, 300), (1810, 380)]),
        (8, "#8edab2", [(1230, 650), (1370, 510), (1505, 560), (1680, 350), (1820, 250)]),
    ):
        pen.line(points, fill=color, width=width, joint="curve")
    for x, y in ((1230,650), (1370,510), (1505,560), (1680,350), (1820,250)):
        pen.ellipse((x-10,y-10,x+10,y+10), fill="#163b32", outline="#9de7be", width=4)
    for i, h in enumerate((88, 137, 108, 217, 269)):
        x=1260+i*108
        pen.rounded_rectangle((x, 801-h, x+64, 801), radius=12, fill="#286051", outline="#548b77")
    return image


def title_card(outro=False):
    image = background()
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((105, 110, 320, 165), 10, fill="#2a574b")
    pen.text((122, 121), "Olist Analytics", font=font(28, True), fill=PALETTE["ink"])
    if outro:
        pen.text((101, 240), "Trân trọng cảm ơn!", font=font(91, True), fill=PALETTE["ink"])
        for i, title in enumerate(("Phân tích dữ liệu", "Nhận xét tự động", "Dự báo nguy cơ giao trễ")):
            y = 432 + i * 85
            pen.rounded_rectangle((105, y + 14, 119, y + 28), 4, fill=PALETTE["accent"])
            pen.text((144, y), title, font=font(38), fill=PALETTE["muted"])
    else:
        pen.text((104, 216), "TRƯỜNG ĐẠI HỌC SÀI GÒN", font=font(29, True), fill=PALETTE["accent"])
        pen.text((105, 267), "Khoa Công nghệ thông tin  ·  Môn Phân tích dữ liệu", font=font(29), fill=PALETTE["muted"])
        pen.text((100, 366), "Dự báo nguy cơ", font=font(88, True), fill=PALETTE["ink"])
        pen.text((100, 463), "giao hàng trễ", font=font(88, True), fill=PALETTE["ink"])
        pen.text((105, 585), "trong thương mại điện tử", font=font(48), fill=PALETTE["accent"])
        pen.line((105, 697, 930, 697), fill="#477768", width=2)
        pen.text((105, 751), "Phát hiện sớm đơn hàng có nguy cơ giao trễ", font=font(33, True), fill=PALETTE["ink"])
        pen.text((105, 806), "Dữ liệu Olist  ·  Minh họa tại Brazil và Việt Nam", font=font(29), fill=PALETTE["muted"])
    return image


def ablation_card():
    image = Image.new("RGB", SIZE, PALETTE["paper"])
    pen = ImageDraw.Draw(image)
    pen.text((96, 63), "Ablation Study trên tập xác thực", font=font(49, True), fill=PALETTE["dark"])
    pen.text((98, 135), "Biểu đồ thực nghiệm đã lưu · TASK 13", font=font(28), fill="#466757")
    graph = Image.open(ROOT / "results/ablation/figures/delta_ap.png").convert("RGB")
    graph.thumbnail((1730, 687), Image.Resampling.LANCZOS)
    image.paste(graph, ((1920-graph.width)//2, 208))
    return image


def carrier_card():
    image = Image.new("RGB", SIZE, PALETTE["paper"])
    pen = ImageDraw.Draw(image)
    pen.text((96, 63), "Tham chiếu biểu phí GHTK Express", font=font(49, True), fill=PALETTE["dark"])
    pen.text((98, 135), "Ảnh kiểm thử đã lưu · TASK 19.7 · Minh họa điều kiện áp dụng", font=font(28), fill="#466757")
    path = ROOT / "docs/task_reports/task_19/vietnam_final_screenshots/07_viet_nam_tham_chieu.png"
    with Image.open(path) as source:
        panel = source.convert("RGB").crop((317, 440, 1410, 1017))
    panel = panel.resize((1370, 723), Image.Resampling.LANCZOS)
    image.paste(panel, ((1920-panel.width)//2, 205))
    return image


@lru_cache(maxsize=None)
def subtitle_band(text):
    band = Image.new("RGB", (1920, 128), "#102b25")
    pen = ImageDraw.Draw(band)
    line = font(34, True)
    pen.line((0, 0, 1920, 0), fill="#346555", width=3)
    pen.text((960, 63), text, font=line, fill="#f1fff8", anchor="mm")
    return band


def cursor(image, coords):
    if not coords:
        return
    x, y = coords["x"], coords["y"]
    pen = ImageDraw.Draw(image)
    pen.ellipse((x-12, y-12, x+12, y+12), outline="#a9e9c1", width=3)
    tip = [(x,y), (x+5,y+20), (x+9,y+13), (x+20,y+11)]
    pen.polygon(tip, fill="white", outline="#112a24", width=2)


def ffmpeg_binary():
    installed = shutil.which("ffmpeg")
    if installed:
        return installed
    binary = BUILD / "ffmpeg.exe"
    if binary.exists():
        return str(binary)
    wheel = next(BUILD.glob("imageio_ffmpeg-0.6.0-*.whl"), None)
    if wheel is None:
        raise FileNotFoundError("Cần ffmpeg trên PATH hoặc wheel imageio-ffmpeg trong .build.")
    with ZipFile(wheel) as archive:
        entry, = (name for name in archive.namelist() if name.endswith(".exe"))
        with archive.open(entry) as source, binary.open("wb") as target:
            shutil.copyfileobj(source, target)
    return str(binary)


def render_frames(frame_dir, timeline=TIMELINE):
    manifest = []
    cards = {"intro": title_card(), "outro": title_card(outro=True),
             "ablation": ablation_card(), "carrier": carrier_card()}
    cards["intro"].save(HERE / "intro.png")
    cards["outro"].save(HERE / "outro.png")
    starts = [cue[0] for cue in CUES]
    for start, end, name in timeline:
        source = BUILD / name
        data = json.loads((source / "frames.json").read_text()) if name not in cards else []
        stamps = [frame["time"] for frame in data]
        source_start = 170 if name == "vietnam" else start
        if data and stamps[-1] < end - source_start - 1:
            raise ValueError(f"Đoạn quay {name} bị thiếu. Chỉ đến {stamps[-1]} giây.")
        last_key = None
        for t in range(start * 8, end * 8):
            second = t / 8
            index = bisect_right(starts, second)-1
            subtitle = CUES[index][2] if index >= 0 and second < CUES[index][1] else ""
            if data:
                captured = data[max(0, bisect_right(stamps, second-source_start)-1)]
                key = (captured["file"], subtitle)
            else:
                # Short fades on the graphic scenes, with no fade over the displayed data.
                visible = min(1, (second-start+.125)/.625, (end-second)/.5)
                key = (name, subtitle, visible)
            if key != last_key:
                if data:
                    image = Image.new("RGB", SIZE, PALETTE["paper"])
                    with Image.open(source / captured["file"]) as raw:
                        assert raw.size == (1920, CONTENT_HEIGHT), raw.size
                        image.paste(raw, (0, 0))
                    cursor(image, captured["cursor"])
                else:
                    image = cards[name].copy()
                    if visible < 1:
                        image = Image.blend(Image.new("RGB", SIZE, "#102b25"), image, visible)
                image.paste(subtitle_band(subtitle), (0, CONTENT_HEIGHT))
                file = f"{len(manifest):05d}.jpg"
                image.save(frame_dir / file, quality=91, subsampling=0)
                manifest.append([file, .125])
                last_key = key
            else:
                manifest[-1][1] += .125
        print(f"Đã dựng {name} · {end-start} giây", flush=True)
    lines = ["ffconcat version 1.0"]
    for file, duration in manifest:
        lines.extend((f"file '{file}'", "option framerate 120", f"duration {duration:.3f}"))
    lines.extend((f"file '{manifest[-1][0]}'", "option framerate 120"))
    playlist = frame_dir / "frames.ffconcat"
    playlist.write_text("\n".join(lines) + "\n", encoding="ascii")
    return playlist


def voice_track():
    directory = BUILD / "narration"
    if not directory.exists():
        return None
    output = BUILD / "narration.wav"
    with wave.open(str(directory / "00.wav"), "rb") as first:
        rate, width, channels = first.getframerate(), first.getsampwidth(), first.getnchannels()
    frame_size = width * channels
    track = bytearray(240 * rate * frame_size)
    for index, (start, end, _, _) in enumerate(CUES):
        with wave.open(str(directory / f"{index:02d}.wav"), "rb") as part:
            assert (part.getframerate(), part.getsampwidth(), part.getnchannels()) == (rate, width, channels)
            if part.getnframes() > (end-start) * rate or part.getnframes() < rate:
                raise ValueError(f"Lời đọc {index} không vừa đoạn {start}–{end}.")
            samples = part.readframes(part.getnframes())
            head = start * rate * frame_size
            track[head:head+len(samples)] = samples
    with wave.open(str(output), "wb") as handle:
        handle.setparams((channels, width, rate, 0, "NONE", "not compressed"))
        handle.writeframes(track)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--no-voice", action="store_true")
    args = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    write_cues()
    if args.prepare_only:
        return
    binary = ffmpeg_binary()
    frame_dir = BUILD / "composed"
    frame_dir.mkdir(exist_ok=True)
    playlist = render_frames(frame_dir)
    voice = None if args.no_voice else voice_track()
    command = [binary, "-hide_banner", "-y", "-f", "concat", "-safe", "0", "-i", str(playlist)]
    if voice:
        command += ["-i", str(voice), "-c:a", "aac", "-b:a", "128k"]
    command += ["-t", "240", "-vf", "fps=30,format=yuv420p", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "19", "-movflags", "+faststart", str(OUTPUT)]
    with (BUILD / "render.log").open("w", encoding="utf-8") as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    with OUTPUT.open("rb") as handle:
        print(f"{OUTPUT.name} · {hashlib.file_digest(handle,'sha256').hexdigest()}")


if __name__ == "__main__":
    main()
