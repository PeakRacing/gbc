# 可重复性能验收

正确性、主机吞吐和MCU产品验收分别判断。FAST颜色测试对23种非恒等BGP/OBP
排列、4个颜色ID、背景/窗口/OBP0/OBP1共368场景直接断言RGB；含OBJ颜色0透明。
这些用例通过FAST扫描线事件调度及行末绘制，不以参考渲染结果作预期值。
ARGB8888、RGB565和字节交换构建均执行，原有随机差分仍保留。

## 主机基准与门槛

先在sdl/sdl2构建Release的rom_test、rom_test_stream或rom_fast_test，随后在根目录：

```powershell
python tests/host_benchmark.py --exe sdl/sdl2/build/windows/x64/release/rom_fast_test.exe --rom game.gbc --profile win64-msvc-release-fast-stereo32k-fullframe --frames 3600 --repeats 5 --output baseline.json
python tests/host_benchmark.py --exe sdl/sdl2/build/windows/x64/release/rom_fast_test.exe --rom game.gbc --profile win64-msvc-release-fast-stereo32k-fullframe --frames 3600 --repeats 5 --baseline baseline.json --max-regression-percent 10 --output current.json
```

脚本使用高分辨率墙上时间，至少一次预热、三次正式重复，取中位FPS；包含进程启动和
ROM加载，不包含SDL显示、真实音频设备或MCU驱动。选足够多帧降低启动开销。
JSON保留主机、配置标签、ROM与可执行文件SHA256、样本、输出信号和门槛结果。
基线比较要求相同主机、配置标签、ROM、帧数、重复/预热设置及CPU/视频/音频长度
信号；编译器、优化、声音、缓存银行数和绘制裁剪应写入profile，改变配置需另建基线。
`--min-fps`提供可选主机绝对下限；失败返回非零。基线应来自已审核构建，不要每次
用当前构建覆盖基线。任何身份不匹配都报错，不当作性能退化。没有可信金标准时，
信号相同仍不能证明硬件行为正确。

GitHub工作流core-validation执行独立颜色测试和自制JR循环ROM基准，无商业ROM。
还执行四个自制行内写入ROM的reference/FAST全帧对照；本地xmake及私有卡带CI
配置见[补充审核](followup_review_20261017.md)。
CI的60 HOST FPS只排除明显停滞/严重退化，不代表MCU达到60FPS，也不是代表游戏
负载的性能目标。共享runner噪声和硬件变化限制跨运行比较，稳定的相对门槛应部署
在固定runner；本地脚本支持已审核基线。工作流已添加，本轮未触发远端运行。

2026-10-17本地工具验证：Windows x64/MSVC Release FAST、32kHz立体声、完整帧，
Mario Deluxe运行3600帧，预热1次、正式3次，两轮中位分别1985.86和2005.15
HOST FPS，相对10%门槛通过。刻意设置不可能下限时退出码为1，验证拒绝路径。
这两轮只验证工具和本机可重复性，不作为跨机器基线或设备实时性能证据。

## MCU数据验收入口

固件采集至少三个独立的30秒以上窗口，预热后开始；记录实际模拟帧数、单调计时
毫秒、音频欠载计数，不用LCD刷新次数代替模拟帧数。每次测试固定板、频率、ROM、
固件身份和profile（声音/缩放/跳帧/流式缓存/FAST等）。保存JSON：

```json
{
  "kind": "gbc-board-measurement-v1",
  "board": "your-board",
  "clock_hz": 408000000,
  "firmware_sha256": "actual 64 lowercase hex digits",
  "rom_sha256": "actual 64 lowercase hex digits",
  "profile": "fullframe-stereo32k-fast",
  "samples": [
    {"frames": 0, "elapsed_ms": 30000, "audio_underruns": 0}
  ]
}
```

上例只是待填写格式，故意不能通过验收（需要真实SHA、正帧数和至少三个窗口）。

```text
python tests/board_performance_gate.py actual.json --board your-board --clock-hz 408000000 --profile fullframe-stereo32k-fast --rom-sha256 ACTUAL_SHA256 --min-fps 59 --max-underruns 0
```

阈值由产品需求指定，不自动宣称59或60为所有移植目标。每个窗口都必须达到FPS
下限，欠载总数须在预算内；只看中位数可能隐藏较慢窗口。该入口只检查数据及
门槛，不能认证数据确实来自硬件；原始串口日志和固件身份应保留在固件工程。
本轮不测板、不部署、不将历史手工FPS填成新测量。

运行 `python tests/performance_tools_test.py` 验证门槛逻辑的通过、退化、身份错误、
音频欠载和短窗口拒绝；其合成输入不是性能证据。
