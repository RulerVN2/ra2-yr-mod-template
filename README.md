# ra2-yr-mod-template

Khung rỗng để làm mod **Red Alert 2: Yuri's Revenge** (Ares + Phobos) và client kiểu Mental Omega. Không kèm đơn vị, hình hay âm thanh của mod nào, và không kèm file của game.

| Thư mục | Nội dung |
|---|---|
| `mod/` | 4 file INI rỗng của mod, nạp thêm vào INI nền bằng `[#include]` |
| `assets/` | Chỗ để SHP, VXL, HVA, PCX, WAV của bạn |
| `base/` | Bạn tự đặt INI nền vào đây (không bị commit) |
| `launcher/` | Cấu hình và giao diện client trung tính (một bộ "Steel") |
| `tools/` | Kiểm tra INI, đóng gói mod và client, MIX/SHP, vẽ giao diện client, vẽ HUD |
| `tests/` | Test cho công cụ |
| `docs/` | `WORKFLOW.md`, `CLIENT.md`, `HUD.md` |

## Bắt đầu
Cần Python 3.

```bash
pip install numpy pillow
```

```bash
python3 -m unittest discover -s tests
```

Rồi làm theo `docs/WORKFLOW.md`. Làm client thì xem `docs/CLIENT.md`.

## Nguồn và giấy phép
- CnCNet client (GPL-3): https://github.com/CnCNet/xna-cncnet-client. Các file INI trong `launcher/` là bản chỉnh từ https://github.com/Starkku/cncnet-client-mod-base, giữ nguyên lời ghi công trong file.
- Phông Chakra Petch (OFL-1.1): `launcher/Resources/ChakraPetch.License.txt`.
- Không thuộc và không được EA hay CnCNet bảo trợ.
- Repo chưa chọn giấy phép cho phần mã; chủ repo tự quyết.
