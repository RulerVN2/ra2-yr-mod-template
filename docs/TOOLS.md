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

## Công trình Anh
`tools/england/build.py` dựng 10 công trình thẳng từ mã (mô hình 3D, không dùng ảnh nguồn):

```powershell
.\.venv\Scripts\python tools/england/build.py <unittem.pal> assets/buildings [ENTC ...] [--quick]
```

Chuẩn: ô 60x30, tâm khung ảnh là góc trên của nền móng, bảng màu đơn vị (màu phe 16-31), 3 trạng thái (ENSH 4) kèm bóng, cảnh xây 20 khung. Cameo: xem mục "Cameo phe Anh".

`english_build.py` là bản nâng cấp đang dùng cho 10 công trình (mọi nhà trừ ENFM, lấy từ bộ ruộng): cùng chất lượng với nhà Pháp (sân đất, cửa sổ chi tiết, ánh sáng ấm), mái ngói đỏ nâu, tháp Norman có răng cưa. Chạy nó sau `build.py`, nếu không sẽ ra hình cũ:

```powershell
.\.venv\Scripts\python tools/england/english_build.py <unittem.pal> assets/buildings [ENTC ...] [--quick]
```

## Đơn vị Anh
`tools/england/units.py` dựng 8 bộ binh (287 khung: đứng, đi, bắn, nghỉ, chết, nằm, bò, mừng; dân làng thêm 48 khung gánh quặng) và 4 xe, thuyền (32 hướng, có cảnh chạy và bắn) bằng Blender, bảng màu đơn vị chuẩn:

```powershell
.\.venv\Scripts\python tools/england/units.py <unittem.pal> assets/england [enls ...] [--quick]
```

## Cameo phe Anh

`python tools/england/ten_cameo.py` gắn tên lên cameo vẽ tay của gói Britons, không đổi tranh. Ruộng chưa có tranh nên dùng `tools/england/cameo.py` dựng tạm từ mô hình.

## Kinh tế phe Anh

- Warehouse nuôi 4 dân làng (`ENVIL`) tự đi đào quặng, theo cơ chế Slave Miner.
- Ruộng dùng ảnh nhà nông (`ENFH`, `FRFH` trong `assets/farm`, dựng bằng `tools/england/farm_house.py`). Dân nông (`ENSB`, `FRPE`, `tools/england/farmers.py`) mua ở ruộng (nhà nông) giá 250, cần có Warehouse, đào quặng rồi trả ở Warehouse hoặc Settlement.
- Ruộng (`ENFM`, `FRFM`) tự sinh 20 tiền mỗi 200 khung hình, tối đa 5 thửa. Settlement (`ENST`, `FRST`) có 2 dân làng riêng và nhận quặng, đặt cạnh mỏ; vẫn cộng thêm giá trị quặng.

## Phe Pháp và hai Town Wagon

```powershell
.\.venv\Scripts\python tools/england/french.py <unittem.pal> assets/france frma frar frtx frfu frpa frch frrm frbc frwg frlc
```

```powershell
.\.venv\Scripts\python tools/england/french.py <unittem.pal> assets/wagons enmcv frmcv
```

```powershell
.\.venv\Scripts\python tools/england/french_build.py <unittem.pal> assets/frbuild
```

- `french.py` dùng lại khung xương và hoạt ảnh của `units.py`; Man-at-Arms cầm rìu và khiên chữ nhật.
- Đơn vị Pháp và Town Wagon dùng bảng màu đơn vị chuẩn, không khai `Palette=`.
- `french_build.py` dựng 10 công trình Pháp bằng 3D, dùng bảng màu chung (không khai `Palette=`). Hình vẽ cũ của gói gốc ở `art-goc/frbuild/`; `french_mk.py` giờ chỉ còn được `farm_house.py` dùng để cắt cảnh xây.
- Cameo: `ten_cameo.py` ghi tên lên tranh gốc (lưu ở `art-goc/`).

## Cảnh thử trong game

`python tools/england/scene.py <thư mục game thử> [--danh]` đặt sẵn công trình và đơn vị Anh lên bản đồ skirmish rồi mở game ở cửa sổ 1024x768; `--danh` thêm lính địch để xem đơn vị đi và bắn. Chạy lại với `--restore` để trả `spawn.ini` và `RA2MD.ini`.

## Máy (AI) Anh, Pháp
- `tools/make_ai.py` sinh `mod/aimod.ini` (đội quân, điều kiện tấn công). Đổi đội hình thì sửa bảng `TEAMS` rồi chạy `python3 tools/make_ai.py`.
- Phần xây căn cứ ở `mod/rulesmod.ini`: `AIBuildThis=yes`, `AIBasePlanningSide` (Anh 0, Pháp 1) và các dòng `Build*` trong `[AI]`.

## Tường, cổng, công trình trung lập

- `tools/england/walls.py <unittem.pal> assets/walls`: tường đá Anh (`ENWL`) và Pháp (`FRWL`), 16 kiểu nối x 3 mức hỏng.
- `tools/england/gates.py <unittem.pal> assets/walls`: cổng Anh (`ENGA` dọc 3x1, `ENGB` dọc 1x3) và Pháp (`FRGA`, `FRGB`). Cổng tự mở khi quân mình đi tới.
- `tools/england/neutral.py <unittem.pal> assets/neutral`: 100 công trình (`KN001`-`KN100`) và 24 prop (`KP01`-`KP24`) để vẽ bản đồ; không xây được trong game. Sửa xong thì chạy `neutral.py --ini` để sinh lại `mod/neutral_rules.ini`, `mod/neutral_art.ini`.

## Dùng FinalAlert 2 (FA2sp HDM) với mod

1. Chép `expandmd50.mix` và `expandmd51.mix` của mod vào thư mục game.
2. Trong FA2sp, đặt đường dẫn game (`FinalAlert.ini`, mục `[TS]`, khoá `Exe=`) trỏ tới `ra2md.mix` của thư mục đó, rồi khởi động lại FA2sp.
3. Công trình của mod nằm trong mục Buildings; mã trung lập bắt đầu bằng `KN` (công trình) và `KP` (prop).
