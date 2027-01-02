# Làm client (launcher kiểu Mental Omega)

Dựng trên **CnCNet client** (GPL-3). Repo này chỉ giữ cấu hình và giao diện (`launcher/`). File chạy và bản đồ lấy từ bộ gốc lúc đóng gói.

## Chuẩn bị
```bash
git clone https://github.com/Starkku/cncnet-client-mod-base
```

`CnCNet-Spawner.dll` tải từ bản phát hành của https://github.com/CnCNet/yrpp-spawner (GPL-3).

## Đóng gói
```bash
python3 tools/pack_client.py --base cncnet-client-mod-base --spawner thu-muc-spawner --out dist-client
```

Người chơi giải nén vào thư mục Yuri's Revenge đã cài Ares, Phobos, Syringe rồi mở `YRLauncher.exe` (cần .NET Framework 4.8).

## Đổi thương hiệu
| Muốn đổi | Sửa ở |
|---|---|
| Tên trên menu và màn tải | `TITLE`, `SUB` trong `tools/make_client_theme.py` |
| Màu giao diện, thêm bộ mới | `THEMES` cùng file, rồi khai trong `launcher/Resources/ClientDefinitions.ini` |
| Tên cửa sổ, file bắt buộc | `launcher/Resources/ClientDefinitions.ini` |
| Nút trên menu chính | `launcher/Resources/MainMenu.ini` |
| Phe trong sảnh | `pack_client.py` tự cấm mọi nước trừ Anh, Pháp (`CAM_PHE`); thêm phe mới thì sửa ở đó |

Vẽ lại giao diện:

```bash
python3 tools/make_client_theme.py launcher/Resources
```

Lưu ý: bấm Save trong Options thì client chép bộ dựng hình đã chọn đè lên `ddraw.dll`.
