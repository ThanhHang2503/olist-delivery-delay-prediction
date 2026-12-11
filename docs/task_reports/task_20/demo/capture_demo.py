"""Record the current local Streamlit site in a temporary, offline Edge profile."""

import argparse
import base64
import csv
import io
import json
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

from websockets.sync.client import connect

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "tests"))
from smoke_streamlit_ui_browser import EDGE, FLAGS, Browser, _browser_download, eventually, port, read_http
from smoke_vietnam_ui_browser import EvidenceBrowser

WIDTH, HEIGHT = 1920, 952
BUILD = HERE / ".build"


class DemoBrowser(EvidenceBrowser):
    cursor = None

    def click(self, point):
        if self.cursor:
            start = self.cursor
            for step in range(1, 7):
                weight = step / 6
                self.cursor = {key: start[key] + weight * (point[key] - start[key]) for key in ("x", "y")}
                self.send("Input.dispatchMouseEvent", type="mouseMoved", **self.cursor)
                time.sleep(.038)
        self.cursor = point
        super().click(point)

    def show(self, selector, align="center"):
        self.evaluate(f"document.querySelector({json.dumps(selector)})?.scrollIntoView("
                      f"{{block:{json.dumps(align)},behavior:'smooth'}})")

    def upload(self, payload, filename):
        source = json.dumps(payload.decode("utf-8"))
        self.evaluate(f"""(() => {{
            const input=document.querySelector('input[type=file]');
            const transfer=new DataTransfer();
            transfer.items.add(new File([{source}],{json.dumps(filename)},{{type:'text/csv'}}));
            input.files=transfer.files;
            input.dispatchEvent(new Event('change',{{bubbles:true}}));
        }})()""")
        eventually(lambda: self.evaluate("""[...document.querySelectorAll('button')].some(
            e=>!e.disabled && e.innerText.includes('Dự báo CSV'))"""), "CSV chưa tải xong")

    def bar(self, *pieces):
        self.show('[data-testid="stVegaLiteChart"]')
        time.sleep(.35)
        point = eventually(lambda: self.evaluate(f"""(() => {{
            const needles={json.dumps(pieces)};
            const marks=[...document.querySelectorAll('.mark-rect.role-mark path[aria-label]')];
            const mark=marks.find(el=>needles.every(word=>el.getAttribute('aria-label').includes(word)));
            if (!mark) return null;
            const r=mark.getBoundingClientRect();
            return {{x:r.x+r.width/2,y:r.y+r.height*.65}};
        }})()"""), f"Không tìm thấy cột {pieces}")
        self.click(point)
        eventually(lambda: self.evaluate("""Boolean(document.querySelector('.olist-insight[data-scope=selection]'))"""),
                   "Không hiện nhận xét của cột được chọn")


class Recorder:
    def __init__(self, url, browser, name):
        self.url = url
        self.browser = browser
        self.folder = BUILD / name
        self.folder.mkdir(parents=True, exist_ok=True)
        self.frames = []
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.error = None

    def record(self):
        try:
            with connect(self.url, max_size=16 * 1024 * 1024) as ws:
                camera = Browser(ws)
                while not self.stop.is_set():
                    t = time.monotonic() - self.start
                    shot = camera.send("Page.captureScreenshot", format="jpeg", quality=78, fromSurface=True)
                    index = len(self.frames)
                    file = self.folder / f"{index:05d}.jpg"
                    file.write_bytes(base64.b64decode(shot["data"]))
                    cursor = self.browser.cursor
                    self.frames.append({"time": round(t, 4), "file": file.name, "cursor": cursor})
                    self.ready.set()
                    self.stop.wait(max(.01, .125 - (time.monotonic() - self.start - t)))
        except Exception as exc:
            self.error = exc
            self.ready.set()

    def __enter__(self):
        self.start = time.monotonic()
        self.worker = threading.Thread(target=self.record, daemon=True)
        self.worker.start()
        if not self.ready.wait(15) or self.error:
            raise RuntimeError(f"Không bắt được màn hình: {self.error}")
        return self

    def at(self, second):
        remaining = self.start + second - time.monotonic()
        if remaining > 0:
            time.sleep(remaining)

    def __exit__(self, *_):
        self.stop.set()
        self.worker.join(timeout=20)
        (self.folder / "frames.json").write_text(json.dumps(self.frames), encoding="utf-8")
        if self.error:
            raise self.error


def play_scene(browser, endpoint, name, duration, actions):
    with Recorder(endpoint, browser, name) as capture:
        for second, action in actions:
            capture.at(second)
            action()
        capture.at(duration)
    print(f"{name}: {len(capture.frames)} khung hình thực", flush=True)


def row_select(browser):
    point = eventually(lambda: browser.evaluate("""(() => {
        const table=document.querySelector('.st-key-batch_result canvas');
        if (!table) return null;
        table.scrollIntoView({block:'center'});
        const r=table.getBoundingClientRect();
        return {x:r.x+17,y:r.y+53};
    })()"""), "Không thấy bảng dự báo")
    browser.click(point)
    browser.wait_text("Giải thích dự báo · Dòng 1")


def run(browser, endpoint, home, downloads, scenes):
    receipts = {"url": home, "viewport": [WIDTH, HEIGHT]}
    navigate = lambda path: browser.send("Page.navigate", url=f"{home}/{path}")
    if "overview" in scenes:
        navigate("")
        browser.wait_text("Hiệu suất mô hình")
        browser.wait_text("96.470")
        eventually(lambda: browser.evaluate("Boolean(document.querySelector('[data-testid=stVegaLiteChart] g.role-mark'))"),
                   "Chưa hiển thị đầy đủ biểu đồ Tổng quan")
        play_scene(browser, endpoint, "overview", 20, [
            (7, lambda: browser.show('.st-key-model_comparison', 'start')),
        ])

    if "analysis" in scenes:
        navigate("phan-tich")
        browser.wait_text("trung bình dự báo 13,73%")
        assert not browser.visible("Phân tích mô hình chính")
        browser.show('.st-key-analysis_controls', 'start')
        play_scene(browser, endpoint, "analysis", 71, [
            (7, lambda: browser.bar("Trên 800")),
            (16, lambda: browser.show('.olist-insight')),
            (24, lambda: browser.click_text("Bỏ chọn")),
            (28, lambda: browser.click_text("Phí vận chuyển", "label")),
            (36, lambda: browser.bar("Trên 200 đến 450", "Trên 24")),
            (44, lambda: browser.show('.olist-insight')),
            (53, lambda: browser.bar("Trên 800", "Trên 24")),
            (61, lambda: browser.show('.olist-insight')),
        ])
        receipts["analysis"] = browser.evaluate("document.querySelector('.olist-insight')?.innerText")

    if "brazil_single" in scenes or "brazil_batch" in scenes:
        navigate("du-bao")
        browser.choose_market("Brazil")
        browser.wait_text("Tạo dữ liệu ngẫu nhiên")
    if "brazil_single" in scenes:
        def random_order():
            browser.click_text("Tạo dữ liệu ngẫu nhiên")
            eventually(lambda: browser.evaluate("Boolean(document.querySelector('.st-key-ui_date input')?.value)"),
                       "Dữ liệu ngẫu nhiên chưa điền")

        def brazil_submit():
            browser.click_text("Dự báo đơn hàng")
            browser.wait_text("Giải thích dự báo")
            browser.show('.st-key-single_result')

        play_scene(browser, endpoint, "brazil_single", 30, [(5, random_order), (15, brazil_submit)])
        receipts["brazil_single"] = browser.evaluate("document.querySelector('.st-key-single_result')?.innerText")

    if "brazil_batch" in scenes:
        def batch_submit():
            browser.click_text("Dự báo CSV")
            browser.wait_text("Xuất CSV")
            browser.show('.st-key-batch_result')

        batch_export = []
        play_scene(browser, endpoint, "brazil_batch", 20, [
            (1, lambda: browser.click_text("Nhiều đơn hàng")),
            (4, lambda: browser.upload((ROOT / "examples/du_bao_mau_vi.csv").read_bytes(), "du_bao_mau_vi.csv")),
            (7, batch_submit),
            (11, lambda: row_select(browser)),
            (13, lambda: browser.show('.olist-order-note')),
            (16, lambda: batch_export.append(_browser_download(browser, "Xuất CSV", downloads / "ket_qua_du_bao.csv"))),
        ])
        receipts["brazil_batch_rows"] = len(list(csv.DictReader(io.StringIO(batch_export[0].decode("utf-8-sig")), delimiter=";")))

    if "vietnam" in scenes:
        if not browser.visible("Thị trường dữ liệu gốc"):
            navigate("du-bao")
            browser.choose_market("Brazil")

        def vietnam_sample():
            browser.click_text("Điền dữ liệu mẫu")
            eventually(lambda: browser.evaluate("document.querySelector('.st-key-vn_freight_vnd input')?.value==='45000'"),
                       "Chưa điền mẫu Việt Nam")

        def vietnam_submit(receipt):
            browser.click_text("Dự báo đơn hàng")
            browser.wait_text("Điểm nguy cơ mô phỏng")
            receipts[receipt] = browser.evaluate("document.querySelector('.st-key-vn_result')?.innerText")
            browser.show('.st-key-vn_result')

        def carrier():
            browser.click_text("Tra cứu phí và thời gian GHN/GHTK", "summary")
            EvidenceBrowser.choose(browser, "vn_carrier", "GHN · Giao hàng GHN")
            browser.show('.st-key-vn_logistics', 'start')

        play_scene(browser, endpoint, "vietnam", 60, [
            (2, lambda: browser.choose_market("Việt Nam")),
            (6, vietnam_sample),
            (12, lambda: browser.choose("vn_destination", "Thành phố Đà Nẵng")),
            (17, lambda: browser.fill_text("Phí vận chuyển (VND)", "49000")),
            (22, lambda: vietnam_submit("vietnam_first")),
            (30, lambda: browser.show('.st-key-vn_logistics', 'start')),
            (36, carrier),
            (43, lambda: browser.fill_text("Phí vận chuyển (VND)", "65000")),
            (48, lambda: vietnam_submit("vietnam_second")),
            (55, lambda: browser.show('.st-key-vn_result')),
        ])
        receipts["vietnam_logistics"] = browser.evaluate("document.querySelector('.st-key-vn_logistics')?.innerText")
    receipt_file = BUILD / ("capture_receipts.json" if len(scenes) > 1 else f"capture_{scenes[0]}_receipts.json")
    receipt_file.write_text(json.dumps(receipts, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-url", default="http://127.0.0.1:8502")
    parser.add_argument("--scene", action="append", choices=("overview", "analysis", "brazil_single", "brazil_batch", "vietnam"))
    args = parser.parse_args()
    url = urlparse(args.app_url)
    if url.scheme != "http" or url.hostname != "127.0.0.1" or not url.port:
        parser.error("URL ứng dụng phải là HTTP loopback.")
    home = args.app_url.rstrip("/")
    assert read_http(f"{home}/_stcore/health") == b"ok"
    BUILD.mkdir(exist_ok=True)
    edge_port = port()
    with tempfile.TemporaryDirectory(prefix="olist-demo-", dir=BUILD, ignore_cleanup_errors=True) as temp:
        scratch = Path(temp)
        downloads = scratch / "downloads"
        downloads.mkdir()
        with (BUILD / "edge.log").open("wb") as log:
            edge = subprocess.Popen([str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run",
                                     "--disable-background-networking", "--proxy-server=http://127.0.0.1:9",
                                     "--proxy-bypass-list=127.0.0.1", f"--window-size={WIDTH},{HEIGHT}",
                                     f"--remote-debugging-port={edge_port}", f"--user-data-dir={scratch / 'profile'}",
                                     "about:blank"], stdout=log, stderr=subprocess.STDOUT, creationflags=FLAGS)
            try:
                tabs = json.loads(eventually(lambda: read_http(f"http://127.0.0.1:{edge_port}/json/list"), "Edge chưa sẵn sàng"))
                target = next(tab for tab in tabs if tab["type"] == "page")["webSocketDebuggerUrl"]
                with connect(target, max_size=16 * 1024 * 1024) as ws:
                    browser = DemoBrowser(ws)
                    browser.send("Emulation.setDeviceMetricsOverride", width=WIDTH, height=HEIGHT, deviceScaleFactor=1, mobile=False)
                    browser.send("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(downloads))
                    run(browser, target, home, downloads,
                        args.scene or ("overview", "analysis", "brazil_single", "brazil_batch", "vietnam"))
                    try:
                        browser.send("Browser.close")
                    except OSError:
                        pass
            finally:
                if edge.poll() is None:
                    edge.kill()
                edge.wait(timeout=10)


if __name__ == "__main__":
    main()
