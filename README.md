# Xiaoman Replay · 小满复盘

本地录像复盘与姬小满连招试算的实验项目。当前识别逻辑针对横屏 10v10 录像，未适配所有分辨率和界面布局。项目与游戏官方无关联。

## 直接试算

下载仓库并解压，保留目录结构，在浏览器打开 [index.html](index.html)。无需联网、登录或安装 Python。修改目标生命、护盾、物抗、技能等级与剩余次数即可刷新结果。默认英雄 15 级、百穿铭文、满级大招。面板物攻用于普攻，换装备后需同步调整。

[伤害引擎](outputs/damage.js) 逐段结算护盾、已损生命和破军触发条件。搜索时计入技能次数、大招补充、普攻位置、抓取和 11 落点。11 边缘系数尚待实测，部分强化系数来自样本拟合。试算不保证实战击杀。

## 录像识别源码

公开仓库不包含个人录像、玩家名截图、题库答案、头像素材、装备图或训练权重。**单独克隆仓库不能直接启动完整视觉复盘服务。** 独立试算与下方两项测试不依赖这些文件。

- [dashboard.py](outputs/dashboard.py) 提供仅绑定回环地址的本地服务。[replay.py](outputs/replay.py) 从本机分析结果生成页面。
- [frameview.py](outputs/frameview.py) 分析血条、技能和目标属性。[nameplate.py](outputs/nameplate.py) 以战绩页头像对齐玩家名，只在同局匹配文字笔画。[burst.py](outputs/burst.py) 从暂停点附近寻找连续证据。
- [library.py](outputs/library.py) 管理全局标注。[expand_body.py](outputs/expand_body.py) 扩充邻帧。[train_body.py](outputs/train_body.py) 在冻结的 DINOv2 特征上训练投影层。纯人物外观在跨局测试中覆盖率偏低，请保留未知结果。
- [inspect.html](outputs/inspect.html) 是复盘交互片段，须由模板组装。网页显示身份来源，物抗缺失时允许手动校正。

### 开发环境与缺失资源

本地开发使用 Windows、Python 3.13、Node.js 和可选 CUDA。Python 依赖见 requirements.txt。可选的手机导入工具还需要 adb 和 ANDROID_SERIAL。

视觉模块需要在 outputs 下自行准备相应的 NumPy 标定数据。包括血条和数字的 badge、barhp、digits、levels，面板的 board、boardnet、immune、portraits、economy，装备的 shop、enemygear，以及技能的 charge、charge_digits 和 locked。具体形状和键名见各模块的 np.load 调用。部分训练辅助脚本引用 example_game 占位路径，需要替换为自己的标注帧。仓库未包含完整的模板生成数据集。

外观训练默认使用 D:/XiaomanLab 下的 env、dinov2.pth、samples、labels.json、neighbors 和 bank.npz。准备好自有样本和所需标定数据后，通过 python outputs/train_body.py --evaluate 训练。完整复盘使用 python outputs/replay.py 生成本机页面，再运行 python outputs/dashboard.py。请勿提交生成的页面、缓存或私人录像。

## 回归测试

在仓库根目录使用 Node.js 18 或更高版本运行以下命令。

~~~sh
node tests/plans.js
node tests/tracking.js
~~~

第一项覆盖连招资源限制、普攻与击杀排序，第二项覆盖短暂遮挡、歧义和跨录像隔离。它们不评估真实录像中的识别准确率。

## 许可

原创代码采用 [MIT](LICENSE) 许可。第三方模型、商标和游戏素材仍归原权利人所有。

### 敌方物抗估算

复盘按当前帧之前最近的装备页和英雄等级推算物抗。未知槽位会暂停推算。相距 6 秒内的属性页和装备页按英雄配对，等级冲突时跳过。实测差值绝对值不超过 60 时用于本局校准。目标面板读数优先，支持手填覆盖。未模拟技能和被动。

[成长表](outputs/hero_armor.json) 收录 [S36 正式服更新公告](https://www.wangyoushe.com/info/Ej6wc) 中 118 位英雄的数据，可能与新版本有差异。另有 4 位使用录像拟合，其余按职业中位数估算。运行 node tests/armor.js 可独立验证网页计算逻辑。
