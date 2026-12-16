"""Join the official provincial codes to reviewed OSM locality points.

Run with pyosmium 4.4.0 available in a separate tool environment.
The OSM IDs were matched to the seat localities, never to province centroids.
"""

import gzip
import html
import re
import sys

from build_verified_tables import DATE, RAW, write_csv

PBF = "vietnam-261201.osm.pbf"
QD19 = "https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/7/19ttg.signed.pdf"
QD759 = "https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2025/4/44743/56078-1-2025669-670759-qd-ttg.pdf"
NQ202 = "https://vanban.chinhphu.vn/?classid=0&docid=213930&pageid=27160"
LEGACY = ("https://baodienbienphu.vn/tin-bai/chinh-tri/"
          "danh-sach-du-kien-ten-goi-cac-tinh-thanh-pho-va-trung-tam-chinh-tri-hanh-chinh-tinh-ly-cua-34-don-vi-hanh-chinh-cap-tinh")
HP = ("https://haiphong.gov.vn/thong-bao-76144/"
      "thong-bao-tru-so-lam-viec-moi-cua-ubnd-thanh-pho-va-van-phong-ubnd-thanh-pho-hai-phong-760999")
HY = "https://congbao.hungyen.gov.vn/uploads/files/S%E1%BB%91%2003/S%E1%BB%91%2004/Q%C4%90%2009_2025_UBND_signed.pdf#page=2"
TN = "https://congan.tayninh.gov.vn/vi/chi-tiet-tin-tuc?Id=245647"
LEGACY_CODES = {"01", "04", "11", "12", "14", "20", "22", "38", "40", "42", "46"}

# code: (official seat locality and contemporary alias, exact OSM point and tag name)
SEATS = {
    "01": ("Hà Nội", 74132064, "Hà Nội"),
    "04": ("Cao Bằng", 369486922, "Cao Bằng"),
    "08": ("Tuyên Quang", 14109370853, "Tuyên Quang"),
    "11": ("Điện Biên Phủ", 428504674, "Điện Biên Phủ"),
    "12": ("Lai Châu", 369487061, "Lai Châu"),
    "14": ("Sơn La", 369487088, "Sơn La"),
    "15": ("Yên Bái", 13730625311, "Yên Bái"),
    "19": ("Thái Nguyên", 14109428753, "Thái Nguyên"),
    "20": ("Lạng Sơn", 4055201266, "Lạng Sơn"),
    "22": ("Hạ Long", 12961539909, "Hạ Long"),
    "24": ("Bắc Giang", 369487030, "Bắc Giang"),
    "25": ("Việt Trì", 369486936, "Việt Trì"),
    "31": ("Bắc sông Cấm, phường Thủy Nguyên", 12999421817, "Trung tâm Chính trị Hành chính Thành phố"),
    "33": ("Hưng Yên cũ, phường Phố Hiến", 13155709564, "Phố Hiến"),
    "37": ("Hoa Lư", 369486919, "Hoa Lư"),
    "38": ("Thanh Hóa cũ, Hạc Thành", 13142490083, "Hạc Thành"),
    "40": ("Vinh cũ, Thành Vinh", 13142490026, "Thành Vinh"),
    "42": ("Hà Tĩnh", 14172975430, "Hà Tĩnh"),
    "44": ("Đồng Hới", 13004000359, "Đồng Hới"),
    "46": ("Huế", 369487099, "Huế"),
    "48": ("Hải Châu, Đà Nẵng", 369487028, "Đà Nẵng"),
    "51": ("Quảng Ngãi", 369486914, "Quảng Ngãi"),
    "52": ("Quy Nhơn", 369487010, "Quy Nhơn"),
    "56": ("Nha Trang", 13955251794, "Nha Trang"),
    "66": ("Buôn Ma Thuột", 2502425156, "Buôn Ma Thuột"),
    "68": ("Đà Lạt", 369486906, "Đà Lạt"),
    "75": ("Biên Hòa", 12925785458, "Biên Hòa"),
    "79": ("Quận 1 cũ, khu vực Sài Gòn", 12925604995, "Sài Gòn"),
    "80": ("Tân An cũ, khu vực phường Long An", 369487105, "Tân An"),
    "82": ("Mỹ Tho", 12945891060, "Mỹ Tho"),
    "86": ("Vĩnh Long", 1527965399, "Vĩnh Long"),
    "91": ("Rạch Giá", 369487039, "Rạch Giá"),
    "92": ("Ninh Kiều, Cần Thơ", 948325197, "Cần Thơ"),
    "96": ("Cà Mau", 369486925, "Cà Mau"),
}


def codes():
    raw = (RAW / "qd19.html").read_bytes()
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    result = {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", raw.decode(), re.I | re.S):
        cells = [" ".join(html.unescape(re.sub("<[^>]+>", " ", value)).split())
                 for value in re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.I | re.S)]
        if len(cells) == 3 and re.fullmatch(r"\d{2}", cells[1]) and cells[2].startswith(("Tỉnh ", "Thành phố ")):
            assert cells[1] not in result
            result[cells[1]] = cells[2]
    assert result.keys() == SEATS.keys() and len(set(result.values())) == 34
    return result


def points():
    import osmium
    expected = {item[1] for item in SEATS.values()}
    file = osmium.FileProcessor(str(RAW / PBF), osmium.osm.NODE)
    assert file.header.get("osmosis_replication_timestamp") == "2026-12-01T20:58:13Z"
    results = {}
    for node in file.with_filter(osmium.filter.KeyFilter("name")):
        if node.id in expected:
            assert node.id not in results
            results[node.id] = (node.tags["name"], node.location.lat, node.location.lon)
            if len(results) == len(expected):
                break
    assert results.keys() == expected
    return results


def main():
    data = []
    found = points()
    for code, official in codes().items():
        seat, node, tag_name = SEATS[code]
        observed, lat, lon = found[node]
        assert observed == tag_name and 8.3 < lat < 23.5 and 102 < lon < 110
        primary = LEGACY if code in LEGACY_CODES else QD759
        supplemental = {"31": HP, "33": HY, "80": TN}.get(code, "")
        data.append({"province_code": code, "province_name": official,
                     "admin_level": "municipality" if official.startswith("Thành phố") else "province",
                     "admin_seat": seat, "latitude": lat, "longitude": lon, "crs": "EPSG:4326",
                     "point_type": "administrative_complex_reference" if code == "31" else "seat_locality_reference",
                     "osm_node_id": node, "osm_name": observed, "coordinate_source": f"https://www.openstreetmap.org/node/{node}",
                     "coordinate_snapshot": "2026-12-01T20:58:13Z", "codes_source": QD19, "reorganization_source": NQ202,
                     "seat_source": primary, "seat_confirmation": supplemental, "accessed_on": DATE})
    assert len({(row["latitude"], row["longitude"]) for row in data}) == 34
    write_csv("vietnam_provinces.csv", data)


if __name__ == "__main__":
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
    main()
