# Công cụ dựng hình

Mang từ `ra2-yr-mod` sang. Phần lớn là lõi dùng chung; cảnh và đơn vị riêng của mod đó không đi theo.

## Cài đặt (Windows)
Cần Python 3.13 (`bpy` 5.3.1 không chạy trên bản khác) và Node.js.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

## Danh sách
| Việc | Công cụ |
|---|---|
| Công trình | `tools/orbital_uplink/` (`build.js`, `dump.js`), `tools/blender/nha.py`, `tools/blender/ghep.py`, `tools/vanilla_grade.py`, `tools/fix_building_anims.py` |
| Xe voxel | `tools/blender/to_khoi.py`, `tools/polish_abrams.py` (đọc và ghi VXL) |
| Bộ binh | `tools/make_infantry.py` |
| Cameo | `tools/cameo.py`, `tools/sculpt.py` (nặn hình rồi chụp) |
| SHP, MIX | `tools/mixshp.py` (đã có sẵn) |

## Cần lấy từ game của bạn (không commit)
- `unit.pal` (768 byte) cho `ghep.py`, `fix_building_anims.py`.
- `normals.json` (`{"nn": ...}`) và bảng VPL `.npy` cho `to_khoi.py`.
- `palette.json` (`{"pal": [...]}`, từ `unittem.pal`) cho `make_infantry.py`.

## Phải sửa trước khi dùng
- `build.js`: bảng `SCENES` đang trống, thêm cảnh của bạn.
- `make_infantry.py`, `fix_building_anims.py`: bảng đơn vị và tên nhà vẫn là của mod cũ, dùng làm mẫu.
