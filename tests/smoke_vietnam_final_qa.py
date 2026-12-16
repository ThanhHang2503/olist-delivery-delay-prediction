"""Final Edge smoke on a loopback-only portable Streamlit instance."""

import argparse
import base64
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.parse import urlparse

from websockets.exceptions import ConnectionClosed
from websockets.sync.client import connect

from smoke_streamlit_ui_browser import EDGE, FLAGS, eventually, port, read_http, verify_batch
from smoke_vietnam_ui_browser import EvidenceBrowser, verify_vietnam

SHOTS = {
    "overview": "01_tong_quan",
    "analysis": "02_phan_tich",
    "brazil_single": "03_brazil_mot_don",
    "08_du_bao_csv": "04_brazil_hang_loat",
    "vn_01_du_bao_lien_tinh": "05_viet_nam_lien_tinh",
    "vn_02_du_bao_ngoai_mien": "06_viet_nam_ngoai_mien",
    "vn_03_tham_chieu_hang_van_chuyen": "07_viet_nam_tham_chieu",
}


class FinalBrowser(EvidenceBrowser):
    def __init__(self, ws, output):
        super().__init__(ws)
        self.output = output
        self.requests = {}

    def send(self, method, **params):
        self.request_id += 1
        self.ws.send(json.dumps({"id": self.request_id, "method": method, "params": params}))
        while True:
            data = json.loads(self.ws.recv(timeout=20))
            if data.get("method") == "Network.requestWillBeSent":
                url = data["params"]["request"]["url"]
                self.requests[url] = data["params"].get("type", "")
            if data.get("id") == self.request_id:
                if "error" in data:
                    raise RuntimeError(data["error"])
                return data["result"]

    def capture(self, name, *, focus=None):
        if name not in SHOTS:
            return
        self.evaluate("document.querySelector('[data-testid=stMain]')?.scrollTo(0,0)")
        if focus:
            self.evaluate(f"document.querySelector({json.dumps(focus)})?.scrollIntoView({{block:'end'}})")
        self.settle()
        png = self.send("Page.captureScreenshot", format="png", fromSurface=True)["data"]
        (self.output / f"{SHOTS[name]}.png").write_bytes(base64.b64decode(png))

    def check_layout(self):
        assert self.evaluate("""(() => {
          const main=document.querySelector('[data-testid=stMain]');
          return main.scrollWidth<=main.clientWidth+2;
        })()"""), "Horizontal overflow"
        assert not self.evaluate("Boolean(document.querySelector('[data-testid=stException]'))")


def _first_paint(browser, home):
    started = perf_counter()
    browser.send("Page.navigate", url=home)
    browser.wait_text("Hiệu suất mô hình")
    return (perf_counter() - started) * 1000


def verify(browser, home, downloads):
    cold = _first_paint(browser, home)
    browser.check_layout()
    assert browser.evaluate("""[...document.querySelectorAll('[data-testid=stMetricValue]')]
      .map(el=>el.innerText).join('|')==='96.470|4|7|Logistic Regression'""")
    favicon = browser.evaluate("""document.querySelector('link[rel~="icon"]')?.href || ''""")
    assert favicon.startswith("data:image/svg+xml") or urlparse(favicon).hostname == "127.0.0.1", favicon
    browser.capture("overview")
    baseline = set(browser.requests)
    warm = _first_paint(browser, home)

    browser.click_text("Phân tích", "a")
    browser.wait_text("trung bình dự báo 13,73%")
    assert browser.evaluate("document.querySelectorAll('input[type=checkbox]').length===7")
    browser.click_text("Phí vận chuyển", "label")
    browser.wait_text("Khoảng cách × Phí vận chuyển")
    browser.check_layout()
    browser.capture("analysis")
    print("PASS QA-01-browser-overview-analysis", flush=True)

    browser.click_text("Dự báo", "a")
    browser.choose_market("Brazil")
    browser.wait_text("Tạo dữ liệu ngẫu nhiên")
    for label, value in (
        ("Ngày đặt hàng", "14/12/2026"), ("Giờ đặt", "12:00"), ("Khoảng cách (km)", "4000"),
        ("Phí vận chuyển (BRL)", "16,6"), ("Số dòng mặt hàng", "1"),
    ):
        browser.fill_text(label, value)
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Có nguy cơ giao trễ")
    browser.wait_text("Đã cung cấp 5/7")
    browser.wait_text("Giải thích dự báo")
    browser.check_layout()
    browser.capture("brazil_single")
    verify_batch(browser, downloads)
    print("PASS QA-01-browser-brazil-entry-export", flush=True)

    external_in_vn = verify_vietnam(browser)
    assert not external_in_vn, external_in_vn
    for _ in range(3):
        browser.choose_market("Brazil")
        browser.wait_text("Tạo dữ liệu ngẫu nhiên")
        assert not browser.visible("Điểm nguy cơ mô phỏng")
        browser.choose_market("Việt Nam")
        browser.wait_text("Theo tỉnh thành")
        assert not browser.visible("Điểm nguy cơ mô phỏng")
        assert browser.visible("Nhiều đơn hàng")
    browser.check_layout()
    print("PASS QA-01-browser-vietnam-round-trips", flush=True)
    bad = {}
    for address, category in browser.requests.items():
        url = urlparse(address)
        if url.scheme in {"data", "blob", "about"}:
            continue
        if url.hostname != "127.0.0.1" or url.port != urlparse(home).port:
            bad[address] = category
    assert not bad, f"External browser requests: {bad}"
    assert any(urlparse(url).path.startswith("/static/") for url in browser.requests)
    print("PASS QA-02-browser-zero-public-requests", flush=True)
    print("PASS QA-08-browser-final-screenshots", flush=True)
    return {"overview_cold_ms": cold, "overview_browser_cache_ms": warm,
            "distinct_browser_resource_urls": len(browser.requests), "baseline_resource_urls": len(baseline),
            "external_requests": 0, "viewport_desktop": [1440, 1140], "viewport_narrow": [430, 900],
            "market_round_trips": 3, "matched_brazil_csv_rows": 20}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-url", required=True)
    parser.add_argument("--screenshots", type=Path, required=True)
    args = parser.parse_args()
    home = args.app_url.rstrip("/")
    url = urlparse(home)
    if url.scheme != "http" or url.hostname != "127.0.0.1" or not url.port or url.path:
        parser.error("Use an explicit loopback URL with a port")
    args.screenshots.mkdir(parents=True, exist_ok=True)
    assert read_http(f"{home}/_stcore/health") == b"ok", "Portable Streamlit health check failed"
    edge_port, dead_port = port(), port()
    with TemporaryDirectory(prefix="olist-final-qa-edge-", ignore_cleanup_errors=True) as folder:
        scratch = Path(folder)
        downloads = scratch / "downloads"
        downloads.mkdir()
        with (scratch / "edge.log").open("wb") as log:
            edge = subprocess.Popen([str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run",
                                     "--no-default-browser-check", "--disable-background-networking",
                                     f"--proxy-server=http://127.0.0.1:{dead_port}", "--proxy-bypass-list=127.0.0.1",
                                     f"--user-data-dir={scratch / 'edge'}", f"--remote-debugging-port={edge_port}",
                                     "--window-size=1440,1140", "about:blank"],
                                    stdout=log, stderr=subprocess.STDOUT, creationflags=FLAGS)
            try:
                debug = f"http://127.0.0.1:{edge_port}/json/list"
                tabs = json.loads(eventually(lambda: read_http(debug), "Edge CDP did not start"))
                tab = next(item for item in tabs if item["type"] == "page")
                with connect(tab["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
                    browser = FinalBrowser(ws, args.screenshots)
                    browser.send("Network.enable")
                    browser.send("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(downloads))
                    browser.send("Emulation.setDeviceMetricsOverride", width=1440, height=1140,
                                 deviceScaleFactor=1, mobile=False)
                    result = verify(browser, home, downloads)
                    print("BROWSER_METRICS " + json.dumps(result), flush=True)
                    try:
                        browser.send("Browser.close")
                    except (OSError, ConnectionClosed):
                        pass
            finally:
                if edge.poll() is None:
                    edge.kill()
                edge.wait(timeout=8)
