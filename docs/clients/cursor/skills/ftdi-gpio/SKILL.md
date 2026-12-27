---
name: ftdi-gpio
description: Use the ftdi_gpio MCP server to inspect FT232R pins, resolve project aliases such as update or ready, or change an explicitly requested GPIO level. 适用于 FTDI 引脚读写、升级脚和就绪信号检查。
---

# FT232R GPIO 操作

1. 查看项目中的 .cursor/GPIO.md（如有）。只使用目标板对应的 ftdi_gpio 服务。先调用 gpio_read，核对 mode、aliases、outputs、levels。mock 是模拟结果，d2xx 是驱动模式。返回值没有序列号，不能据此声称已核对实物。
2. 用实时 aliases 将别名映射回原名，再查 levels。例：仅在返回 TXD 对应 update 时，才将 “update 引脚” 解析为 TXD。不要根据英文单词推断有效电平。项目接线记录与实时映射冲突、目标不明或缺少授权时，暂停写入并指出差异。
3. 只读请求仅用 gpio_read。写入前确认目标在 outputs 中，用户已明确要求对应的动作和电平，或 .cursor/GPIO.md 已明确规定该动作的电平。涉及复位、供电或升级模式时，不擅自附加其他动作。
4. 以核对过的原名调用 gpio_write，例如 {"pin":"TXD","level":1}。随后调用 gpio_read，报告模式、别名、原名、写前值、请求值和回读值。回读不符、断线或超时时，报告已知状态，不盲目重发。读回相符也不能证明外设已进入目标模式。
5. 服务只提供 gpio_read 和 gpio_write。不要声称可产生精确脉冲、切换方向、枚举 COM 口或自动恢复电平。需要变更配置时告知用户停止服务并在桌面面板调整。不要请求用户把令牌粘贴进对话或项目文件。
