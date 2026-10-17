# FAST行内写入与参考渲染对照

后续自动化入口、Mode3/STAT风险及取指诊断见[补充审核](followup_review_20261017.md)。

本轮报告的核心发现成立：静态颜色用例与静态随机场景不覆盖寄存器写入时序。
原FAST在dot80保存绘制快照、Mode3结束绘制，参考路径在dot456行末读取当时
寄存器并绘制。两者对行内BGP/OBP、CGB颜色、滚动、窗口、OAM、VRAM写入
可以得到不同画面，即使最终CPU/PC相同。此前fast_run.md曾明确允许该近似；
这与全路径等价性要求存在边界，不能拿静态差分作为动态等价证明。

报告需修正的时序表述：dot20–48是Mode2，Mode3从dot80开始；参考实现也不是
在Mode3结束绘制，而是行末。这些日志单独不能证明“dot80之后的BGP写”就是
所列line0差异的唯一触发，但绘制可见性差异可由独立用例直接复现。

## 修复

FAST将绘制移到行末，届时复制当前IO/OAM/已解码调色板并重新选择精灵。
HBlank DMA仍在原Mode3结束事件发生；行末绘制能看到此前DMA及VRAM修改，
与参考行末模型一致。保留图块缓存、调色板缓存和事件调度，没有新增实例字段、
工作区、完整状态副本或逐帧堆分配；state文件格式不变。
Mode2的精灵扫描现在仅用于Mode3长度估计，不能直接当作行末绘制选择结果。

未扩展为像素FIFO或逐像素调色板采样，参考模型本身也无法准确还原一行中不同
像素的变色时点。FAST的动态Mode3长度估算与参考按步重算仍有已知建模差别，
本次有限样本不能宣称任意ROM、任意指令时序都等价。

## 验证

- 新增在dot20/80/100/260/452写DMG BGP和CGB颜色的独立RGB断言及参考差分。
- 新增HBlank中改变SCX、窗口、OAM和VRAM的独立灰度预期与像素差分。
- 用修改前的gbc_ppu.c链接新增用例，出现raster RGB/像素失败；新实现通过。
- 更新原先断言“Mode3结束使用旧调色板”的测试，改验证行末可见性。
- 368个非恒等颜色场景、10000随机扫描线、内联调度及FAST存档/流式回归通过；
  ARGB8888、RGB565、字节交换均通过。
- 本地500个外部ROM各60帧，492个两边运行成功且最终CPU/PPU寄存器和画面
  哈希一致；8个两边都失败，不能计入match或隐藏为通过。具体失败与输入SHA256
  存于本地JSON，报告所列蛙鸣/洛克人4/蝙蝠侠/瓦里奥2已在成功匹配集合内。

可重跑命令（根目录）：

```text
python tests/rom_mode_compare.py --reference sdl/sdl2/build/windows/x64/release/rom_test.exe --fast sdl/sdl2/build/windows/x64/release/rom_fast_test.exe --rom-dir ROM_DIRECTORY --frames 60 --output sdl/sdl2/build/host-benchmark/mode-compare.json
```

脚本有每次运行超时，记录各ROM SHA256、返回码、CPU/PPU/画面信号和失败原因；
both_failed单独统计，任何未匹配/失败都返回非零。比较不包含PCM等价性，音频
的既有差分测试单独执行；相同哈希也不是硬件金标准。

本地主机Mario Deluxe 3600帧、预热1次、正式3次，修复后中位1885.38 HOST FPS，
较先前本机1985.86基线约低5.1%，10%门槛通过。非同一时段的桌面测量不足以
精确归因开销；不把修复称为无成本优化，MCU真实性能和欠载仍需板测。
工作区仍为ARGB8888的50840、RGB565的50536字节；未做硬件部署或远端CI运行。
