# 对照入口、诊断与性能归因复核

4.1成立：此前mode_compare没有构建/CI入口。本轮在sdl/sdl2增加
`xmake build rom_mode_compare` / `xmake run rom_mode_compare`，默认生成四个
项目自制的BGP、滚动、窗口、OBJ行内写入ROM并执行60帧。公共CI执行同一脚本
与固定身份清单，上传JSON；新增测试不是“唯一”覆盖此类错误的手段，已有独立
RGB时序断言也能检测，但全CPU/全帧层值得独立维护。

默认四个ROM新实现4/4匹配；将修复前PPU与新测试链接，BGP/窗口/OBJ三个产生
帧差异（1/4匹配），证实CI输入能检测原来的早绘制错误。商业ROM不放入公共仓库。
`tests/sensitive_roms.json`锁定蛙鸣、洛克人4、蝙蝠侠、瓦里奥2的相对路径及SHA256。
本地复跑4/4匹配。使用：

```powershell
$env:GBC_ROM_COMPARE_DIR = 'YOUR_ROM_COLLECTION_ROOT'
$env:GBC_ROM_COMPARE_MANIFEST = 'ABSOLUTE_REPO_PATH/tests/sensitive_roms.json'
xmake run rom_mode_compare
```

CI的workflow_dispatch可选sensitive_roms=true，在带linux、gbc-roms标签的私有
self-hosted runner执行这四个ROM；仓库变量GBC_ROM_COMPARE_DIR指定本地目录。
缺镜像或SHA不符直接失败，不当作跳过。未配置runner时不要启用该可选job。
日常push/PR始终运行自制ROM对照；本轮未触发远端CI。ROM清单仅含名称与摘要。

4.2(a)风险成立，且已经披露模型差异。更准确地说，Mode2结束的Mode3长度估算
使用LCDC对象高度/使能、SCX低3位、OAM对象Y与LY；**SCY不参与长度估算**。
参考路径在相关dot区间每step重算，而FAST使用dot80的估计。因此行内OAM、LY、
SCX或LCDC改变不仅可能影响像素，还可能改变STAT Mode0 IRQ、HBlank DMA时点，
进而改变CPU控制流。300帧或本轮60帧匹配不能排除这些情况。本轮不改变这一
计时模型，后续应单独用动态IRQ时点断言验证，不能与行末取色修复混为一项。

4.2(b)取指后PC解释成立。本地Kingyo确认为fetch PC=FF0F、next PC=FF10、
opcode=E3、IF=E3。核心错误日志与冒烟错误现同时报告取指PC、后续PC、SP、IF/IE，
OAM/unusable/IO区域额外提示检查控制流；HALT bug情况下也使用实际取指地址，
不假设PC一定自增。未新增持久化字段或常驻跟踪区。

不采用“pc left code space”作为确定诊断：SM83没有固定的代码区，RAM/HRAM可执行，
执行I/O读取的字节也不是地址层面的硬件异常。非法opcode仍是停机事实，但不等于
ROM文件含非法指令，也不能仅凭共同RET目标认定栈实现有错。两个游戏RET到FF01
的来源和更早的调用链仍未修复/验收。新增可选rom_trace_test目标，停机时输出最近
512步PC/SP用于追溯；只在该诊断目标增加主机缓冲，正常核心/MCU配置不增加资源。

4.3接受外部A/B结果作为补充报告，但本轮未独立复跑该性能实验。此前-5.1%只是
不同时间的两次主机中位数差，不是已确认修复开销，不能作为成本结论。
外部重复测量的+4.3%/-0.7%/+0.8%支持“该实验未发现一致退化”，仍不等于所有
ROM/平台零成本或得到统计显著性。相同工作区编译减少构建差异，但仍须控制频率、
预热、运行顺序与系统负载；三次中位数优于单次冷启动，不能自动消除噪声。
