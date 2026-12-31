<p align="center"><img src="custom_components/day_night_shade/brand/icon.png" width="96" alt="日夜蜂巢帘"></p>
<h1 align="center">日夜蜂巢帘 · Day Night Shade</h1>
<p align="center"><a href="README.md">English</a></p>

把两根可以分别定位的横梁组合成一个 Home Assistant 设备。窗帘实体调节开启度和遮光比例，模式选择器提供五种预设。集成直接使用 HA 中已有的实体，无需额外的厂商账号或前端卡片。

[在 HACS 中打开](https://my.home-assistant.io/redirect/hacs_repository/?owner=deepjia&repository=ha-day-night-shade&category=integration) · [添加集成](https://my.home-assistant.io/redirect/config_flow_start/?domain=day_night_shade)

<p align="center">
  <img src="docs/images/tilt.jpg" width="360" alt="HA 原生窗帘详情，倾斜位置为 50%" />
  <img src="docs/images/presets.jpg" width="314" alt="模式菜单展开，旧版「半日半夜」现名「混合」" />
</p>

图中的「已关闭 · 50%」表示窗帘盖住了整扇窗，日帘和夜帘各占一半。「混合」默认使用这个比例。图中为旧版菜单。

## 适用条件

适用于上日帘、下夜帘且**硬件能自行防止两杆越位**的设备。两杆都要支持按整窗高度设置绝对位置，底杆还要回报当前位置。集成按顺序发送命令，不等待第一根横梁走完。请勿用于两幅独立窗帘或依赖软件防碰撞的设备。移动前请检查窗把手等障碍物。

## 安装与配对

1. 在 HACS 自定义仓库或 Marketplace 的「通过链接添加」中粘贴 https://github.com/deepjia/ha-day-night-shade ，类型选择 **Integration** 并下载。也可手动把 custom_components/day_night_shade 复制到 /config/custom_components/ 下。要求 Home Assistant Core 2026.12.0 或更高版本。
2. 重启 HA，进入「设置 → 设备与服务 → 添加集成」，搜索 Day Night Shade。
3. 依次选择中杆（日帘下沿）和底杆（夜帘下沿）。默认顶部为 100%，反向的横梁单独勾选反转。中杆反馈不可靠时启用记忆。分别设置混合遮光比例和半开开启比例，中文预设请选择 zh。配对不会移动窗帘。
4. 核对读数后再操作。原生实体 ID 变更时，请在「配置」中重新选择。避免把原始横梁和虚拟窗帘一起加入群控。

## 从 1.0 升级

「半日半夜」更名为「混合」，「通风」更名为「半开」。原通风开度自动保留。请更新自动化中使用的旧选项名，两项比例均可在集成配置中独立调整（5–95%）。[Curtain Control Card 1.1+](https://github.com/deepjia/curtain-control-card) 绑定模式实体后自动显示两个设定值。

## 控制方式

| 控件 | 行为 |
| --- | --- |
| 开启度 | 0% 盖住整窗，100% 完全露出玻璃 |
| 倾斜度 | 剩余帘布中的夜帘比例，0% 日帘，50% 半日半夜，100% 夜帘 |
| 夜帘、混合、日帘 | 底杆降到底，遮光分别为 100%、可配置比例（默认 50%）、0% |
| 半开 | 保留日帘，开启至设定高度，默认 74% |
| 全开 | 升起两根横梁并记住原比例 |
| 自定义 | 比例不在预设容差内时显示，选择此项不移动 |

中杆目标位置为「开启度 +（100 − 开启度）× 遮光比例 ÷ 100」。350 毫秒内的连续操作会合并。两杆均支持停止时才提供停止功能。接近全开时，横梁一级的位置变化就可能造成很大的比例变化。

**记忆模式**首次按 50% 估算，之后保存最近成功下发的比例。遥控器单独移动中杆、中途停止或电机故障后，估算值可能与实际位置不同。可以目测剩余帘布中的夜帘比例，再通过以下动作校准，校准不会移动横梁。请替换示例实体 ID。

```yaml
action: day_night_shade.calibrate
target:
  entity_id: cover.example_shade
data:
  shade: 50
```

更换预设语言会改变自动化调用的选项值。可配合 HA 原生面板、语音、NSPanel 或 [Curtain Control Card](https://github.com/deepjia/curtain-control-card) 使用，日夜帘卡片无需反转倾斜度。远程控制、延迟和可用性取决于原生集成。

## 开发验证

执行 `python3 -m unittest discover -s tests -v` 运行离线几何换算和模拟控制测试。请在自己的设备上核对反馈方向及停止行为。
