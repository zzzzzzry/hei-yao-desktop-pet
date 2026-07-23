# 桌面宠物 Desktop Pet V2.1

基于 PyQt5 的透明窗口桌面宠物，支持多角色换肤、多姿态动画、粒子特效。

![青瓷-站立](characters/qing_ci/preview.jpg) ![青瓷-架势](characters/qing_ci/preview-pose.jpg)

## 角色

### 青瓷（御姐）

银白及腰长发的清冷御姐，身着白底青花瓷改良旗袍，冰蓝色眼眸，气质优雅疏离。

| 站立 | 摆架势 | 坐下 | 抬头看天 | 迈步走路 |
|:---:|:---:|:---:|:---:|:---:|
| ![](characters/qing_ci/preview.jpg) | ![](characters/qing_ci/preview-pose.jpg) | ![](characters/qing_ci/preview-sit.jpg) | ![](characters/qing_ci/preview-lookup.jpg) | ![](characters/qing_ci/preview-walk.jpg) |

**角色特色：**
- 专属冰晶粒子特效
- 御姐风格台词库（"有何贵干？""放肆。""不知好歹。"）
- 15 种动画状态

### 黑曜

黑发红瞳的活泼少女，元气满满，可爱风格。

| 三视图 | 设计图 |
|:---:|:---:|
| ![](characters/hei_yao/preview.jpg) | ![](characters/hei_yao/preview-contact.png) |

**角色特色：**
- 活泼的动画节奏
- 花瓣 / 星光粒子特效
- 多种互动台词

## 功能特性

### 多姿态动画系统

每个动作基于独立的姿态图生成，不再是简单的晃一晃跳一跳：

| 动作 | 说明 |
|------|------|
| 摆架势 | 战斗姿态 + 冰晶粒子爆发 |
| 坐下 | 优雅坐姿休息 5-10 秒 |
| 抬头看天 | 仰望天空 + 花瓣飘落 |
| 伸懒腰 | 身体拉伸回弹 |
| 转身 | 旋转转身回避 |
| 迈步走路 | 左右腿交替迈步 + 上下起伏 |
| 打招呼 | 挥手 + 星光粒子 |
| 环顾 | 左右转头观察 |
| 思考 | 歪头沉思 |
| 发呆 | 微侧身发呆 |

### 程序化动画修饰

- 呼吸效果：正弦函数驱动的自然起伏
- 头发飘动：多层正弦波叠加
- 状态过渡：状态切换淡入淡出
- 眨眼系统：随机间隔眨眼

### 粒子特效

- 冰晶碎裂（青瓷专属）
- 青蓝花瓣飘落
- 星光碎闪
- 花瓣飘落
- 青烟袅袅
- 尘土飞扬

### 交互系统

- 点击头部：摆架势 / 坐下 / 环顾
- 点击身体：坐下 / 打招呼 / 环顾
- 点击腿部：转身回避 / 摆架势 / 坐下
- 连击 3 次：摆架势 + 粒子爆发
- 拖拽移动：鼠标左键拖动
- 右键托盘：菜单（切换角色 / 互动动作 / 状态切换 / 退出）
- 双击托盘：显示 / 隐藏

### 自动行为

待机时随机触发（无需操作）：

- 坐下休息（17%）
- 摆架势（12%）
- 抬头看天（10%）
- 伸懒腰（10%）
- 打招呼 + 粒子（10%）
- 转身（8%）
- 散步（8%，冷却 30 秒）
- 发呆 / 环顾 / 思考

### 多角色换肤

- 托盘菜单切换角色
- 自动记忆上次选择
- 每个角色独立动画参数、台词、粒子

## 运行方式

```bash
# 直接运行
python main.py

# 或双击启动脚本
桌宠.bat
```

### 依赖

```bash
pip install PyQt5 Pillow numpy
```

## 项目结构

```
desktop-pet/
├── main.py                      # 主程序入口
├── launcher.py                  # 启动器（错误捕获）
├── 桌宠.bat                     # 启动脚本
├── core/                        # 核心模块
│   ├── animation_engine.py       # 动画引擎
│   ├── particle_system.py        # 粒子系统
│   └── state_machine.py          # 状态机
├── characters/                  # 角色系统
│   ├── base_character.py         # 角色基类
│   ├── registry.py               # 角色注册表
│   ├── hei_yao/                  # 黑曜角色
│   │   ├── character.py
│   │   ├── spritesheet.png
│   │   └── pet.json
│   └── qing_ci/                  # 青瓷角色
│       ├── character.py
│       ├── spritesheet.png       # 精灵图（8列x15行）
│       ├── pet.json              # 动画状态配置
│       └── preview*.jpg          # 角色预览图
└── config/
    └── settings.json             # 用户配置
```

## 技术栈

- PyQt5：透明窗口 + 图形渲染
- 60fps 动画循环：QTimer 驱动
- 状态模式：行为状态管理（15+ 种状态）
- 策略模式：角色皮肤系统
- 对象池模式：粒子系统（80 粒子上限）
- 程序化动画：正弦函数驱动的呼吸 / 飘动
- 精灵图动画：15 行 x 8 列，每行一个动画状态

## 自定义角色

在 characters/ 目录下新建角色文件夹：

1. 准备角色基础图（站立、架势、坐下、走路等姿态）
2. 运行精灵图生成器，生成 spritesheet.png（8列 x N行）
3. 编写 character.py（继承 BaseCharacter）
4. 编写 pet.json（动画状态配置）
5. 在 registry.py 中注册

## License

MIT
