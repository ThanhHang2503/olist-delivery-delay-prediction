"""Run the three-page local demo in desktop-sized Microsoft Edge and capture evidence."""

import argparse
import base64
import csv
import io
import json
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener
from urllib.parse import urlparse

from websockets.sync.client import connect

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results/streamlit_ui/screenshots"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
OPENER = build_opener(ProxyHandler({}))
FLAGS = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


def port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def eventually(func, description, timeout=22):
    limit = time.monotonic() + timeout
    while time.monotonic() < limit:
        result = func()
        if result:
            return result
        time.sleep(.23)
    raise AssertionError(description)


def read_http(url):
    try:
        with OPENER.open(url, timeout=2) as response:
            return response.read()
    except (TimeoutError, URLError):
        return None


class Browser:
    def __init__(self, ws):
        self.ws = ws
        self.request_id = 0

    def send(self, method, **params):
        self.request_id += 1
        self.ws.send(json.dumps({"id": self.request_id, "method": method, "params": params}))
        while True:
            result = json.loads(self.ws.recv(timeout=20))
            if result.get("id") == self.request_id:
                if "error" in result:
                    raise RuntimeError(result["error"])
                return result["result"]

    def evaluate(self, expression):
        response = self.send("Runtime.evaluate", expression=expression, returnByValue=True)
        if "exceptionDetails" in response:
            raise RuntimeError(response["exceptionDetails"])
        return response["result"].get("value")

    def visible(self, text):
        return self.evaluate(f"(document.body?.innerText || '').includes({json.dumps(text)})")

    def wait_text(self, text):
        try:
            eventually(lambda: self.visible(text), f"Missing {text!r}")
        except AssertionError as exc:
            raise AssertionError(f"{exc}; page: {self.evaluate('document.body?.innerText')}") from exc

    def click_text(self, label, selector="button"):
        expr = f"""(() => {{
          const x=[...document.querySelectorAll({json.dumps(selector)})]
            .find(el=>!el.disabled && (el.innerText.trim()=== {json.dumps(label)}
              || [...el.querySelectorAll('p, span')].some(part=>part.innerText.trim()=== {json.dumps(label)})));
          if (!x) return false;
          x.scrollIntoView({{block:'center'}}); const r=x.getBoundingClientRect();
          return {{x:r.x+r.width/2, y:r.y+r.height/2}};
        }})()"""
        self.click(eventually(lambda: self.evaluate(expr), f"Missing control: {label}"))

    def click(self, point):
        self.send("Input.dispatchMouseEvent", type="mouseMoved", **point)
        self.send("Input.dispatchMouseEvent", type="mousePressed", button="left", clickCount=1, **point)
        self.send("Input.dispatchMouseEvent", type="mouseReleased", button="left", clickCount=1, **point)

    def click_control(self, selector):
        point = eventually(lambda: self.evaluate(f"""(() => {{
          const element = document.querySelector({json.dumps(selector)});
          if (!element) return null;
          const bounds = element.getBoundingClientRect();
          const x = bounds.x + bounds.width / 2, y = bounds.y + bounds.height / 2;
          return element.contains(document.elementFromPoint(x, y)) ? {{x, y}} : null;
        }})()"""), f"Control is not clickable: {selector}")
        self.click(point)

    def fill_text(self, label, value):
        eventually(lambda: self.evaluate(f"""(() => {{
          const block = [...document.querySelectorAll('[data-testid=stTextInput]')].find(el =>
            el.querySelector('label')?.innerText.trim() === {json.dumps(label)});
          const field = block?.querySelector('input');
          if (!field) return false;
          field.focus(); field.select(); return true;
        }})()"""), f"Missing input {label}")
        if value:
            self.send("Input.insertText", text=value)
        else:
            self.send("Input.dispatchKeyEvent", type="keyDown", key="Backspace", code="Backspace", windowsVirtualKeyCode=8)
            self.send("Input.dispatchKeyEvent", type="keyUp", key="Backspace", code="Backspace", windowsVirtualKeyCode=8)
        self.send("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13)
        self.send("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)

    def capture(self, name, *, focus=None):
        self.evaluate("window.scrollTo(0,0)")
        self.evaluate("document.querySelector('[data-testid=stMain]')?.scrollTo(0,0)")
        if focus:
            self.evaluate(f"document.querySelector({json.dumps(focus)})?.scrollIntoView({{block:'end'}})")
        if self.evaluate("Boolean(document.querySelector('[data-testid=stVegaLiteChart]'))"):
            eventually(lambda: self.evaluate(
                "Boolean(document.querySelector('[data-testid=stVegaLiteChart] g.role-mark, "
                "[data-testid=stVegaLiteChart] canvas'))"
            ), "Chart has not finished rendering")
        time.sleep(.45)
        png = self.send("Page.captureScreenshot", format="png", fromSurface=True)["data"]
        (OUTPUT / f"{name}.png").write_bytes(base64.b64decode(png))

    def chart_mark(self, *, points=False):
        selector = 'g.mark-symbol.role-mark path' if points else 'g.role-mark path, g.role-mark rect'
        expr = """(() => {
          const chart = document.querySelector('[data-testid=stVegaLiteChart]');
          if (!chart) return null;
          chart.scrollIntoView({block:'center'});
          const marks = [...chart.querySelectorAll(SELECTOR)]
             .filter(el => {const r=el.getBoundingClientRect(); return r.width > 5 && r.height > 3});
          const mark = marks.at(0) || chart.querySelector('canvas');
          if (!mark) return null;
          const r=mark.getBoundingClientRect();
          return {x:r.x+r.width*.5,y:r.y+r.height*.72};
        })()""".replace("SELECTOR", json.dumps(selector))
        return eventually(lambda: self.evaluate(expr), "Chart mark not available")


def verify(browser, download_dir, analysis_only=False, overview_only=False):
    browser.wait_text("Hiệu suất mô hình")
    for label in ("Olist Analytics", "Tổng quan", "Phân tích", "Dự báo", "0,07535", "LR-B-before", "48,57%",
                  "Brazilian E-Commerce Public Dataset by Olist", "Mục tiêu là phát hiện sớm",
                  "Tập A · 2 đặc trưng", "Tập B · 7 đặc trưng",
                  "Tập đặc trưng", "Độ chính xác trung bình (AP)"):
        browser.wait_text(label)
    values = browser.evaluate("""[...document.querySelectorAll('[data-testid=stMetricValue]')].map(el => el.innerText)""")
    assert values == ["96.470", "4", "7", "Logistic Regression"], values
    heights = browser.evaluate("""[...document.querySelectorAll('[data-testid=stMetric]')]
      .map(el => el.getBoundingClientRect().height)""")
    assert max(heights) - min(heights) < 2, heights
    assert browser.evaluate("document.querySelector('.st-key-olist_active a')?.innerText.includes('Tổng quan')")
    assert browser.evaluate("""(() => {
      const links = [...document.querySelectorAll('[data-testid=stSidebar] .st-key-olist_nav a')];
      return links.length === 3 && links.every(link => link.querySelector('[data-testid=stIconMaterial], svg')) &&
        !document.querySelector('[data-testid=stMain] .st-key-olist_nav');
    })()""")
    def chart_width():
        return browser.evaluate("document.querySelector('[data-testid=stVegaLiteChart]')?.getBoundingClientRect().width")

    original_width = eventually(chart_width, "The overview chart did not render")
    browser.click_control('[data-testid="stSidebarCollapseButton"] button')
    eventually(lambda: (chart_width() or 0) > original_width + 140, "Collapsing the sidebar did not widen the chart")
    if not analysis_only:
        browser.capture("01b_tong_quan_thu_gon")
    browser.click_control('[data-testid="stExpandSidebarButton"]')
    eventually(lambda: abs((chart_width() or 0) - original_width) < 3, "Expanding the sidebar did not restore the layout")
    if not analysis_only:
        browser.capture("01_tong_quan")
        browser.click_text("Kết quả chi tiết và thời gian xử lý", "summary")
        browser.wait_text("Tải CSV")
        browser.capture("02_tong_quan_chi_tiet")
    if overview_only:
        browser.click_text("Vì sao chọn LR-B-before?", "summary")
        browser.wait_text("Trên tập kiểm thử, AP là 0,03876")
        return

    def wait_insight(scope, bars=0):
        eventually(lambda: browser.evaluate(f"""(() => {{
          const panel = document.querySelector('.olist-insight[data-scope="{scope}"]');
          return !!panel && panel.querySelectorAll('.olist-insight-kpi').length === ({bars} ? 0 : 3) &&
            panel.querySelectorAll('.olist-insight-rate').length === {bars} &&
            (!{bars} || panel.querySelector('.olist-insight-rate:last-child b').innerText === '13,73%') &&
            ['Phát hiện', 'Diễn giải', 'Đề xuất giải pháp'].every(text => panel.innerText.includes(text));
        }})()"""), f"Expected the complete {scope} insight")

    def wait_dimmed():
        eventually(lambda: browser.evaluate("""(() => {
          const bars = [...document.querySelectorAll(
            '[data-testid=stVegaLiteChart] :is(.mark-rect,.mark-symbol).role-mark path')];
          return bars.some(b => ['0.28','0.34'].includes(b.getAttribute('opacity'))) &&
                 bars.some(b => b.getAttribute('opacity') === '1');
        })()"""), "Selection did not dim other bars")

    def choose_topic(label):
        browser.evaluate("document.querySelector('[data-testid=stSelectbox] input').focus()")
        browser.send("Input.dispatchKeyEvent", type="keyDown", key="ArrowDown", code="ArrowDown", windowsVirtualKeyCode=40)
        browser.send("Input.dispatchKeyEvent", type="keyUp", key="ArrowDown", code="ArrowDown", windowsVirtualKeyCode=40)
        browser.click_text(label, "[role=option]")
        eventually(lambda: browser.evaluate(f"""
          [...document.querySelectorAll('h3')].some(el => el.innerText.trim() === {json.dumps(label)})
        """), f"Chart title did not switch to {label}")
        wait_insight("overview")

    browser.click_text("Phân tích", "a")
    wait_insight("overview", bars=3)
    browser.wait_text("trung bình dự báo 13,73%")
    eventually(lambda: browser.evaluate("""document.querySelector('[data-testid=stVegaLiteChart] svg')
      ?.textContent.includes('Trên 450 đến 800')"""), "Expected the rounded distance axis")
    eventually(lambda: browser.evaluate("""(() => {
      const line = document.querySelector('[data-testid=stVegaLiteChart] .mark-rule.role-mark [stroke-dasharray]');
      return line?.getAttribute('aria-label')?.includes('13,73%');
    })()"""), "Expected the weighted forecast reference line")
    assert browser.evaluate("document.querySelector('.st-key-olist_active a')?.innerText.includes('Phân tích')")
    browser.capture("03_phan_tich_du_lieu")
    browser.click(browser.chart_mark())
    wait_insight("selection", bars=3)
    browser.wait_text("Các nhóm còn lại")
    wait_dimmed()
    browser.capture("04_phan_tich_nhom")
    browser.click_text("Bỏ chọn")
    wait_insight("overview", bars=3)
    def checkbox_counts():
        return browser.evaluate("""(() => {
          const boxes = [...document.querySelectorAll('input[type=checkbox]')];
          return [boxes.length, boxes.filter(x=>x.checked).length, boxes.filter(x=>x.disabled).length];
        })()""")

    eventually(lambda: checkbox_counts() == [7, 1, 0], "Expected seven checkboxes with one selected")
    browser.click_text("Phí vận chuyển", "label")
    browser.wait_text("Khoảng cách × Phí vận chuyển")
    eventually(lambda: checkbox_counts() == [7, 2, 5], "Expected five disabled checkboxes")
    eventually(lambda: browser.evaluate(
        """(() => {
          const chart = document.querySelector('[data-testid=stVegaLiteChart] svg');
          return Boolean(chart?.textContent.includes('Khoảng cách (km)') &&
            chart.textContent.includes('Phí vận chuyển (BRL)') &&
            chart.textContent.includes('Trên 17 đến 24') &&
            !chart.querySelector('g.role-mark.mark-symbol path') &&
            [...chart.querySelectorAll('g.role-mark.mark-text text')].some(el => el.textContent.endsWith('%')));
        })()"""), "Expected original-unit labels and forecast-only bars")
    browser.capture("04b_phan_tich_ket_hop")
    layer_count = browser.evaluate("""(() => {
      const layers = [...document.querySelectorAll('[data-testid=stVegaLiteChart] .mark-rect.role-mark')]
        .filter(layer => [...layer.querySelectorAll('path')].some(path => path.getBoundingClientRect().height > 4));
      return new Set(layers.map(layer => [...layer.classList].find(item => item.endsWith('_marks')))).size;
    })()""")
    assert layer_count == 1, layer_count
    payload = _browser_download(browser, "Tải CSV", download_dir / "ket_qua_phan_tich.csv")
    groups = list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig")), delimiter=";"))
    assert sum(int(row["Số đơn được cảnh báo"]) for row in groups) == 1722
    assert sum(int(row["Số đơn"]) for row in groups) == 12541
    browser.click(browser.chart_mark())
    wait_insight("selection", bars=4)
    wait_dimmed()
    browser.wait_text("Cùng nhóm khoảng cách, khác nhóm phí vận chuyển")
    browser.wait_text("Cùng nhóm phí vận chuyển, khác nhóm khoảng cách")
    browser.send("Input.dispatchMouseEvent", type="mouseMoved", x=50, y=200)
    browser.capture("04c_phan_tich_ket_hop_da_chon")
    browser.click_text("Bỏ chọn")
    wait_insight("overview", bars=3)
    browser.click_text("Phí vận chuyển", "label")
    eventually(lambda: checkbox_counts() == [7, 1, 0], "Expected all checkboxes available again")
    browser.click_text("Phân tích mô hình chính")
    browser.wait_text("524/620 đơn trễ")
    wait_insight("overview")
    browser.wait_text("Tập kiểm thử · Ma trận nhầm lẫn")
    eventually(lambda: browser.evaluate("""(() => {
      const chart = document.querySelector('[data-testid=stVegaLiteChart] svg');
      return !!chart && ['TN','FP','FN','TP','11.665','2.186','524','96'].every(value =>
        [...chart.querySelectorAll('.mark-text.role-mark text')].some(mark => mark.textContent === value));
    })()"""), "Expected all four archived confusion cells")
    browser.capture("05_phan_tich_mo_hinh")
    for code in ("TN", "FP", "FN", "TP"):
        point = browser.evaluate(f"""(() => {{
          const chart = document.querySelector('[data-testid=stVegaLiteChart]');
          const text = [...chart.querySelectorAll('.mark-text.role-mark text')].find(mark => mark.textContent === '{code}');
          const rect = text.getBoundingClientRect();
          return {{x:rect.x + rect.width / 2,y:rect.y + rect.height / 2}};
        }})()""")
        browser.click(point)
        wait_insight("selection")
        browser.wait_text(f"đơn thuộc ô {code}")
        wait_dimmed()
    browser.click_text("Bỏ chọn")
    wait_insight("overview")
    choose_topic("Hiệu suất theo thời gian")
    browser.wait_text("-26,87 điểm %")
    eventually(lambda: browser.evaluate("document.querySelector('[data-testid=stVegaLiteChart] svg')?.textContent.includes('Tháng 8/2018')"),
               "The month label was not localized.")
    browser.capture("05b_hieu_suat_theo_thang")
    for topic, metric, points, shot in (
        ("Hiệu suất theo thời gian", "So với kỳ đối chiếu", True, None),
        ("Tầm quan trọng của đặc trưng", "AP trước hoán vị", False, "05c_tam_quan_trong"),
        ("Loại bỏ nhóm đặc trưng", "AP xác thực", False, "05d_ablation"),
        ("Thay đổi đầu vào", "Tỷ lệ ghép được", False, "05e_what_if"),
        ("Độ nhạy theo ngưỡng phân loại", "Đơn trễ bỏ sót", True, "05f_do_nhay_nguong"),
    ):
        if topic != "Hiệu suất theo thời gian":
            choose_topic(topic)
            browser.wait_text("Tập xác thực đủ điều kiện")
        browser.wait_text(metric)
        if shot:
            browser.capture(shot)
        if points:
            eventually(lambda: browser.evaluate("""document.querySelectorAll(
              '[data-testid=stVegaLiteChart] .mark-line.role-mark path').length >= 2"""),
                       "Expected two archived metric series")
        browser.click(browser.chart_mark(points=points))
        wait_insight("selection")
        wait_dimmed()
        browser.click_text("Bỏ chọn")
        wait_insight("overview")
        print(f"Verified analysis topic: {topic}", flush=True)
    if analysis_only:
        return

    browser.click_text("Dự báo", "a")
    verify_prediction(browser, download_dir)


def verify_prediction(browser, download_dir):
    browser.wait_text("Thông tin đơn hàng")
    eventually(lambda: browser.evaluate("""[...document.querySelectorAll('.st-key-olist_active a')]
      .some(link => link.innerText.includes('Dự báo'))"""), "Prediction sidebar state did not update")
    assert not browser.visible("Phạm vi sử dụng")
    eventually(lambda: browser.evaluate("""[...document.querySelectorAll('.st-key-single_form button')]
      .some(button => !button.disabled && button.innerText.includes('Dự báo đơn hàng'))"""),
               "The prediction form did not become interactive")
    time.sleep(.45)
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Thiếu thông tin bắt buộc: Ngày đặt hàng, Giờ đặt.")
    assert not browser.visible("Giải thích dự báo")
    browser.click_text("Tạo dữ liệu ngẫu nhiên")
    eventually(lambda: browser.evaluate("""(() => {
      const inputs = [...document.querySelectorAll('.st-key-single_form input[type=text]')];
      return inputs.length === 7 && inputs.every(field => field.value && field.placeholder !== 'Có thể bỏ trống');
    })()"""), "Random did not populate all seven form inputs")
    assert not browser.visible("Điểm rủi ro\n")
    browser.capture("06_du_bao_random")
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Giải thích dự báo")
    assert browser.evaluate("""(() => {
      const conclusion = document.querySelector('.olist-outcome strong');
      const score = document.querySelector('.olist-score');
      return Boolean(conclusion && score &&
        ['Không giao trễ','Có nguy cơ giao trễ'].includes(conclusion.textContent) &&
        parseFloat(getComputedStyle(conclusion).fontSize) > parseFloat(getComputedStyle(score).fontSize) &&
        ['rgb(20, 96, 68)', 'rgb(162, 39, 50)'].includes(getComputedStyle(conclusion).color));
    })()""")
    browser.capture("07_du_bao_mot_don")
    browser.click_text("Tạo dữ liệu ngẫu nhiên")
    eventually(lambda: not browser.visible("Giải thích dự báo"), "Random did not invalidate old score")

    browser.send("Page.navigate", url=browser.evaluate("location.href"))
    browser.wait_text("Thông tin đơn hàng")
    browser.fill_text("Ngày đặt hàng", "14/12/2026")
    browser.fill_text("Giờ đặt", "12:00")
    browser.wait_text("Thứ Hai")
    browser.fill_text("Khoảng cách (km)", "0")
    browser.fill_text("Phí vận chuyển (BRL)", "16,6")
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Đã cung cấp 4/7")
    assert not browser.visible("Giải thích dự báo")
    browser.fill_text("Số dòng mặt hàng", "1")
    for distance, conclusion, color, shot in (
        ("0", "Không giao trễ", "rgb(20, 96, 68)", "07_du_bao_mot_don"),
        ("4000", "Có nguy cơ giao trễ", "rgb(162, 39, 50)", "07c_du_bao_co_nguy_co"),
    ):
        browser.fill_text("Khoảng cách (km)", distance)
        eventually(lambda: not browser.visible("Giải thích dự báo"), "Input change did not clear the old prediction")
        browser.click_text("Dự báo đơn hàng")
        browser.wait_text(conclusion)
        browser.wait_text("Thiếu Trọng lượng (g), Thể tích (cm³). Đã cung cấp 5/7")
        browser.wait_text("Yếu tố làm tăng điểm rủi ro")
        browser.wait_text("Yếu tố làm giảm điểm rủi ro")
        browser.wait_text("Trọng lượng (g): thiếu, dùng trung vị 800,00")
        browser.wait_text("Thể tích (cm³): thiếu, dùng trung vị 7.744,00")
        browser.wait_text("thấp hơn ngưỡng" if distance == "0" else "cao hơn ngưỡng")
        browser.wait_text("Khoảng cách (km): 4.000,00" if distance == "4000" else "Khoảng cách (km): 0,00")
        browser.wait_text("Với khoảng cách 4.000,00 km" if distance == "4000"
                          else "Theo dõi tiến độ theo lịch giao đã cam kết.")
        assert browser.evaluate(f"""(() => {{
          const result = document.querySelector('.olist-outcome strong');
          return result.textContent === {json.dumps(conclusion)} && getComputedStyle(result).color === {json.dumps(color)};
        }})()""")
        browser.capture(shot)
    browser.fill_text("Ngày đặt hàng", "")
    eventually(lambda: not browser.visible("Giải thích dự báo"), "Clearing the date left an old result")
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Thiếu thông tin bắt buộc: Ngày đặt hàng.")
    verify_batch(browser, download_dir)


def _browser_download(browser, label, path):
    browser.click_text(label)
    eventually(path.is_file, f"Download did not complete: {path.name}")
    return path.read_bytes()


def _browser_upload(browser, payload, filename, *, error=None):
    sample = payload.decode("utf-8")
    eventually(lambda: browser.evaluate("""Boolean(document.querySelector('input[type=file]'))"""),
               "CSV uploader was not mounted")
    browser.evaluate(f"""(() => {{
      const field = document.querySelector('input[type=file]');
      const data = new DataTransfer();
      data.items.add(new File([{json.dumps(sample)}], {json.dumps(filename)}, {{type:'text/csv'}}));
      field.files = data.files;
      field.dispatchEvent(new Event('change', {{bubbles:true}}));
    }})()""")
    eventually(lambda: browser.evaluate(f"""(() => {{
      const upload = document.querySelector('[data-testid=stFileUploader]');
      const label = upload?.innerText || '';
      return label.includes({json.dumps(filename)}) ||
        (label.includes({json.dumps(filename[:7])}) && label.includes({json.dumps(filename[-10:])}));
    }})()"""), f"The uploader did not show {filename}")
    eventually(lambda: not browser.visible("Dòng cần giải thích"), "Replacing the upload left old predictions visible")
    browser.click_text("Dự báo CSV")
    if error:
        browser.wait_text(error)
        assert not browser.visible("Xuất CSV")
    else:
        browser.wait_text("Xuất CSV")
        browser.wait_text("Dòng cần giải thích")


def verify_batch(browser, download_dir):
    browser.wait_text("Dự báo nguy cơ")
    browser.click_text("Nhiều đơn hàng")
    browser.wait_text("Tệp đầu vào")
    assert not browser.visible("Phạm vi sử dụng")
    browser.capture("07b_du_bao_chon_tep")
    vi_name, en_name = "du_bao_mau_vi.csv", "prediction_sample_en.csv"
    vi = _browser_download(browser, "CSV mẫu tiếng Việt", download_dir / vi_name)
    en = _browser_download(browser, "CSV mẫu tiếng Anh", download_dir / en_name)
    assert vi == (ROOT / "examples" / vi_name).read_bytes()
    assert en == (ROOT / "examples" / en_name).read_bytes()
    _browser_upload(browser, vi, vi_name)
    browser.capture("08_du_bao_csv")
    for row, comparison in ((1, "cao hơn ngưỡng"), (2, "thấp hơn ngưỡng")):
        point = eventually(lambda: browser.evaluate(f"""(() => {{
          const canvas = document.querySelector('.st-key-batch_result [data-testid=stDataFrame] canvas');
          if (!canvas) return false;
          canvas.scrollIntoView({{block:'center'}});
          const rect = canvas.getBoundingClientRect();
          return {{x:rect.x + 17, y:rect.y + 50 + ({row} - 1) * 35}};
        }})()"""), "Batch row selector was not mounted")
        browser.click(point)
        browser.wait_text(f"Giải thích dự báo · Dòng {row}")
        browser.wait_text(comparison)
    browser.wait_text("Theo dõi tiến độ theo lịch giao đã cam kết.")
    eventually(lambda: browser.evaluate("Boolean(document.querySelector('[data-testid=stVegaLiteChart] g.role-mark'))"),
               "The selected batch row did not produce an explanation")
    browser.capture("09_giai_thich_dong_csv", focus=".olist-order-note")
    browser.evaluate("""(() => {
      const input = document.querySelector('.st-key-ui_batch_row input');
      input.focus(); input.select();
    })()""")
    browser.send("Input.insertText", text="3")
    browser.send("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13)
    browser.send("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)
    browser.wait_text("Giải thích dự báo · Dòng 3")
    output = download_dir / "ket_qua_du_bao.csv"
    vi_scores = _browser_download(browser, "Xuất CSV", output)
    output.unlink()

    url = browser.evaluate("location.href")
    browser.send("Page.navigate", url=url)
    browser.wait_text("Dự báo nguy cơ")
    browser.click_text("Nhiều đơn hàng")
    browser.wait_text("Tệp đầu vào")
    _browser_upload(browser, en, en_name)
    browser.capture("08b_du_bao_csv_tieng_anh")
    en_scores = _browser_download(browser, "Xuất CSV", output)
    tables = []
    for output_bytes in (vi_scores, en_scores):
        assert output_bytes.startswith(b"\xef\xbb\xbf")
        reader = csv.DictReader(io.StringIO(output_bytes.decode("utf-8-sig")), delimiter=";")
        assert {"Kết quả dự báo", "Điểm rủi ro", "Cờ cảnh báo", "Ngưỡng chính thức"} <= set(reader.fieldnames)
        table = list(reader)
        assert len(table) == 20
        assert {row["Kết quả dự báo"] for row in table} == {"Không giao trễ", "Có nguy cơ giao trễ"}
        assert all(row["Kết quả dự báo"] == ("Có nguy cơ giao trễ" if row["Cờ cảnh báo"] == "Có" else "Không giao trễ")
                   for row in table)
        tables.append(table)
    errors = []
    for vi_row, en_row in zip(*tables, strict=True):
        vi_score = float(vi_row.pop("Điểm rủi ro").replace(",", "."))
        en_score = float(en_row.pop("Điểm rủi ro").replace(",", "."))
        assert vi_row == en_row, f"Inputs or alert flags differ for row {vi_row['Dòng']}"
        errors.append(abs(vi_score - en_score))
    assert max(errors) <= 1e-14, max(errors)
    header, row, *_ = en.decode("utf-8-sig").splitlines()
    cells = next(csv.reader([row]))
    missing = (header + "\n" + ",".join(cells[:5] + ["", ""]) + "\n").encode()
    _browser_upload(browser, missing, "thieu_hai.csv")
    browser.wait_text("Dòng dữ liệu 1 thiếu Trọng lượng (g), Thể tích (cm³). Đã cung cấp 5/7")
    invalid = (header + "\n" + ",".join(cells[:4] + ["", "", ""]) + "\n").encode()
    _browser_upload(browser, invalid, "thieu_ba.csv", error="Dòng dữ liệu 1 thiếu 3 đặc trưng")
    print(f"CSV comparison: 20 matching rows and alerts; max score difference {max(errors):.3g}.")
    assert not browser.evaluate("document.querySelector('[data-testid=stException]') !== null")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-url", help="Use a running Streamlit server on 127.0.0.1.")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--analysis-only", action="store_true", help="Verify and capture only the analysis page.")
    scope.add_argument("--overview-only", action="store_true", help="Verify and capture only the overview page.")
    scope.add_argument("--prediction-only", action="store_true", help="Verify and capture single and batch inference.")
    scope.add_argument("--batch-only", action="store_true", help="Compare both batches of sample orders in the UI.")
    args = parser.parse_args()
    supplied = args.app_url and urlparse(args.app_url)
    if supplied and (supplied.scheme != "http" or supplied.hostname != "127.0.0.1"):
        parser.error("Only a loopback HTTP server is supported.")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    streamlit_port, edge_port = (supplied.port if supplied else port()), port()
    base = args.app_url or f"http://127.0.0.1:{streamlit_port}"
    debug = f"http://127.0.0.1:{edge_port}"
    with tempfile.TemporaryDirectory(prefix="olist-task16-edge-", ignore_cleanup_errors=True) as tmp:
        log_path = Path(tmp) / "streamlit.log"
        with log_path.open("wb") as log:
            processes = []
            if not supplied:
                processes.append(subprocess.Popen(
                    [sys.executable, "-B", "-m", "streamlit", "run", "streamlit_ui.py", "--server.address=127.0.0.1",
                     f"--server.port={streamlit_port}", "--server.headless=true", "--server.fileWatcherType=none"],
                    cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, creationflags=FLAGS))
            try:
                eventually(lambda: read_http(f"{base}/_stcore/health"), "Local Streamlit did not start")
                edge = subprocess.Popen([str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run",
                                         "--no-default-browser-check", "--disable-background-networking",
                                         f"--user-data-dir={Path(tmp) / 'profile'}", f"--remote-debugging-port={edge_port}",
                                         "--window-size=1440,1000", base],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=FLAGS)
                processes.append(edge)
                pages = eventually(lambda: read_http(f"{debug}/json/list"), "Edge desktop endpoint did not start")
                page = next(item for item in json.loads(pages) if item["type"] == "page")
                with connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
                    browser = Browser(ws)
                    download_dir = Path(tmp) / "downloads"
                    download_dir.mkdir()
                    browser.send("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(download_dir))
                    browser.send("Emulation.setDeviceMetricsOverride", width=1440, height=1000, deviceScaleFactor=1,
                                 mobile=False)
                    if args.batch_only or args.prediction_only:
                        browser.send("Page.navigate", url=f"{base.rstrip('/')}/du-bao")
                        if args.prediction_only:
                            verify_prediction(browser, download_dir)
                        else:
                            verify_batch(browser, download_dir)
                    else:
                        verify(browser, download_dir, analysis_only=args.analysis_only, overview_only=args.overview_only)
                    try:
                        browser.send("Browser.close")
                    except OSError:
                        pass
                if args.overview_only:
                    print("PASS: Edge desktop 1440×1000; overview KPIs, source, feature sets, selection rationale and sidebar.")
                elif args.analysis_only:
                    print("PASS: Edge desktop 1440×1000; seven feature checkboxes, grouped bars, chart selection and reset.")
                elif args.batch_only:
                    print("PASS: Edge desktop 1440×1000; both templates predicted 20 orders and exported matching Vietnamese results.")
                elif args.prediction_only:
                    print("PASS: Edge desktop 1440×1000; compact prediction layout, single predictions and both CSV templates.")
                else:
                    print("PASS: Edge desktop 1440×1000; localized pages, chart selection, Random, and Vietnamese CSV upload and download.")
            except Exception:
                print(log_path.read_text(encoding="utf-8", errors="replace"))
                raise
            finally:
                for process in reversed(processes):
                    if process.poll() is None:
                        process.kill()
                    process.wait(timeout=8)


if __name__ == "__main__":
    main()
