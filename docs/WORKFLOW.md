# Quy trình làm mod

1. Copy thư mục game sang chỗ riêng để thử, không sửa bản Steam. Cài Ares, Syringe, Phobos.
2. Đặt INI nền (`rulesmd.ini`, `artmd.ini`, `soundmd.ini`, `aimd.ini`) vào `base/`.
3. Thêm đơn vị: khai trong `mod/rulesmod.ini` và `mod/artmod.ini`, hình để trong `assets/<nhóm>/`. Tên file không được trùng giữa các nhóm.
4. Kiểm tra tĩnh, không cần chạy game:

```bash
python3 tools/ra2lint.py --rules base/rulesmd.ini --art base/artmd.ini --overlay-rules mod/rulesmod.ini --overlay-art mod/artmod.ini
```

5. Đóng gói:

```bash
python3 tools/pack_mod.py --base base --out dist
```

`dist/dev` là file rời để thử, `dist/release` là bản `.mix` để phát hành, `dist/gon` là bản gọn để gửi người chơi.

6. Thử trong game. Văng thì xem `except.txt` và `debug/debug.log`.

## Tài liệu engine
- Ares: https://ares-developers.github.io/Ares-docs/
- Phobos: https://phobos.readthedocs.io/
