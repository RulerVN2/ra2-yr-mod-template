# HUD trong trận (thanh bên + thanh lệnh)

`tools/make_hud_xoviet.py` vẽ lại HUD của khối Xô Viết. Đây vừa là HUD dùng được, vừa là mẫu để bạn đổi màu và hình.

```bash
pip install ra2mix numpy pillow
```

```bash
python3 tools/make_hud_xoviet.py duong-dan/ra2.mix hud
```

File ra `sidec02.mix` còn chứa hình của game: chỉ dùng trên máy mình, không đưa lên repo. Đóng gói kèm mod bằng `--extra hud`.
Màu khai ở đầu phần vẽ (`THAN`, `TOI`, `DO`, `VANG`...).
