# bd2-tower-of-salvation

棕色尘埃2（BrownDust II）救赎之塔的纯视觉自动化爬塔 skill（LV1–LV10）。完整规则与命令见 [SKILL.md](SKILL.md)，塔层机制见 [references/tower-mechanics-lv1-10.md](references/tower-mechanics-lv1-10.md)。

## 使用前注意事项

1. **运行环境**：Windows 系统，需安装 Python 3 以及 `opencv-python`、`pillow`、`numpy`。
2. **游戏语言**：游戏界面必须设为简体中文——「确定」「离开」「商店」「× 结束自动战斗 [ESC]」等模板图均裁剪自简体中文界面，其他语言界面无法匹配。
3. **屏幕比例**：需注意屏幕比例，16:10 屏幕或 16:10 窗口可直接使用。
4. **关闭自动战斗**：使用 skill 前，请先关闭游戏内的自动战斗。
5. **养成信息**：skill 不会查看服装养成情况，使用前最好先把相关信息告诉 AI 助手（agent）。
