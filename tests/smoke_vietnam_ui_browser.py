"""Exercise the local Vietnam and Brazil prediction modes in Microsoft Edge."""

import argparse
import base64
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse

from websockets.sync.client import connect

from smoke_streamlit_ui_browser import Browser, EDGE, FLAGS, ROOT, eventually, port, read_http, verify_prediction

OUTPUT = ROOT / "docs/task_reports/task_19/vietnam_ui_screenshots"


class EvidenceBrowser(Browser):
    def capture(self, name, *, focus=None):
        # Keep just the three Vietnam views. The reused Brazil checks still run end to end.
        if not name.startswith("vn_"):
            return
        self.evaluate("document.querySelector('[data-testid=stMain]').scrollTo(0,0)")
        if focus:
            self.evaluate(f"document.querySelector({json.dumps(focus)})?.scrollIntoView({{block:'end'}})")
        self.settle()
        shot = self.send("Page.captureScreenshot", format="png", fromSurface=True)
        (OUTPUT / f"{name}.png").write_bytes(base64.b64decode(shot["data"]))

    def settle(self):
        # Allow pending Streamlit widget messages and frontend layout to settle.
        time.sleep(.22)
        eventually(lambda: self.evaluate("!document.querySelector('[data-test-script-state=running]')"),
                   "Streamlit did not finish rerendering")

    def fill_text(self, label, value):
        super().fill_text(label, value)
        self.settle()

    def choose(self, key, label):
        selector = f".st-key-{key} input"
        eventually(lambda: self.evaluate(f"""(() => {{
          const el = document.querySelector({json.dumps(selector)});
          if (!el) return false;
          el.scrollIntoView({{block:'center'}});
          el.focus();
          return document.activeElement === el;
        }})()"""), f"Missing selector {key}")
        self.send("Input.dispatchKeyEvent", type="keyDown", key="ArrowDown", code="ArrowDown", windowsVirtualKeyCode=40)
        self.send("Input.dispatchKeyEvent", type="keyUp", key="ArrowDown", code="ArrowDown", windowsVirtualKeyCode=40)
        self.settle()
        self.send("Input.insertText", text=label)
        try:
            eventually(lambda: self.evaluate(f"""[...document.querySelectorAll('[role=option]')]
                       .some(el => el.innerText.trim() === {json.dumps(label)})"""), f"Missing option {label}")
        except AssertionError as exc:
            options = self.evaluate("[...document.querySelectorAll('[role=option]')].map(el=>el.innerText)")
            raise AssertionError(f"{exc}. Rendered options: {options!r}") from exc
        self.send("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13)
        self.send("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)
        self.settle()
        block = f".st-key-{key}"
        expected = json.dumps(label)
        try:
            eventually(lambda: self.evaluate(f"""(() => {{
              const el = document.querySelector({json.dumps(block)});
              return el?.textContent.includes({expected}) || el?.querySelector('input')?.value === {expected};
            }})()"""), f"Selection {label} did not settle")
        except AssertionError as exc:
            excerpt = self.evaluate(f"document.querySelector({json.dumps(block)})?.innerText")
            raise AssertionError(f"{exc}. Widget: {excerpt!r}") from exc


def verify_vietnam(browser):
    browser.wait_text("Dự báo nguy cơ")
    browser.choose_market("Việt Nam")
    browser.wait_text("Theo tỉnh thành")
    assert browser.visible("Nhiều đơn hàng")
    for label, value in (
        ("Ngày đặt hàng", "12/12/2026"), ("Giờ đặt hàng", "10:30"), ("Phí vận chuyển (VND)", "45.000"),
        ("Số dòng mặt hàng", "2"), ("Tổng trọng lượng (g)", "750"), ("Tổng thể tích (cm³)", "3200"),
    ):
        browser.fill_text(label, value)
    browser.choose("vn_origin", "Thành phố Hà Nội")
    browser.choose("vn_destination", "Thành phố Hồ Chí Minh")
    browser.wait_text("1.617,75 km")
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Không được gắn cờ nguy cơ giao trễ")
    browser.wait_text("5,927%")
    browser.wait_text("chưa được kiểm chứng bằng dữ liệu giao hàng thực tế tại Việt Nam.")
    assert not browser.visible("BRL")
    eventually(lambda: browser.evaluate("""Boolean(document.querySelector(
        '.st-key-vn_result [data-testid=stVegaLiteChart] g.role-mark'))"""), "Vietnam chart has not finished rendering")
    assert browser.evaluate("""[...document.querySelectorAll('.st-key-vn_result g.role-mark [aria-label]')]
      .some(mark => mark.getAttribute('aria-label').includes('45.000 VND'))"""), "Missing VND in chart tooltip"
    browser.capture("vn_01_du_bao_lien_tinh")
    print("PASS browser_province_and_osrm", flush=True)

    browser.choose("vn_destination", "Thành phố Hà Nội")
    browser.wait_text("Khoảng cách nội tỉnh (km)")
    assert not browser.visible("Khoảng cách đường bộ")
    assert not browser.visible("Điểm nguy cơ mô phỏng")
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Đơn nội tỉnh cần nhập")
    browser.fill_text("Khoảng cách nội tỉnh (km)", "10")
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Không được gắn cờ nguy cơ giao trễ")

    browser.click_text("Nhập thủ công")
    browser.wait_text("Khoảng cách địa lý (km)")
    assert not browser.visible("Tỉnh thành gửi")
    assert not browser.visible("Điểm nguy cơ mô phỏng")
    browser.fill_text("Khoảng cách địa lý (km)", "4000")
    browser.fill_text("Phí vận chuyển (VND)", "150000")
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Có nguy cơ giao trễ")
    browser.wait_text("15,111%")
    browser.wait_text("Vượt khoảng từng quan sát")
    assert not browser.visible("Khoảng cách đường bộ")
    browser.capture("vn_02_du_bao_ngoai_mien")
    print("PASS browser_same_province_and_manual", flush=True)

    browser.fill_text("Khoảng cách địa lý (km)", "300")
    browser.fill_text("Phí vận chuyển (VND)", "")
    browser.fill_text("Tổng trọng lượng (g)", "")
    assert not browser.visible("Điểm nguy cơ mô phỏng")
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Đã điền bằng trung vị")
    browser.wait_text("4,619%")
    browser.fill_text("Tổng thể tích (cm³)", "")
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Hãy bổ sung để còn thiếu tối đa 2")
    assert not browser.visible("Điểm nguy cơ mô phỏng")
    browser.fill_text("Phí vận chuyển (VND)", "-1")
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Phí vận chuyển (VND) phải là số hữu hạn")
    browser.fill_text("Phí vận chuyển (VND)", "21000")
    browser.fill_text("Tổng trọng lượng (g)", "750")
    browser.fill_text("Tổng thể tích (cm³)", "3200")
    browser.click_text("Dự báo đơn hàng")
    browser.wait_text("Nằm ngoài khoảng thường gặp")
    print("PASS browser_domain_missing_and_invalid", flush=True)

    browser.click_text("Tra cứu phí và thời gian GHN/GHTK", "summary")
    browser.wait_text("Hãng và dịch vụ")
    browser.settle()
    browser.choose("vn_carrier", "GHN · Giao hàng GHN")
    browser.choose("vn_scope", "Hà Nội, phường/xã TP.HCM")
    browser.choose("vn_carrier_route", "Nội tỉnh")
    browser.choose("vn_carrier_destination", "Nội thành")
    browser.wait_text("21.000 VND")
    browser.wait_text("2.500 VND")
    browser.choose("vn_carrier", "GHTK · Express")
    browser.choose("vn_scope", "Gửi từ Hà Nội hoặc TP.HCM")
    browser.choose("vn_carrier_route", "Nội tỉnh")
    browser.choose("vn_carrier_destination", "Xã")
    browser.wait_text("30.000 VND")
    browser.wait_text("Đã gồm VAT")
    browser.wait_text("cộng 1 ngày")
    assert browser.evaluate("document.querySelector('.st-key-vn_freight_vnd input').value") == "21000"
    browser.capture("vn_03_tham_chieu_hang_van_chuyen", focus=".st-key-vn_logistics")
    print("PASS browser_carrier_references", flush=True)

    browser.send("Emulation.setDeviceMetricsOverride", width=430, height=900, deviceScaleFactor=1, mobile=False)
    browser.settle()
    browser.wait_text("Thông tin đơn hàng")
    assert browser.evaluate("""(() => {
      const main = document.querySelector('[data-testid=stMain]');
      return main.scrollWidth <= main.clientWidth + 2;
    })()"""), "Vietnam form overflowed at narrow viewport"
    browser.send("Emulation.setDeviceMetricsOverride", width=1440, height=1140, deviceScaleFactor=1, mobile=False)
    browser.settle()
    external = browser.evaluate("""performance.getEntriesByType('resource').filter(r => {
      const u = new URL(r.name);
      return !(u.host === location.host && ['http:', 'ws:'].includes(u.protocol)) &&
             !['data:', 'blob:'].includes(u.protocol);
    }).map(r=>({url:r.name, kind:r.initiatorType, body:r.decodedBodySize, transferred:r.transferSize}))""")
    print("PASS browser_narrow_layout", flush=True)
    print(f"External resource diagnostics: {external!r}", flush=True)
    return external


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-url")
    args = parser.parse_args()
    supplied = urlparse(args.app_url) if args.app_url else None
    if supplied and (supplied.scheme != "http" or supplied.hostname != "127.0.0.1" or not supplied.port):
        parser.error("Only an explicit loopback HTTP URL is supported.")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    app_port, edge_port = port(), port()
    home = args.app_url.rstrip("/") if supplied else f"http://127.0.0.1:{app_port}"
    debug = f"http://127.0.0.1:{edge_port}"
    with tempfile.TemporaryDirectory(prefix="olist-vn-ui-", ignore_cleanup_errors=True) as temp:
        scratch = Path(temp)
        with (scratch / "streamlit.log").open("wb") as log, (scratch / "edge.log").open("wb") as edge_log:
            processes = []
            if not supplied:
                processes.append(subprocess.Popen([sys.executable, "-B", "-m", "streamlit", "run", "streamlit_ui.py",
                                                  "--server.address=127.0.0.1", f"--server.port={app_port}",
                                                  "--server.headless=true", "--server.fileWatcherType=none"],
                                                 cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, creationflags=FLAGS))
            try:
                eventually(lambda: read_http(f"{home}/_stcore/health"), "Local Streamlit did not start")
                edge = subprocess.Popen([str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run",
                                         "--no-default-browser-check", "--disable-background-networking",
                                         "--proxy-server=http://127.0.0.1:9", "--proxy-bypass-list=127.0.0.1",
                                         f"--user-data-dir={scratch / 'profile'}", f"--remote-debugging-port={edge_port}",
                                         "--window-size=1440,1140", "about:blank"],
                                        stdout=edge_log, stderr=subprocess.STDOUT, creationflags=FLAGS)
                processes.append(edge)
                tabs = json.loads(eventually(lambda: read_http(f"{debug}/json/list"), "Edge did not start"))
                tab = next(item for item in tabs if item["type"] == "page")
                with connect(tab["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
                    browser = EvidenceBrowser(ws)
                    download = scratch / "downloads"
                    download.mkdir()
                    browser.send("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(download))
                    browser.send("Emulation.setDeviceMetricsOverride", width=1440, height=1140,
                                 deviceScaleFactor=1, mobile=False)
                    browser.send("Page.navigate", url=f"{home}/du-bao")
                    external = verify_vietnam(browser)
                    browser.wait_text("Tạo dữ liệu ngẫu nhiên")
                    verify_prediction(browser, download)
                    print("PASS browser_brazil_single_and_two_csv_schemas", flush=True)
                    browser.click_text("Tổng quan", "a")
                    browser.wait_text("Hiệu suất mô hình")
                    assert browser.evaluate("""[...document.querySelectorAll('[data-testid=stMetricValue]')]
                      .map(el => el.innerText).join('|') === '96.470|4|7|Logistic Regression'""")
                    browser.click_text("Phân tích", "a")
                    browser.wait_text("trung bình dự báo 13,73%")
                    assert browser.evaluate("document.querySelectorAll('input[type=checkbox]').length === 7")
                    assert not browser.evaluate("Boolean(document.querySelector('[data-testid=stException]'))")
                    print("PASS browser_overview_and_analysis_regression", flush=True)
                    navigation_icon = ("https://fonts.gstatic.com/s/i/short-term/release/"
                                       "materialsymbolsrounded/local_shipping/default/24px.svg")
                    assert all(r["url"] == navigation_icon and r["kind"] == "other"
                               and r["body"] == r["transferred"] == 0 for r in external), external
                    print("PASS browser_offline_no_external_api", flush=True)
                    try:
                        browser.send("Browser.close")
                    except OSError:
                        pass
            except Exception:
                print((scratch / "streamlit.log").read_text(encoding="utf-8", errors="replace"))
                print((scratch / "edge.log").read_text(encoding="utf-8", errors="replace")[-4000:])
                raise
            finally:
                for process in reversed(processes):
                    if process.poll() is None:
                        process.kill()
                    process.wait(timeout=8)


if __name__ == "__main__":
    main()
