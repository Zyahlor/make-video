"""Export one labeled still for every reusable 2D set.

Run from the 2d-long-form directory with the engine's Python environment:
    python scripts/preview_sets.py [output_dir]
"""
from pathlib import Path
import os
import sys

import skia

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["RM_LANG"] = "vi"
from engine.kit import CREAM, INK, W, H, fit_size, label, rect
from engine.layers import draw_set_flat
from engine.sets import SETS


NAMES = {
    "corridor": "Hành lang", "studio": "Xưởng vẽ", "downstairs": "Tầng dưới",
    "guard": "Phòng bảo vệ", "bus": "Trong xe buýt",
    "office": "Văn phòng", "home": "Nhà ở", "street": "Đường phố",
    "skyline": "Toàn cảnh thành phố", "board": "Bảng thuyết trình",
    "table": "Bàn tài liệu", "void": "Nền minh họa", "black": "Thẻ chương",
    "factory": "Xưởng sản xuất", "port": "Cảng biển", "cafe": "Quán cà phê",
    "lab": "Phòng thí nghiệm", "station": "Sân ga", "hospital": "Bệnh viện",
    "market": "Khu chợ", "rooftop": "Sân thượng", "map": "Bản đồ",
    "ocean": "Dưới biển", "space": "Không gian", "sketch_ocean": "Phác họa biển",
    "sketch_space": "Phác họa vũ trụ", "sketch_lab": "Phác họa phòng lab",
    "lighthouse": "Ngọn hải đăng", "coast": "Bờ biển",
    "workshop": "Tiệm thợ thủ công", "post_counter": "Quầy bưu điện",
    "station_room": "Phòng thư ga núi", "keeper_house": "Nhà dưới chân tháp",
    "convenience_store": "Cửa hàng tiện lợi 24H", "cybercafe": "Quán Net 24H", "classroom": "Phòng học Đại học",
    "alley_door": "Hẻm sau cửa sắt", "gas_station": "Cây xăng 24H", "bunker": "Hầm trú ẩn tầng -2",
}


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "preview-sets"
    out.mkdir(parents=True, exist_ok=True)
    assert set(NAMES) == set(SETS), "Update the preview names when adding a set"
    for index, (key, draw) in enumerate(SETS.items(), 1):
        surface = skia.Surface(1280, 720)
        canvas = surface.getCanvas()
        canvas.clear(skia.ColorWHITE)
        canvas.save()
        canvas.scale(1280 / W, 720 / H)
        options = {"set": key, "time": "day"}
        if key in ("office", "street", "skyline", "port"): options["time"] = "night"
        elif key == "rooftop": options["time"] = "dusk"
        draw_set_flat(canvas, draw, options)
        rect(canvas, 48, 35, 860, 126, '#18161B', 0, r=14)
        title = f"{index:02d}  {NAMES[key]}"
        label(canvas, title, 80, 98, fit_size(title, 58, 740), CREAM)
        canvas.restore()
        path = out / f"{index:02d}-{key}.png"
        surface.makeImageSnapshot().save(str(path), skia.kPNG)
        print(path, flush=True)
    cols, cell_w, cell_h = 4, 480, 270
    rows = (len(SETS) + cols - 1) // cols
    sheet = skia.Surface(cols * cell_w, rows * cell_h)
    sheet_canvas = sheet.getCanvas()
    sheet_canvas.clear(skia.ColorSetARGB(255, 225, 221, 211))
    for index, key in enumerate(SETS, 1):
        source = skia.Image.open(str(out / f"{index:02d}-{key}.png"))
        left = ((index - 1) % cols) * cell_w
        top = ((index - 1) // cols) * cell_h
        sheet_canvas.drawImageRect(source, skia.Rect(left, top, left + cell_w, top + cell_h), skia.SamplingOptions(skia.FilterMode.kLinear))
    sheet.makeImageSnapshot().save(str(out / "contact-sheet.jpg"), skia.kJPEG)
    print(f"Exported {len(SETS)} images to {out.resolve()}")


if __name__ == "__main__":
    main()
